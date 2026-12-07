import queue
import re
import sys
import threading
import time
from xml.sax.saxutils import escape


# ===================================================================
# 3. ДВИЖОК ОЗВУЧКИ WINDOWS SAPI5
# ===================================================================
RATE = 0
PAUSE_MS = 300
TAIL_SEC = 0.3

_TOKEN = re.compile(r'[A-Za-z]+|[А-Яа-яЁё]+|[^A-Za-zА-Яа-яЁё]+')
LANG_IDS = {'ru': 0x19, 'en': 0x09}


def split_by_script(text):
    segs = []
    for m in _TOKEN.finditer(text):
        tok = m.group()
        if re.match(r'[A-Za-z]', tok):
            lang = 'en'
        elif re.match(r'[А-Яа-яЁё]', tok):
            lang = 'ru'
        else:
            lang = None
        if lang is None:
            if segs:
                segs[-1][1] += tok
            else:
                segs.append([None, tok])
        elif segs and segs[-1][0] in (None, lang):
            segs[-1][0] = lang
            segs[-1][1] += tok
        else:
            segs.append([lang, tok])
    return segs


def filter_blocked_words(text: str, blocked_words) -> str:
    """Вырезает запрещённые слова из сообщения, оставляя остальной текст для озвучки."""
    if not text or not blocked_words:
        return text

    terms = sorted(
        {str(w).strip() for w in list(blocked_words) if str(w).strip()},
        key=len,
        reverse=True,
    )
    if not terms:
        return text

    parts = []
    for term in terms:
        escaped = re.escape(term)
        left = r'(?<!\w)' if re.match(r'\w', term[0]) else ''
        right = r'(?!\w)' if re.match(r'\w', term[-1]) else ''
        parts.append(f'{left}{escaped}{right}')

    pattern = re.compile('|'.join(parts), re.IGNORECASE)
    cleaned = pattern.sub('', text)
    if cleaned == text:
        return text

    cleaned = re.sub(r'[ \t]{2,}', ' ', cleaned)
    cleaned = re.sub(r'\s+([,.!?;:…])', r'\1', cleaned)
    cleaned = re.sub(r'([,;:])(?:\s*[,;:])+', r'\1', cleaned)
    cleaned = re.sub(r'[,;:]\s*([.!?…])', r'\1', cleaned)
    cleaned = re.sub(r'^\s*[,;:]+\s*', '', cleaned)
    cleaned = re.sub(r'[,;:]\s*$', '', cleaned)
    cleaned = cleaned.strip()

    if not re.search(r'[A-Za-zА-Яа-яЁё0-9]', cleaned):
        return ''
    return cleaned


def match_phrase_sound(text: str, rules):
    """Возвращает первое совпавшее правило {phrase, audio, skip_tts} (сначала длинные фразы)."""
    if not text or not rules:
        return None

    candidates = []
    for rule in list(rules):
        if not isinstance(rule, dict):
            continue
        phrase = str(rule.get('phrase', '')).strip()
        audio = str(rule.get('audio', '')).strip()
        if phrase and audio:
            candidates.append({
                'phrase': phrase,
                'audio': audio,
                'skip_tts': bool(rule.get('skip_tts', False)),
            })
    if not candidates:
        return None

    candidates.sort(key=lambda r: len(r['phrase']), reverse=True)
    for rule in candidates:
        phrase = rule['phrase']
        escaped = re.escape(phrase)
        left = r'(?<!\w)' if re.match(r'\w', phrase[0]) else ''
        right = r'(?!\w)' if re.match(r'\w', phrase[-1]) else ''
        if re.search(f'{left}{escaped}{right}', text, re.IGNORECASE):
            return rule
    return None


def voice_lang_id(v):
    try:
        return int(v.GetAttribute('Language').split(';')[0], 16) & 0x3FF
    except Exception:
        return None

class BaseTTS:

    def list_voices_by_lang(self):
        return {'ru': [], 'en': []}

    def __init__(self):
        self.q = queue.Queue()
        self.voice_name = ''
        self.volume = 25
        self.is_mock = False
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()
        self.voice_by_lang = {}  # {'ru': 'описание голоса', 'en': '...'}

    def speak(self, text: str):
        text = text.strip()
        if not text:
            return
        if text[-1] not in '.!?…':
            text += '.'
        self.q.put(text)

    def test_voice(self):
        self.speak('Проверка звука. Тестовое сообщение.')

    def list_voices(self):
        raise NotImplementedError

    def _worker(self):
        raise NotImplementedError


class WindowsSapiTTS(BaseTTS):
    def __init__(self):
        super().__init__()
        self.is_mock = False

    def list_voices_by_lang(self):
        res = {'ru': [], 'en': []}
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            sapi = win32com.client.Dispatch('SAPI.SpVoice')
            for v in sapi.GetVoices():
                lid = voice_lang_id(v)
                for key, want in LANG_IDS.items():
                    if lid == want:
                        res[key].append(v.GetDescription())
        except Exception as e:
            print(f'Error grouping voices: {e}')
        return res

    def list_voices(self):
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            sapi = win32com.client.Dispatch('SAPI.SpVoice')
            return [v.GetDescription() for v in sapi.GetVoices()]
        except Exception as e:
            print(f'Error listing Windows SAPI5 voices: {e}')
            return ['Default SAPI5 Voice']

    def _worker(self):
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            sapi = win32com.client.Dispatch('SAPI.SpVoice')
        except Exception as e:
            print(f'SAPI Init Error: {e}')
            return

        voices = list(sapi.GetVoices())

        def find(desc):
            for v in voices:
                if v.GetDescription() == desc:
                    return v
            return None

        def pick(lang, selected):
            want = LANG_IDS.get(lang)
            if want is None:
                return selected
            v = find(self.voice_by_lang.get(lang))
            if v is not None:
                return v
            if lang == 'en':
                for v in voices:
                    if voice_lang_id(v) == want and 'Zira' in v.GetDescription():
                        return v
            for v in voices:
                if voice_lang_id(v) == want:
                    return v
            return selected

        while True:
            text = self.q.get()
            try:
                selected = None
                for v in voices:
                    if v.GetDescription() == self.voice_name:
                        selected = v
                        break
                sapi.Volume = int(self.volume)
                sapi.Rate = RATE
                first = True
                for lang, chunk in split_by_script(text):
                    v = pick(lang, selected)
                    if v is not None:
                        sapi.Voice = v
                    pause = f'<silence msec="{PAUSE_MS}"/>' if first else ''
                    sapi.Speak(pause + escape(chunk), 8)
                    first = False
                time.sleep(TAIL_SEC)
            except Exception as e:
                print(f'SAPI TTS speak error: {e}')


class MockTTS(BaseTTS):
    def __init__(self):
        super().__init__()
        self.is_mock = True

    def list_voices(self):
        return [
            'Microsoft Irina Desktop - Russian',
            'Microsoft David Desktop - English (United States)',
            'Microsoft Zira Desktop - English (United States)'
        ]

    def _worker(self):
        while True:
            _ = self.q.get()
            time.sleep(0.05)


_tts_instance = None


def get_tts_engine() -> BaseTTS:
    global _tts_instance
    if _tts_instance is not None:
        return _tts_instance

    if sys.platform == 'win32':
        try:
            import pythoncom
            import win32com.client
            _tts_instance = WindowsSapiTTS()
            return _tts_instance
        except ImportError:
            pass

    _tts_instance = MockTTS()
    return _tts_instance


def list_voices():
    return get_tts_engine().list_voices()

def list_voices_by_lang():
    return get_tts_engine().list_voices_by_lang()


def default_voice(names, lang):
    if lang == 'en':
        for n in names:
            if 'Zira' in n:
                return n
    return names[0] if names else ''
