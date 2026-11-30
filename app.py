import asyncio
import json
import os
import sys

from PyQt5.QtCore import QEvent, QRect, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QFontDatabase, QIcon, QKeySequence
from PyQt5.QtWidgets import (
    QApplication, QHBoxLayout, QMainWindow, QShortcut, QSizeGrip, QStackedWidget,
    QVBoxLayout, QWidget,
)
from twitchio.ext import commands

from tts import get_tts_engine, list_voices, list_voices_by_lang
from ui import (
    AppTitleBar, BlacklistPanel, ControlsPanel, LogPanel, RewardsPlaceholder,
    SegmentedSwitch, TRANSLATIONS, load_stylesheet_with_accent, set_language, t,
)


def resource_path(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

SETTINGS_PATH = os.path.join(APP_DIR, 'settings.json')


# ===================================================================
# 5. TWITCH BOT И ФОНОВЫЙ ПОТОК
# ===================================================================
class TwitchBot(commands.Bot):
    def __init__(self, token, channel, loop, on_log, on_text, blacklist):
        super().__init__(token=token, prefix='!!!',
                         initial_channels=[channel], loop=loop)
        self.on_log = on_log
        self.on_text = on_text
        self.blacklist = blacklist

    async def event_ready(self):
        self.on_log(t('connected_as', nick=self.nick))

    async def event_message(self, message):
        if message.echo or not message.content:
            return
        if message.author.name.lower() in self.blacklist:
            return

        content = message.content
        text = None
        if content.startswith(('!tts ', '!ттс ')):
            text = content[5:]
        elif content.startswith('!'):
            text = content[1:]

        if text and text.strip():
            self.on_log(f'{message.author.name}: {text}')
            self.on_text(text)


class BotThread(QThread):
    log = pyqtSignal(str)
    stopped = pyqtSignal()

    def __init__(self, token, channel, tts, blacklist):
        super().__init__()
        self.token = token.replace('oauth:', '').strip()
        self.channel = channel.strip().lstrip('#')
        self.tts = tts
        self.blacklist = blacklist
        self.loop = None
        self.bot = None

    def run(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.bot = TwitchBot(self.token, self.channel, self.loop,
                                 self.log.emit, self.tts.speak, self.blacklist)
            self.loop.run_until_complete(self.bot.start())
        except Exception as e:
            self.log.emit(f'Error: {e}')
        finally:
            self.loop.close()
            self.stopped.emit()

    def stop(self):
        if self.bot and self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self.bot.close(), self.loop)


# ===================================================================
# 6. ГЛАВНОЕ ОКНО ПРИЛОЖЕНИЯ
# ===================================================================
class Window(QMainWindow):
    BORDER_MARGIN = 6

    def __init__(self):
        super().__init__()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowSystemMenuHint | Qt.WindowMinMaxButtonsHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.resize(900, 570)
        self.setMinimumSize(850, 530)

        self._resize_edge = None
        self._resize_start_pos = None
        self._resize_start_geo = None

        icon_path = resource_path(os.path.join('assets', 'icon.png'))
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.tts = get_tts_engine()
        self.thread = None
        self.blacklist = set()

        self._setup_ui()
        self._populate_voices()
        self.load_settings()
        self.apply_audio()
        self._connect_signals()

        self.setMouseTracking(True)
        self.central_widget.setMouseTracking(True)
        self.central_widget.installEventFilter(self)

        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(14, 14)

    def _setup_ui(self):
        self.central_widget = QWidget(self)
        self.central_widget.setObjectName('centralWidget')
        self.setCentralWidget(self.central_widget)

        root_layout = QVBoxLayout(self.central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.title_bar = AppTitleBar(self)
        root_layout.addWidget(self.title_bar)

        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(12, 12, 12, 12)
        content_layout.setSpacing(12)

        self.controls_panel = ControlsPanel(self)
        self.controls_panel.setFixedWidth(330)
        content_layout.addWidget(self.controls_panel)

        right_container = QWidget(self)
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        self.tabs_switch = SegmentedSwitch([t('tab_log'), t('tab_blacklist'), t('tab_rewards')], self)
        right_layout.addWidget(self.tabs_switch)

        self.stacked_widget = QStackedWidget(self)
        self.log_panel = LogPanel(self)
        self.blacklist_panel = BlacklistPanel(self)
        self.rewards_panel = RewardsPlaceholder(self)

        self.stacked_widget.addWidget(self.log_panel)
        self.stacked_widget.addWidget(self.blacklist_panel)
        self.stacked_widget.addWidget(self.rewards_panel)

        right_layout.addWidget(self.stacked_widget)
        content_layout.addWidget(right_container, stretch=1)

        root_layout.addLayout(content_layout)

    def _populate_voices(self):
        all_voices = list_voices()
        by_lang = list_voices_by_lang()
        self.controls_panel.set_voices(by_lang, all_voices)

    def _connect_signals(self):
        self.tabs_switch.tab_changed.connect(self.stacked_widget.setCurrentIndex)
        self.controls_panel.lang_box.currentIndexChanged.connect(self.on_language_changed)
        self.controls_panel.voice_ru_box.currentTextChanged.connect(self.apply_audio)
        self.controls_panel.voice_en_box.currentTextChanged.connect(self.apply_audio)
        self.controls_panel.volume_slider.valueChanged.connect(self.apply_audio)
        self.controls_panel.test_btn.clicked.connect(self.test_speech)
        self.controls_panel.start_btn.clicked.connect(self.toggle_bot)

        self.blacklist_panel.add_btn.clicked.connect(self.add_blacklist)
        self.blacklist_panel.user_edit.returnPressed.connect(self.add_blacklist)
        self.blacklist_panel.remove_btn.clicked.connect(self.remove_blacklist)
        self.blacklist_panel.users_list.delete_pressed.connect(self.remove_blacklist)

        self.del_shortcut = QShortcut(QKeySequence(Qt.Key_Delete), self.blacklist_panel.users_list)
        self.del_shortcut.activated.connect(self.remove_blacklist)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'size_grip'):
            self.size_grip.move(self.width() - self.size_grip.width() - 2,
                                self.height() - self.size_grip.height() - 2)

    def _get_edge_flags(self, pos):
        if self.isMaximized():
            return None, None
        w, h = self.width(), self.height()
        x, y = pos.x(), pos.y()
        m = self.BORDER_MARGIN

        left = x <= m
        right = x >= w - m
        top = y <= m
        bottom = y >= h - m

        if top and left:
            return (Qt.TopEdge | Qt.LeftEdge), Qt.SizeFDiagCursor
        if top and right:
            return (Qt.TopEdge | Qt.RightEdge), Qt.SizeBDiagCursor
        if bottom and left:
            return (Qt.BottomEdge | Qt.LeftEdge), Qt.SizeBDiagCursor
        if bottom and right:
            return (Qt.BottomEdge | Qt.RightEdge), Qt.SizeFDiagCursor
        if left:
            return Qt.LeftEdge, Qt.SizeHorCursor
        if right:
            return Qt.RightEdge, Qt.SizeHorCursor
        if top:
            return Qt.TopEdge, Qt.SizeVerCursor
        if bottom:
            return Qt.BottomEdge, Qt.SizeVerCursor
        return None, None

    def eventFilter(self, obj, event):
        if obj == self.central_widget and not self.isMaximized():
            if event.type() == QEvent.MouseMove:
                pos = self.mapFromGlobal(event.globalPos())
                edge, cursor = self._get_edge_flags(pos)
                if cursor:
                    self.setCursor(cursor)
                else:
                    self.unsetCursor()
            elif event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                pos = self.mapFromGlobal(event.globalPos())
                edge, _ = self._get_edge_flags(pos)
                if edge:
                    handle = self.windowHandle()
                    if handle and hasattr(handle, 'startSystemResize'):
                        handle.startSystemResize(edge)
                        return True
                    self._resize_edge = edge
                    self._resize_start_pos = event.globalPos()
                    self._resize_start_geo = self.geometry()
                    return True
        return super().eventFilter(obj, event)

    def mouseMoveEvent(self, event):
        if self._resize_edge and self._resize_start_geo:
            diff = event.globalPos() - self._resize_start_pos
            geo = QRect(self._resize_start_geo)
            min_w = self.minimumWidth()
            min_h = self.minimumHeight()

            if self._resize_edge & Qt.LeftEdge:
                new_w = max(min_w, geo.width() - diff.x())
                geo.setLeft(geo.right() - new_w)
            if self._resize_edge & Qt.RightEdge:
                new_w = max(min_w, geo.width() + diff.x())
                geo.setWidth(new_w)
            if self._resize_edge & Qt.TopEdge:
                new_h = max(min_h, geo.height() - diff.y())
                geo.setTop(geo.bottom() - new_h)
            if self._resize_edge & Qt.BottomEdge:
                new_h = max(min_h, geo.height() + diff.y())
                geo.setHeight(new_h)

            self.setGeometry(geo)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._resize_edge = None
        self._resize_start_pos = None
        self._resize_start_geo = None
        self.unsetCursor()
        super().mouseReleaseEvent(event)

    def on_language_changed(self, idx):
        mode = self.controls_panel.lang_box.itemData(idx) or 'auto'
        set_language(mode)
        self.update_ui_texts()

    def update_ui_texts(self):
        is_running = bool(self.thread and self.thread.isRunning())
        self.title_bar.update_texts()
        self.controls_panel.update_texts(is_running=is_running)
        self.tabs_switch.update_texts([t('tab_log'), t('tab_blacklist'), t('tab_rewards')])
        self.log_panel.update_texts()
        self.blacklist_panel.update_texts()
        self.rewards_panel.update_texts()

    def apply_audio(self, *_):
        c = self.controls_panel
        ru = c.voice_ru_box.currentText()
        en = c.voice_en_box.currentText()
        self.tts.voice_by_lang = {'ru': ru, 'en': en}
        self.tts.voice_name = ru or en
        self.tts.volume = c.volume_slider.value()

    def test_speech(self):
        self.apply_audio()
        phrase = f"{TRANSLATIONS['ru']['test_phrase']} {TRANSLATIONS['en']['test_phrase']}"
        voices = f"{self.tts.voice_by_lang.get('ru', '')} / {self.tts.voice_by_lang.get('en', '')}"
        self.append_log(t('test_speech_log', voice=voices, vol=self.tts.volume, text=phrase))
        self.tts.speak(phrase)

    def append_log(self, text):
        self.log_panel.append_message(text)

    def add_blacklist(self):
        name = self.blacklist_panel.user_edit.text().strip().lower()
        if not name:
            return
        self.blacklist.add(name)
        self.blacklist_panel.user_edit.clear()
        self.refresh_blacklist()
        self.append_log(t('added_blacklist', name=name))

    def remove_blacklist(self):
        for item in self.blacklist_panel.users_list.selectedItems():
            name = item.text().lower()
            self.blacklist.discard(name)
            self.append_log(t('removed_blacklist', name=name))
        self.refresh_blacklist()

    def refresh_blacklist(self):
        self.blacklist_panel.users_list.clear()
        for name in sorted(self.blacklist):
            self.blacklist_panel.users_list.addItem(name)

    def toggle_bot(self):
        if self.thread and self.thread.isRunning():
            self.controls_panel.start_btn.setEnabled(False)
            self.thread.stop()
        else:
            token = self.controls_panel.token_edit.text().strip()
            channel = self.controls_panel.channel_edit.text().strip()
            if not token or not channel:
                self.append_log(t('error_credentials'))
                return

            self._set_ui_running_state(True)
            self.append_log(t('connecting'))
            self.thread = BotThread(token, channel, self.tts, self.blacklist)
            self.thread.log.connect(self.append_log)
            self.thread.stopped.connect(self.on_bot_stopped)
            self.thread.start()

    def _set_ui_running_state(self, is_running):
        self.title_bar.set_status(is_running)
        self.controls_panel.token_edit.setEnabled(not is_running)
        self.controls_panel.channel_edit.setEnabled(not is_running)
        self.controls_panel.remember_check.setEnabled(not is_running)
        self.controls_panel.start_btn.setEnabled(True)

        if is_running:
            self.controls_panel.start_btn.setText(t('stop_bot'))
            self.controls_panel.start_btn.setObjectName('stopBtn')
        else:
            self.controls_panel.start_btn.setText(t('start_bot'))
            self.controls_panel.start_btn.setObjectName('startBtn')

        self.controls_panel.start_btn.style().unpolish(self.controls_panel.start_btn)
        self.controls_panel.start_btn.style().polish(self.controls_panel.start_btn)

    def on_bot_stopped(self):
        self.thread = None
        self._set_ui_running_state(False)
        self.append_log(t('bot_stopped'))

    def load_settings(self):
        if not os.path.exists(SETTINGS_PATH):
            return
        try:
            with open(SETTINGS_PATH, 'r', encoding='utf-8') as f:
                s = json.load(f)
        except Exception:
            return

        lang_mode = s.get('language', 'auto')
        idx = self.controls_panel.lang_box.findData(lang_mode)
        if idx < 0:
            idx = 0
        self.controls_panel.lang_box.blockSignals(True)
        self.controls_panel.lang_box.setCurrentIndex(idx)
        self.controls_panel.lang_box.blockSignals(False)
        set_language(lang_mode)
        self.update_ui_texts()

        self.controls_panel.channel_edit.setText(s.get('channel', ''))
        token = s.get('token', '')
        self.controls_panel.token_edit.setText(token)
        self.controls_panel.remember_check.setChecked(bool(token))

        vol = s.get('volume', 25)
        self.controls_panel.volume_slider.setValue(vol)
        self.controls_panel.vol_val_lbl.setText(f'{vol}%')

        c = self.controls_panel
        for box, key in ((c.voice_ru_box, 'voice_ru'), (c.voice_en_box, 'voice_en')):
            i = box.findText(s.get(key) or s.get('voice', ''))
            if i >= 0:
                box.setCurrentIndex(i)

        self.blacklist.update(str(n).lower() for n in s.get('blacklist', []))
        self.refresh_blacklist()

    def closeEvent(self, event):
        s = {
            'channel': self.controls_panel.channel_edit.text(),
            'voice_ru': self.controls_panel.voice_ru_box.currentText(),
            'voice_en': self.controls_panel.voice_en_box.currentText(),
            'volume': self.controls_panel.volume_slider.value(),
            'token': (self.controls_panel.token_edit.text()
                      if self.controls_panel.remember_check.isChecked() else ''),
            'blacklist': sorted(self.blacklist),
            'language': self.controls_panel.lang_box.currentData() or 'auto',
        }
        try:
            with open(SETTINGS_PATH, 'w', encoding='utf-8') as f:
                json.dump(s, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'Error saving settings: {e}')

        if self.thread and self.thread.isRunning():
            self.thread.stop()
            self.thread.wait()
        event.accept()


def setup_application_fonts():
    font_paths = [
        resource_path(os.path.join('assets', 'fonts', 'Monocraft.ttf')),
    ]
    loaded = []
    for p in font_paths:
        if os.path.exists(p):
            fid = QFontDatabase.addApplicationFont(p)
            fams = QFontDatabase.applicationFontFamilies(fid)
            if fams:
                loaded.extend(fams)

    font_family = 'Monocraft' if 'Monocraft' in loaded else 'monospace'
    font = QFont(font_family, 10)
    font.setStyleHint(QFont.Monospace)
    QApplication.setFont(font)


def main():
    app = QApplication(sys.argv)

    lang_pref = 'auto'
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, 'r', encoding='utf-8') as f:
                saved = json.load(f)
                lang_pref = saved.get('language', 'auto')
        except Exception:
            pass
    set_language(lang_pref)

    setup_application_fonts()

    qss = load_stylesheet_with_accent()
    if qss:
        app.setStyleSheet(qss)

    w = Window()
    w.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
