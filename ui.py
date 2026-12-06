import sys
from datetime import datetime

from PyQt5.QtCore import QLocale, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit, QPushButton,
    QScrollArea, QSlider, QVBoxLayout, QWidget,
)

from tts import default_voice


# ===================================================================
# 1. ТЕМАТИЗАЦИЯ И СИСТЕМНЫЙ АКЦЕНТ WINDOWS (DWM)
# ===================================================================
DEFAULT_ACCENT = "#D71920"

STYLE_QSS = """
/* Global Settings */
QWidget {
    background-color: #080808;
    color: #FFFFFF;
    font-family: "Monocraft", "Silkscreen", "Consolas", monospace;
    font-size: 11px;
    selection-background-color: @ACCENT@;
    selection-color: #FFFFFF;
}

QLabel {
    background-color: transparent;
}

/* Frameless Window Border */
#centralWidget {
    background-color: #080808;
    border: 1px solid #2B2B2B;
}

#volValLabel {
    color: @ACCENT@;
    font-weight: bold;
}

#rewardsGlyph {
    color: @ACCENT@;
    font-weight: bold;
}

/* Title Bar */
#titleBar {
    background-color: #0C0C0C;
    border-bottom: 1px solid #242424;
    min-height: 38px;
    max-height: 38px;
}

#titleLabel {
    font-size: 11px;
    font-weight: bold;
    color: #FFFFFF;
    letter-spacing: 1px;
    padding-left: 8px;
}

#statusBadgeLive {
    background-color: @ACCENT@;
    color: #FFFFFF;
    border: 1px solid @ACCENT@;
    border-radius: 2px;
    padding: 3px 8px;
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 1px;
}

#statusBadgeIdle {
    background-color: #161616;
    color: #888888;
    border: 1px solid #333333;
    border-radius: 2px;
    padding: 3px 8px;
    font-size: 10px;
    letter-spacing: 1px;
}

#winBtnMin, #winBtnMax, #winBtnClose {
    background-color: transparent;
    border: none;
    color: #AAAAAA;
    font-size: 13px;
    font-weight: bold;
    min-width: 38px;
    min-height: 38px;
    padding: 0px;
}

#winBtnMin:hover, #winBtnMax:hover {
    background-color: #222222;
    color: #FFFFFF;
}

#winBtnClose:hover {
    background-color: @ACCENT@;
    color: #FFFFFF;
}

/* Panels */
QWidget[class="PixelCard"] {
    background-color: #101010;
    border: 1px solid #242424;
    border-radius: 0px;
}

QLabel[class="CardHeader"], .CardHeader {
    font-size: 11px;
    font-weight: bold;
    color: #888888;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-bottom: 6px;
}

/* Buttons */
QPushButton {
    background-color: #181818;
    border: 1px solid #333333;
    border-radius: 0px;
    color: #FFFFFF;
    padding: 6px 12px;
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 0.5px;
}

QPushButton:hover {
    background-color: #262626;
    border: 1px solid #777777;
    color: #FFFFFF;
}

QPushButton:pressed {
    background-color: #FFFFFF;
    border: 1px solid #FFFFFF;
    color: #000000;
}

QPushButton:disabled {
    background-color: #101010;
    border: 1px solid #202020;
    color: #444444;
}

#startBtn {
    background-color: @ACCENT@;
    border: 1px solid @ACCENT@;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 11px;
    padding: 8px 14px;
}

#startBtn:hover {
    background-color: @ACCENT_HOVER@;
    border: 1px solid #FFFFFF;
}

#startBtn:pressed {
    background-color: #FFFFFF;
    color: #000000;
}

#stopBtn {
    background-color: #181818;
    border: 1px solid @ACCENT@;
    color: @ACCENT@;
    font-weight: bold;
    font-size: 11px;
    padding: 8px 14px;
}

#stopBtn:hover {
    background-color: @ACCENT@;
    color: #FFFFFF;
}

#testBtn {
    background-color: #161616;
    border: 1px solid #3A3A3A;
    color: #CCCCCC;
}

#testBtn:hover {
    border: 1px solid @ACCENT@;
    color: #FFFFFF;
}

/* Segmented Buttons */
QPushButton.SegmentBtn {
    background-color: #101010;
    border: 1px solid #242424;
    color: #777777;
    padding: 6px 14px;
    font-size: 10px;
}

QPushButton.SegmentBtn:hover {
    color: #FFFFFF;
    border: 1px solid #444444;
}

QPushButton.SegmentBtn[active="true"] {
    background-color: #FFFFFF;
    border: 1px solid #FFFFFF;
    color: #000000;
    font-weight: bold;
}

/* Inputs & ComboBox */
QLineEdit {
    background-color: #0A0A0A;
    border: 1px solid #262626;
    border-radius: 0px;
    color: #FFFFFF;
    padding: 5px 8px;
    font-size: 11px;
}

QLineEdit:focus {
    border: 1px solid @ACCENT@;
}

QLineEdit:disabled {
    background-color: #060606;
    border: 1px solid #1A1A1A;
    color: #555555;
}

QComboBox {
    background-color: #0A0A0A;
    border: 1px solid #262626;
    border-radius: 0px;
    color: #FFFFFF;
    padding: 5px 8px;
    font-size: 11px;
}

QComboBox:focus, QComboBox:hover {
    border: 1px solid @ACCENT@;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #FFFFFF;
    margin-right: 6px;
}

QComboBox QAbstractItemView {
    background-color: #121212;
    border: 1px solid #333333;
    color: #FFFFFF;
    selection-background-color: @ACCENT@;
    selection-color: #FFFFFF;
    outline: none;
    padding: 4px;
}

/* Checkbox */
QCheckBox {
    background-color: transparent;
    spacing: 8px;
    color: #888888;
    font-size: 10px;
}

QCheckBox:hover {
    color: #FFFFFF;
}

QCheckBox::indicator {
    width: 14px;
    height: 14px;
    background-color: #0A0A0A;
    border: 1px solid #333333;
    border-radius: 0px;
}

QCheckBox::indicator:hover {
    border: 1px solid #FFFFFF;
}

QCheckBox::indicator:checked {
    background-color: #FFFFFF;
    border: 3px solid @ACCENT@;
}

/* Slider */
QSlider::groove:horizontal {
    height: 4px;
    background: #202020;
    border-radius: 0px;
}

QSlider::sub-page:horizontal {
    background: @ACCENT@;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 1px solid #000000;
    width: 10px;
    margin-top: -6px;
    margin-bottom: -6px;
    border-radius: 0px;
}

QSlider::handle:horizontal:hover {
    background: @ACCENT_HOVER@;
}

/* Lists and Text */
QPlainTextEdit {
    background-color: #0A0A0A;
    border: 1px solid #202020;
    color: #E6E6E6;
    font-size: 11px;
    line-height: 1.4;
    padding: 8px;
}

QListWidget {
    background-color: #0A0A0A;
    border: 1px solid #202020;
    color: #FFFFFF;
    padding: 6px;
}

QListWidget::item {
    padding: 4px 6px;
    border-bottom: 1px solid #161616;
}

QListWidget::item:hover {
    background-color: #1A1A1A;
}

QListWidget::item:selected {
    background-color: @ACCENT@;
    color: #FFFFFF;
}

/* Scrollbar */
QScrollBar:vertical {
    background-color: #080808;
    width: 8px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background-color: #242424;
    min-height: 20px;
    border-radius: 0px;
}

QScrollBar::handle:vertical:hover {
    background-color: @ACCENT@;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}

QSizeGrip {
    background: transparent;
    width: 14px;
    height: 14px;
}
"""


def get_system_accent_color(default: str = DEFAULT_ACCENT) -> str:
    """Определяет акцентный цвет Windows из реестра DWM (AccentColor или ColorizationColor)."""
    if sys.platform == 'win32':
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM")
            try:
                val, _ = winreg.QueryValueEx(key, "AccentColor")
                r = val & 0xFF
                g = (val >> 8) & 0xFF
                b = (val >> 16) & 0xFF
                return f"#{r:02x}{g:02x}{b:02x}"
            except FileNotFoundError:
                val, _ = winreg.QueryValueEx(key, "ColorizationColor")
                r = (val >> 16) & 0xFF
                g = (val >> 8) & 0xFF
                b = val & 0xFF
                return f"#{r:02x}{g:02x}{b:02x}"
            finally:
                winreg.CloseKey(key)
        except Exception:
            pass

    try:
        app = QApplication.instance()
        if app:
            col = app.palette().color(QPalette.Highlight)
            if col.isValid() and col.name().lower() not in ('#000000', '#ffffff'):
                return col.name()
    except Exception:
        pass

    return default


def get_accent_hover(hex_color: str) -> str:
    c = QColor(hex_color)
    if c.isValid():
        return c.lighter(120).name()
    return hex_color


def load_stylesheet_with_accent(accent_color: str = None) -> str:
    if not accent_color:
        accent_color = get_system_accent_color()
    hover_color = get_accent_hover(accent_color)

    qss = STYLE_QSS.replace('@ACCENT@', accent_color)
    qss = qss.replace('@ACCENT_HOVER@', hover_color)
    return qss


# ===================================================================
# 2. МУЛЬТИЯЗЫЧНОСТЬ (SYSTEM / RU / EN)
# ===================================================================
TRANSLATIONS = {
    'ru': {
        'title': ':: TWITCH TTS',
        'offline': '( ○ ) ОФФЛАЙН',
        'live': '( ● ) В ЭФИРЕ',
        'tab_log': 'ЛОГ',
        'tab_blacklist': 'ЧЁРНЫЙ СПИСОК',
        'tab_rewards': 'НАГРАДЫ',
        'config_controls': '// НАСТРОЙКИ И УПРАВЛЕНИЕ',
        'language': 'ЯЗЫК ИНТЕРФЕЙСА:',
        'lang_system': 'SYSTEM',
        'lang_ru': 'РУССКИЙ',
        'lang_en': 'ENGLISH',
        'oauth_token': 'OAUTH ТОКЕН:',
        'token_placeholder': 'oauth:xxxxxxxxxxxx',
        'remember_token': 'ЗАПОМНИТЬ ТОКЕН',
        'twitch_channel': 'КАНАЛ TWITCH:',
        'channel_placeholder': 'имя_канала',
        'tts_prefix': 'СИМВОЛ КОМАНДЫ TTS:',
        'tts_prefix_placeholder': 'например: ! или #',
        'nav_settings': 'НАСТРОЙКИ',
        'nav_toggle': '[ ← ]',
        'nav_toggle_expand': '[ → ]',
        'reward_refresh': '[ ЗАГРУЗИТЬ НАГРАДЫ КАНАЛА ]',
        'reward_name': 'НАЗВАНИЕ',
        'reward_id': 'ID НАГРАДЫ',
        'reward_audio': 'АУДИОФАЙЛ',
        'reward_audio_placeholder': 'выберите звуковой файл',
        'reward_remove': '[ УДАЛИТЬ ]',
        'reward_connected_hint': 'Список пользовательских наград загружается из Twitch.\nНужен токен владельца канала с channel:read:redemptions или channel:manage:redemptions.',
        'reward_list_loading': 'Загружаю награды канала...',
        'reward_list_loaded': 'Загружено наград: {count}',
        'reward_list_empty': 'На канале нет пользовательских наград.',
        'reward_list_error': 'Не удалось загрузить награды: {error}',
        'reward_redeemed_log': 'Выкуп награды «{title}» пользователем {user}',
        'audio_not_found': 'Аудиофайл не найден: {path}',
        'audio_playback_error': 'Ошибка воспроизведения аудио: {error}',
        'voice_engine': 'ГОЛОС ОЗВУЧКИ:',
        'volume': 'ГРОМКОСТЬ:',
        'test_voice': '[ ▶ ТЕСТ ЗВУКА ]',
        'start_bot': '[ ▶ ЗАПУСТИТЬ ]',
        'stop_bot': '[ ■ ОСТАНОВИТЬ ]',
        'live_chat_log': '// ЖИВОЙ ЧАТ ТРАНСЛЯЦИИ',
        'auto_scroll': 'АВТОПРОКРУТКА',
        'clear_log': '[ ОЧИСТИТЬ ЛОГ ]',
        'blacklist_title': '// ИГНОРИРУЕМЫЕ (ЧЁРНЫЙ СПИСОК)',
        'username_placeholder': 'никнейм',
        'add_user': '[ + ДОБАВИТЬ ]',
        'remove_selected': '[ - УДАЛИТЬ (DEL) ]',
        'rewards_title': '// БАЛЛЫ КАНАЛА TWITCH',
        'test_speech_log': 'Проверка TTS [{voice}, Громкость {vol}%]: "{text}"',
        'test_phrase': 'Проверка звука. Тестовое сообщение.',
        'connected_as': 'Подключено как {nick}',
        'bot_stopped': 'Бот остановлен',
        'connecting': 'Подключение к Twitch...',
        'error_credentials': 'Ошибка: введите OAuth токен и имя канала',
        'added_blacklist': 'Добавлен в чёрный список: {name}',
        'removed_blacklist': 'Удалён из чёрного списка: {name}',
        'voice_ru': 'РУССКИЙ ГОЛОС:',
        'voice_en': 'АНГЛИЙСКИЙ ГОЛОС:',
    },
    'en': {
        'title': ':: TWITCH TTS',
        'offline': '( ○ ) OFFLINE',
        'live': '( ● ) LIVE',
        'tab_log': 'LOG',
        'tab_blacklist': 'BLACKLIST',
        'tab_rewards': 'REWARDS',
        'config_controls': '// CONFIG & CONTROLS',
        'language': 'INTERFACE LANGUAGE:',
        'lang_system': 'SYSTEM',
        'lang_ru': 'РУССКИЙ',
        'lang_en': 'ENGLISH',
        'oauth_token': 'OAUTH TOKEN:',
        'token_placeholder': 'oauth:xxxxxxxxxxxx',
        'remember_token': 'REMEMBER TOKEN',
        'twitch_channel': 'TWITCH CHANNEL:',
        'channel_placeholder': 'channel_name',
        'tts_prefix': 'TTS COMMAND PREFIX:',
        'tts_prefix_placeholder': 'for example: ! or #',
        'nav_settings': 'SETTINGS',
        'nav_toggle': '[ ← ]',
        'nav_toggle_expand': '[ → ]',
        'reward_refresh': '[ LOAD CHANNEL REWARDS ]',
        'reward_name': 'REWARD NAME',
        'reward_id': 'REWARD ID',
        'reward_audio': 'AUDIO FILE',
        'reward_audio_placeholder': 'choose an audio file',
        'reward_remove': '[ REMOVE ]',
        'reward_connected_hint': 'Custom rewards are loaded from Twitch.\nRequires broadcaster token with channel:read:redemptions or channel:manage:redemptions.',
        'reward_list_loading': 'Loading channel rewards...',
        'reward_list_loaded': 'Rewards loaded: {count}',
        'reward_list_empty': 'This channel has no custom rewards.',
        'reward_list_error': 'Could not load rewards: {error}',
        'reward_redeemed_log': 'Reward "{title}" redeemed by {user}',
        'audio_not_found': 'Audio file not found: {path}',
        'audio_playback_error': 'Audio playback error: {error}',
        'voice_engine': 'VOICE ENGINE:',
        'volume': 'VOLUME:',
        'test_voice': '[ ▶ TEST VOICE ]',
        'start_bot': '[ ▶ START BOT ]',
        'stop_bot': '[ ■ STOP BOT ]',
        'live_chat_log': '// LIVE CHAT LOG',
        'auto_scroll': 'AUTO-SCROLL',
        'clear_log': '[ CLEAR LOG ]',
        'blacklist_title': '// IGNORED USERS (BLACKLIST)',
        'username_placeholder': 'username',
        'add_user': '[ + ADD ]',
        'remove_selected': '[ - REMOVE SELECTED (DEL) ]',
        'rewards_title': '// TWITCH CHANNEL POINTS',
        'test_speech_log': 'Testing TTS [{voice}, Vol {vol}%]: "{text}"',
        'test_phrase': 'Audio check. Speech synthesis system active.',
        'connected_as': 'Connected as {nick}',
        'bot_stopped': 'Bot stopped',
        'connecting': 'Connecting to Twitch...',
        'error_credentials': 'Error: Enter OAuth token and Channel name',
        'added_blacklist': 'Added to blacklist: {name}',
        'removed_blacklist': 'Removed from blacklist: {name}',
        'voice_ru': 'RUSSIAN VOICE:',
        'voice_en': 'ENGLISH VOICE:',
    }
}

_current_lang = 'en'
_configured_mode = 'auto'


def detect_system_language() -> str:
    try:
        sys_loc = QLocale.system().name().lower()
        if sys_loc.startswith('ru'):
            return 'ru'
    except Exception:
        pass

    if sys.platform == 'win32':
        try:
            import ctypes
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            if (lang_id & 0x3FF) == 0x19:
                return 'ru'
        except Exception:
            pass

    return 'en'


def set_language(mode: str):
    global _current_lang, _configured_mode
    _configured_mode = mode if mode in ('auto', 'ru', 'en') else 'auto'
    if _configured_mode == 'auto':
        _current_lang = detect_system_language()
    else:
        _current_lang = _configured_mode


def get_current_language() -> str:
    return _current_lang


def t(key: str, **kwargs) -> str:
    lang_dict = TRANSLATIONS.get(_current_lang, TRANSLATIONS['en'])
    text = lang_dict.get(key, TRANSLATIONS['en'].get(key, key))
    if kwargs:
        return text.format(**kwargs)
    return text


# ===================================================================
# 4. ПОЛЬЗОВАТЕЛЬСКИЙ ИНТЕРФЕЙС (ПИКСЕЛЬНЫЙ ДИЗАЙН)
# ===================================================================
class AppTitleBar(QWidget):
    """Безрамочный заголовок с кнопками управления окном и статусом."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName('titleBar')
        self._drag_pos = None
        self._is_live = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(10)

        self.title_label = QLabel(t('title'))
        self.title_label.setObjectName('titleLabel')
        layout.addWidget(self.title_label)

        layout.addStretch()

        self.status_badge = QLabel(t('offline'))
        self.status_badge.setObjectName('statusBadgeIdle')
        layout.addWidget(self.status_badge)

        self.min_btn = QPushButton('—')
        self.min_btn.setObjectName('winBtnMin')
        self.min_btn.setCursor(Qt.PointingHandCursor)
        self.min_btn.clicked.connect(self._minimize_window)
        layout.addWidget(self.min_btn)

        self.max_btn = QPushButton('□')
        self.max_btn.setObjectName('winBtnMax')
        self.max_btn.setCursor(Qt.PointingHandCursor)
        self.max_btn.clicked.connect(self._toggle_maximize)
        layout.addWidget(self.max_btn)

        self.close_btn = QPushButton('✕')
        self.close_btn.setObjectName('winBtnClose')
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.clicked.connect(self._close_window)
        layout.addWidget(self.close_btn)

    def set_status(self, is_live: bool, text: str = None):
        self._is_live = is_live
        if is_live:
            self.status_badge.setText(text or t('live'))
            self.status_badge.setObjectName('statusBadgeLive')
        else:
            self.status_badge.setText(text or t('offline'))
            self.status_badge.setObjectName('statusBadgeIdle')

        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)

    def update_texts(self):
        self.title_label.setText(t('title'))
        self.set_status(self._is_live)

    def _minimize_window(self):
        w = self.window()
        if w:
            w.showMinimized()

    def _toggle_maximize(self):
        w = self.window()
        if w:
            if w.isMaximized():
                w.showNormal()
                self.max_btn.setText('□')
            else:
                w.showMaximized()
                self.max_btn.setText('❐')

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._toggle_maximize()
            event.accept()

    def _close_window(self):
        w = self.window()
        if w:
            w.close()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            w = self.window()
            handle = w.windowHandle() if w else None
            if handle and hasattr(handle, 'startSystemMove'):
                handle.startSystemMove()
                event.accept()
                return
            self._drag_pos = event.globalPos() - self.window().pos()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_pos is not None:
            self.window().move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


class SidebarNavigation(QWidget):
    tab_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')
        self.expanded = True
        self.current_index = 0
        self.buttons = []

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(8, 8, 8, 8)
        self.layout.setSpacing(6)

        self.toggle_btn = QPushButton(t('nav_toggle'))
        self.toggle_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_btn.clicked.connect(self.toggle)
        self.layout.addWidget(self.toggle_btn)

        self.items = [
            ('[ S ]', 'nav_settings'),
            ('[ L ]', 'tab_log'),
            ('[ B ]', 'tab_blacklist'),
            ('[ R ]', 'tab_rewards'),
        ]
        for i, (glyph, label_key) in enumerate(self.items):
            btn = QPushButton(f'{glyph}  {t(label_key)}')
            btn.setProperty('class', 'SegmentBtn')
            btn.setProperty('active', 'true' if i == 0 else 'false')
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, idx=i: self.set_index(idx))
            self.layout.addWidget(btn)
            self.buttons.append((btn, glyph, label_key))

        self.layout.addStretch()
        self.start_btn = QPushButton(t('start_bot'))
        self.start_btn.setObjectName('startBtn')
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.layout.addWidget(self.start_btn)
        self.setFixedWidth(190)

    def toggle(self):
        self.expanded = not self.expanded
        self.setFixedWidth(190 if self.expanded else 64)
        self.toggle_btn.setText(t('nav_toggle_expand') if not self.expanded else t('nav_toggle'))
        for btn, glyph, label_key in self.buttons:
            btn.setText(f'{glyph}  {t(label_key)}' if self.expanded else glyph)
        self.update_running_state(self.start_btn.objectName() == 'stopBtn')

    def set_index(self, index):
        if not 0 <= index < len(self.buttons):
            return
        self.current_index = index
        for i, (btn, _, _) in enumerate(self.buttons):
            active = i == index
            btn.setProperty('active', 'true' if active else 'false')
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.tab_changed.emit(index)

    def update_texts(self, is_running=False):
        self.toggle_btn.setText(
            t('nav_toggle_expand') if not self.expanded else t('nav_toggle')
        )
        for btn, glyph, label_key in self.buttons:
            btn.setText(f'{glyph}  {t(label_key)}' if self.expanded else glyph)
        self.update_running_state(is_running)

    def update_running_state(self, is_running):
        if self.expanded:
            self.start_btn.setText(t('stop_bot') if is_running else t('start_bot'))
        else:
            self.start_btn.setText('[ ■ ]' if is_running else '[ ▶ ]')
        self.start_btn.setObjectName('stopBtn' if is_running else 'startBtn')
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)


class SegmentedSwitch(QWidget):
    tab_changed = pyqtSignal(int)

    def __init__(self, tabs, parent=None):
        super().__init__(parent)
        self.buttons = []
        self.current_index = 0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        for i, text in enumerate(tabs):
            btn = QPushButton(text)
            btn.setProperty('class', 'SegmentBtn')
            btn.setCursor(Qt.PointingHandCursor)
            btn.setProperty('active', 'true' if i == 0 else 'false')
            btn.clicked.connect(lambda _, idx=i: self.set_index(idx))
            layout.addWidget(btn)
            self.buttons.append(btn)

    def set_index(self, index: int):
        if index == self.current_index:
            return
        self.current_index = index
        for i, btn in enumerate(self.buttons):
            is_active = (i == index)
            btn.setProperty('active', 'true' if is_active else 'false')
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.tab_changed.emit(index)

    def update_texts(self, tabs):
        for i, text in enumerate(tabs):
            if i < len(self.buttons):
                self.buttons[i].setText(text)


class ControlsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        content.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        self.hdr = QLabel(t('config_controls'))
        self.hdr.setProperty('class', 'CardHeader')
        layout.addWidget(self.hdr)

        self.lang_lbl = QLabel(t('language'))
        layout.addWidget(self.lang_lbl)

        self.lang_box = QComboBox()
        self.lang_box.addItem(f"[ · ] {t('lang_system')}", 'auto')
        self.lang_box.addItem(f"[ RU ] {t('lang_ru')}", 'ru')
        self.lang_box.addItem(f"[ EN ] {t('lang_en')}", 'en')
        layout.addWidget(self.lang_box)

        layout.addSpacing(4)

        self.token_lbl = QLabel(t('oauth_token'))
        layout.addWidget(self.token_lbl)

        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.Password)
        self.token_edit.setPlaceholderText(t('token_placeholder'))
        layout.addWidget(self.token_edit)

        self.remember_check = QCheckBox(t('remember_token'))
        layout.addWidget(self.remember_check)

        layout.addSpacing(4)

        self.channel_lbl = QLabel(t('twitch_channel'))
        layout.addWidget(self.channel_lbl)

        self.channel_edit = QLineEdit()
        self.channel_edit.setPlaceholderText(t('channel_placeholder'))
        layout.addWidget(self.channel_edit)

        layout.addSpacing(4)

        self.prefix_lbl = QLabel(t('tts_prefix'))
        layout.addWidget(self.prefix_lbl)
        self.prefix_edit = QLineEdit()
        self.prefix_edit.setText('!')
        self.prefix_edit.setMaxLength(16)
        self.prefix_edit.setPlaceholderText(t('tts_prefix_placeholder'))
        layout.addWidget(self.prefix_edit)

        layout.addSpacing(4)

        self.voice_ru_lbl = QLabel(t('voice_ru'))
        layout.addWidget(self.voice_ru_lbl)
        self.voice_ru_box = QComboBox()
        layout.addWidget(self.voice_ru_box)

        self.voice_en_lbl = QLabel(t('voice_en'))
        layout.addWidget(self.voice_en_lbl)
        self.voice_en_box = QComboBox()
        layout.addWidget(self.voice_en_box)

        self.voice_box = self.voice_ru_box

        layout.addSpacing(4)

        vol_header = QHBoxLayout()
        self.vol_lbl = QLabel(t('volume'))
        vol_header.addWidget(self.vol_lbl)
        vol_header.addStretch()

        self.vol_val_lbl = QLabel('25%')
        self.vol_val_lbl.setObjectName('volValLabel')
        vol_header.addWidget(self.vol_val_lbl)
        layout.addLayout(vol_header)

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(25)
        self.volume_slider.valueChanged.connect(lambda v: self.vol_val_lbl.setText(f'{v}%'))
        layout.addWidget(self.volume_slider)
        layout.addStretch()

        scroll.setWidget(content)
        root_layout.addWidget(scroll, stretch=1)

        self.test_btn = QPushButton(t('test_voice'))
        self.test_btn.setObjectName('testBtn')
        self.test_btn.setCursor(Qt.PointingHandCursor)
        test_footer = QWidget()
        footer_layout = QVBoxLayout(test_footer)
        footer_layout.setContentsMargins(14, 8, 14, 14)
        footer_layout.addWidget(self.test_btn)
        root_layout.addWidget(test_footer)

    def set_voices(self, by_lang, all_voices, saved=None):
        saved = saved or {}
        for box, lang in ((self.voice_ru_box, 'ru'), (self.voice_en_box, 'en')):
            names = by_lang.get(lang) or all_voices
            box.clear()
            box.addItems(names)
            want = saved.get(lang) or default_voice(names, lang)
            idx = box.findText(want)
            box.setCurrentIndex(idx if idx >= 0 else 0)

    def update_texts(self):
        self.hdr.setText(t('config_controls'))
        self.lang_lbl.setText(t('language'))

        curr_data = self.lang_box.currentData()
        self.lang_box.blockSignals(True)
        self.lang_box.setItemText(0, f"[ · ] {t('lang_system')}")
        self.lang_box.setItemText(1, f"[ RU ] {t('lang_ru')}")
        self.lang_box.setItemText(2, f"[ EN ] {t('lang_en')}")
        idx = self.lang_box.findData(curr_data)
        if idx >= 0:
            self.lang_box.setCurrentIndex(idx)
        self.lang_box.blockSignals(False)

        self.token_lbl.setText(t('oauth_token'))
        self.token_edit.setPlaceholderText(t('token_placeholder'))
        self.remember_check.setText(t('remember_token'))
        self.channel_lbl.setText(t('twitch_channel'))
        self.channel_edit.setPlaceholderText(t('channel_placeholder'))
        self.prefix_lbl.setText(t('tts_prefix'))
        self.prefix_edit.setPlaceholderText(t('tts_prefix_placeholder'))
        self.voice_ru_lbl.setText(t('voice_ru'))
        self.voice_en_lbl.setText(t('voice_en'))
        self.vol_lbl.setText(t('volume'))
        self.test_btn.setText(t('test_voice'))


class LogPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        top_layout = QHBoxLayout()
        self.hdr = QLabel(t('live_chat_log'))
        self.hdr.setProperty('class', 'CardHeader')
        top_layout.addWidget(self.hdr)
        top_layout.addStretch()

        self.auto_scroll_check = QCheckBox(t('auto_scroll'))
        self.auto_scroll_check.setChecked(True)
        top_layout.addWidget(self.auto_scroll_check)

        self.clear_btn = QPushButton(t('clear_log'))
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.clicked.connect(self.clear_log)
        top_layout.addWidget(self.clear_btn)

        layout.addLayout(top_layout)

        self.log_text = QPlainTextEdit()
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)

    def append_message(self, message: str):
        now = datetime.now().strftime('%H:%M:%S')
        self.log_text.appendPlainText(f'[{now}] {message}')
        if self.auto_scroll_check.isChecked():
            sb = self.log_text.verticalScrollBar()
            sb.setValue(sb.maximum())

    def clear_log(self):
        self.log_text.clear()

    def update_texts(self):
        self.hdr.setText(t('live_chat_log'))
        self.auto_scroll_check.setText(t('auto_scroll'))
        self.clear_btn.setText(t('clear_log'))


class BlacklistListWidget(QListWidget):
    delete_pressed = pyqtSignal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete:
            self.delete_pressed.emit()
            event.accept()
        else:
            super().keyPressEvent(event)


class BlacklistPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.hdr = QLabel(t('blacklist_title'))
        self.hdr.setProperty('class', 'CardHeader')
        layout.addWidget(self.hdr)

        add_layout = QHBoxLayout()
        add_layout.setSpacing(6)

        self.user_edit = QLineEdit()
        self.user_edit.setPlaceholderText(t('username_placeholder'))
        add_layout.addWidget(self.user_edit)

        self.add_btn = QPushButton(t('add_user'))
        self.add_btn.setCursor(Qt.PointingHandCursor)
        add_layout.addWidget(self.add_btn)

        layout.addLayout(add_layout)

        self.users_list = BlacklistListWidget()
        layout.addWidget(self.users_list)

        self.remove_btn = QPushButton(t('remove_selected'))
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        layout.addWidget(self.remove_btn)

    def update_texts(self):
        self.hdr.setText(t('blacklist_title'))
        self.user_edit.setPlaceholderText(t('username_placeholder'))
        self.add_btn.setText(t('add_user'))
        self.remove_btn.setText(t('remove_selected'))


class RewardConfigRow(QFrame):
    def __init__(self, data=None, parent=None):
        super().__init__(parent)
        self.setProperty('class', 'PixelCard')
        data = data or {}

        layout = QGridLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)
        layout.setColumnStretch(1, 1)

        self.name_lbl = QLabel(t('reward_name'))
        layout.addWidget(self.name_lbl, 0, 0)
        self.title_edit = QLineEdit(str(data.get('title', '')))
        self.title_edit.setReadOnly(True)
        layout.addWidget(self.title_edit, 0, 1)

        self.id_lbl = QLabel(t('reward_id'))
        layout.addWidget(self.id_lbl, 1, 0)
        self.id_edit = QLineEdit(str(data.get('id', '')))
        self.id_edit.setReadOnly(True)
        layout.addWidget(self.id_edit, 1, 1)

        self.audio_lbl = QLabel(t('reward_audio'))
        layout.addWidget(self.audio_lbl, 2, 0)
        audio_layout = QHBoxLayout()
        self.audio_edit = QLineEdit(str(data.get('audio', '')))
        self.audio_edit.setPlaceholderText(t('reward_audio_placeholder'))
        audio_layout.addWidget(self.audio_edit, 1)
        self.browse_btn = QPushButton('...')
        self.browse_btn.setFixedWidth(40)
        self.browse_btn.clicked.connect(self.browse_audio)
        audio_layout.addWidget(self.browse_btn)
        layout.addLayout(audio_layout, 2, 1)
        self.remove_btn = QPushButton(t('reward_remove'))
        layout.addWidget(self.remove_btn, 3, 1)

    def browse_audio(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            t('reward_audio'),
            self.audio_edit.text(),
            'Audio files (*.wav *.mp3 *.ogg *.flac *.m4a);;All files (*.*)',
        )
        if path:
            self.audio_edit.setText(path)

    def to_dict(self):
        return {
            'title': self.title_edit.text().strip(),
            'id': self.id_edit.text().strip(),
            'audio': self.audio_edit.text().strip(),
        }

    def update_texts(self):
        self.name_lbl.setText(t('reward_name'))
        self.id_lbl.setText(t('reward_id'))
        self.audio_lbl.setText(t('reward_audio'))
        self.remove_btn.setText(t('reward_remove'))
        self.audio_edit.setPlaceholderText(t('reward_audio_placeholder'))


class RewardsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')
        self.rows = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        self.title = QLabel(t('rewards_title'))
        self.title.setProperty('class', 'CardHeader')
        layout.addWidget(self.title)

        self.desc = QLabel(t('reward_connected_hint'))
        self.desc.setWordWrap(True)
        self.desc.setStyleSheet('color: #666666; font-size: 10px; line-height: 1.6;')
        layout.addWidget(self.desc)

        self.refresh_btn = QPushButton(t('reward_refresh'))
        self.refresh_btn.clicked.connect(lambda: self.refresh_requested.emit())
        layout.addWidget(self.refresh_btn)

        self.status = QLabel('')
        self.status.setStyleSheet('color: @ACCENT@;')
        layout.addWidget(self.status)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_content = QWidget()
        self.list_layout = QVBoxLayout(self.list_content)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch()
        self.scroll.setWidget(self.list_content)
        layout.addWidget(self.scroll, 1)

    refresh_requested = pyqtSignal()

    def add_reward(self, data=None):
        row = RewardConfigRow(data, self.list_content)
        row.remove_btn.clicked.connect(lambda: self.remove_reward(row))
        self.rows.append(row)
        self.list_layout.insertWidget(self.list_layout.count() - 1, row)
        return row

    def remove_reward(self, row):
        if row in self.rows:
            self.rows.remove(row)
            row.deleteLater()

    def load_rewards(self, rewards):
        for row in self.rows:
            row.deleteLater()
        self.rows = []
        for data in rewards:
            self.add_reward(data)

    def load_channel_rewards(self, rewards):
        audio_by_id = {
            reward['id']: reward['audio']
            for reward in self.reward_configs()
            if reward['id']
        }
        entries = [
            {
                'id': str(reward.get('id', '')),
                'title': str(reward.get('title', '')),
                'audio': audio_by_id.get(str(reward.get('id', '')), ''),
            }
            for reward in rewards
            if reward.get('id')
        ]
        self.load_rewards(entries)

    def reward_configs(self):
        return [row.to_dict() for row in self.rows]

    def update_texts(self):
        self.title.setText(t('rewards_title'))
        self.desc.setText(t('reward_connected_hint'))
        self.refresh_btn.setText(t('reward_refresh'))
        for row in self.rows:
            row.update_texts()
