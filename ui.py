import os
import sys
from datetime import datetime

from PyQt5.QtCore import QEvent, QLocale, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit, QPushButton,
    QScrollArea, QSizePolicy, QSlider, QStackedWidget, QVBoxLayout, QWidget,
)

from tts import default_voice


# ===================================================================
# 1. ТЕМАТИЗАЦИЯ И СИСТЕМНЫЙ АКЦЕНТ WINDOWS (DWM)
# ===================================================================
DEFAULT_ACCENT = "#D71920"
_ACTIVE_ACCENT = DEFAULT_ACCENT
_PIXMAP_CACHE = {}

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

#rewardsGlyph, #rewardsStatus {
    color: @ACCENT@;
    font-weight: bold;
}

#soundTestStatus {
    font-size: 10px;
    color: #888888;
}

#soundTestStatus[state="ok"] {
    color: #FFFFFF;
    font-weight: bold;
}

#soundTestStatus[state="error"] {
    color: @ACCENT@;
    font-weight: bold;
}

QFrame[class="PixelDivider"] {
    background-color: #242424;
    border: none;
    max-height: 1px;
    min-height: 1px;
}

QWidget[class="TransparentPage"] {
    background-color: transparent;
}

QLabel[class="MutedHint"] {
    color: #666666;
    font-size: 10px;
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
    padding-left: 2px;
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

#startBtn[collapsed="true"], #stopBtn[collapsed="true"] {
    padding: 8px 0px;
    text-align: center;
}

#testBtn {
    background-color: #161616;
    border: 1px solid #3A3A3A;
    color: #CCCCCC;
    padding: 7px 14px;
}

#testBtn:hover {
    border: 1px solid @ACCENT@;
    color: #FFFFFF;
}

#twitchLoginBtn {
    background-color: #181818;
    border: 1px solid #333333;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 10px;
    padding: 7px 14px;
}

#twitchLoginBtn:hover {
    background-color: #262626;
    border: 1px solid #777777;
    color: #FFFFFF;
}

#twitchLoginBtn:pressed {
    background-color: #FFFFFF;
    border: 1px solid #FFFFFF;
    color: #000000;
}

#twitchLoginBtn:disabled {
    background-color: #101010;
    border: 1px solid #202020;
    color: #444444;
}

#accountBadge {
    background-color: #0A0A0A;
    border: 1px solid #262626;
    color: #FFFFFF;
    padding: 6px 10px;
    font-size: 11px;
    font-weight: bold;
}

#authPendingBox {
    background-color: #0A0A0A;
    border: 1px solid #333333;
}

#authCodeLabel {
    color: #FFFFFF;
    font-size: 10px;
    font-weight: bold;
}

#authStatusLabel {
    color: @ACCENT@;
    font-size: 10px;
}

#navToggleBtn {
    background-color: #141414;
    border: 1px solid #2A2A2A;
    padding: 7px 0px;
    text-align: center;
}

#navToggleBtn:hover {
    background-color: #222222;
    border: 1px solid #666666;
}

/* Segmented & Sidebar Navigation Buttons */
QPushButton.SegmentBtn {
    background-color: #101010;
    border: 1px solid #242424;
    color: #777777;
    padding: 8px 12px;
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

QPushButton.SegmentBtn[nav="true"] {
    text-align: left;
    padding: 8px 12px;
}

QPushButton.SegmentBtn[nav="true"][collapsed="true"] {
    text-align: center;
    padding: 8px 0px;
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
    global _ACTIVE_ACCENT
    if not accent_color:
        accent_color = get_system_accent_color()
    _ACTIVE_ACCENT = accent_color
    hover_color = get_accent_hover(accent_color)

    qss = STYLE_QSS.replace('@ACCENT@', accent_color)
    qss = qss.replace('@ACCENT_HOVER@', hover_color)
    return qss


def _icon_path(name: str) -> str:
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'assets', 'icons', f'{name}.png')


def load_pixel_pixmap(name: str, color: str, size: int = 16) -> QPixmap:
    app = QApplication.instance()
    dpr = max(1, int(round(app.devicePixelRatio()))) if app else 1
    key = (name, color.lower(), size, dpr)
    cached = _PIXMAP_CACHE.get(key)
    if cached is not None:
        return cached

    phys = size * dpr
    path = _icon_path(name)
    if not os.path.exists(path):
        pm = QPixmap(phys, phys)
        pm.fill(Qt.transparent)
        pm.setDevicePixelRatio(dpr)
        _PIXMAP_CACHE[key] = pm
        return pm

    src = QPixmap(path)
    if src.width() != phys or src.height() != phys:
        src = src.scaled(phys, phys, Qt.KeepAspectRatio, Qt.FastTransformation)

    tinted = QPixmap(src.size())
    tinted.fill(Qt.transparent)
    painter = QPainter(tinted)
    painter.drawPixmap(0, 0, src)
    painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
    painter.fillRect(tinted.rect(), QColor(color))
    painter.end()
    tinted.setDevicePixelRatio(dpr)

    _PIXMAP_CACHE[key] = tinted
    return tinted


def load_pixel_icon(name: str, color: str, size: int = 16) -> QIcon:
    return QIcon(load_pixel_pixmap(name, color, size))


class PixelIconButton(QPushButton):
    """Кнопка с пиксельной иконкой, автоматически подстраивающей цвет под состояние и акцент."""

    def __init__(self, icon_name: str, text: str = '', icon_size: int = 16,
                 role: str = 'default', parent=None):
        super().__init__(text, parent)
        self._icon_name = icon_name
        self._icon_size = icon_size
        self._role = role
        self._hovered = False
        self._pressed = False
        self.setIconSize(QSize(icon_size, icon_size))
        self.refresh_icon()

    def set_icon_name(self, icon_name: str):
        if self._icon_name != icon_name:
            self._icon_name = icon_name
            self.refresh_icon()

    def set_role(self, role: str):
        if self._role != role:
            self._role = role
            self.refresh_icon()

    def _resolve_color(self) -> str:
        if not self.isEnabled():
            return '#444444'
        if self._role == 'window':
            return '#FFFFFF' if (self._hovered or self._pressed) else '#AAAAAA'
        if self._pressed:
            return '#000000'
        if self._role == 'segment':
            if self.property('active') == 'true':
                return '#000000'
            return '#FFFFFF' if self._hovered else '#777777'
        if self._role == 'start':
            return '#FFFFFF'
        if self._role == 'stop':
            return '#FFFFFF' if self._hovered else _ACTIVE_ACCENT
        if self._role == 'test':
            return '#FFFFFF' if self._hovered else '#CCCCCC'
        return '#FFFFFF'

    def refresh_icon(self):
        if not self._icon_name:
            self.setIcon(QIcon())
            return
        self.setIcon(load_pixel_icon(self._icon_name, self._resolve_color(), self._icon_size))

    def enterEvent(self, event):
        self._hovered = True
        self.refresh_icon()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.refresh_icon()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._pressed = True
            self.refresh_icon()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._pressed = False
        self.refresh_icon()
        super().mouseReleaseEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.EnabledChange, QEvent.StyleChange):
            self.refresh_icon()


def _make_section_header(icon_name: str, text: str):
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 4)
    row.setSpacing(8)

    icon_lbl = QLabel()
    icon_lbl.setFixedSize(16, 16)
    icon_lbl.setAlignment(Qt.AlignCenter)
    icon_lbl.setPixmap(load_pixel_pixmap(icon_name, '#888888', 16))
    row.addWidget(icon_lbl)

    hdr_lbl = QLabel(text)
    hdr_lbl.setProperty('class', 'CardHeader')
    row.addWidget(hdr_lbl)
    row.addStretch()
    return row, hdr_lbl


# ===================================================================
# 2. МУЛЬТИЯЗЫЧНОСТЬ (SYSTEM / RU / EN)
# ===================================================================
TRANSLATIONS = {
    'ru': {
        'title': 'TWITCH TTS',
        'offline': '( ○ ) ОФФЛАЙН',
        'live': '( ● ) В ЭФИРЕ',
        'tab_log': 'ЛОГ',
        'tab_blacklist': 'ЧЁРНЫЙ СПИСОК',
        'tab_sounds': 'ЗВУКИ',
        'tab_rewards': 'НАГРАДЫ',
        'config_controls': '// НАСТРОЙКИ И УПРАВЛЕНИЕ',
        'language': 'ЯЗЫК ИНТЕРФЕЙСА:',
        'lang_system': 'SYSTEM',
        'lang_ru': 'РУССКИЙ',
        'lang_en': 'ENGLISH',
        'twitch_account': 'АККАУНТ TWITCH:',
        'login_twitch': 'ВОЙТИ ЧЕРЕЗ TWITCH',
        'login_waiting': 'ОЖИДАНИЕ ВХОДА...',
        'logout_twitch': 'ВЫЙТИ',
        'manual_token_tip': 'Ввести OAuth токен вручную',
        'auth_code_hint': 'КОД: {code} — подтвердите вход в браузере',
        'auth_open_browser': 'ОТКРЫТЬ',
        'auth_cancel': 'ОТМЕНА',
        'auth_logged_in_log': 'Выполнен вход в Twitch как {login}',
        'auth_logged_out_log': 'Выход из аккаунта Twitch',
        'auth_refreshed_log': 'Токен Twitch автоматически обновлён',
        'auth_error': 'Ошибка входа Twitch: {error}',
        'auth_expired': 'Сессия Twitch истекла — войдите заново',
        'oauth_token': 'OAUTH ТОКЕН (ВРУЧНУЮ):',
        'token_placeholder': 'oauth:xxxxxxxxxxxx',
        'remember_token': 'ЗАПОМНИТЬ ТОКЕН',
        'twitch_channel': 'КАНАЛ TWITCH:',
        'channel_placeholder': 'имя_канала',
        'tts_prefix': 'СИМВОЛ КОМАНДЫ TTS:',
        'tts_prefix_placeholder': 'например: ! или #',
        'nav_settings': 'НАСТРОЙКИ',
        'nav_toggle': 'Свернуть меню',
        'nav_toggle_expand': 'Развернуть меню',
        'reward_refresh': 'ЗАГРУЗИТЬ НАГРАДЫ КАНАЛА',
        'reward_name': 'НАЗВАНИЕ',
        'reward_id': 'ID НАГРАДЫ',
        'reward_audio': 'АУДИОФАЙЛ',
        'reward_audio_placeholder': 'выберите звуковой файл',
        'reward_audio_browse': 'Выбрать аудиофайл',
        'reward_remove': 'УДАЛИТЬ',
        'reward_connected_hint': 'Список пользовательских наград загружается из Twitch.\nВойдите через Twitch или укажите токен владельца канала с channel:read:redemptions.',
        'reward_list_loading': 'Загружаю награды канала...',
        'reward_list_loaded': 'Загружено наград: {count}',
        'reward_list_empty': 'На канале нет пользовательских наград.',
        'reward_list_error': 'Не удалось загрузить награды: {error}',
        'reward_redeemed_log': 'Выкуп награды «{title}» пользователем {user}',
        'audio_not_found': 'Аудиофайл не найден: {path}',
        'audio_playback_error': 'Ошибка воспроизведения аудио: {error}',
        'voice_engine': 'ГОЛОС ОЗВУЧКИ:',
        'volume': 'ГРОМКОСТЬ:',
        'test_voice': 'ТЕСТ ЗВУКА',
        'start_bot': 'ЗАПУСТИТЬ',
        'stop_bot': 'ОСТАНОВИТЬ',
        'live_chat_log': '// ЖИВОЙ ЧАТ ТРАНСЛЯЦИИ',
        'auto_scroll': 'АВТОПРОКРУТКА',
        'clear_log': 'ОЧИСТИТЬ ЛОГ',
        'blacklist_title': '// ЧЁРНЫЙ СПИСОК',
        'blacklist_tab_users': 'ПОЛЬЗОВАТЕЛИ',
        'blacklist_tab_words': 'СЛОВА',
        'blacklist_users_hint': 'Сообщения этих юзеров полностью игнорируются',
        'blacklist_words_hint': 'Эти слова пропускаются, остальной текст озвучивается',
        'username_placeholder': 'никнейм',
        'word_placeholder': 'слово или фраза',
        'add_user': 'ДОБАВИТЬ',
        'remove_selected': 'УДАЛИТЬ (DEL)',
        'sounds_title': '// ЗВУКИ НА ФРАЗЫ',
        'sounds_hint': 'Когда в чате появляется указанная фраза — проигрывается выбранный звук.',
        'sound_add': 'ДОБАВИТЬ ФРАЗУ',
        'sound_phrase': 'ФРАЗА',
        'sound_phrase_placeholder': 'например: бум или !мем',
        'sound_skip_tts': 'НЕ ОЗВУЧИВАТЬ TTS',
        'sound_test_tip': 'Прослушать звук',
        'sound_volume': 'ГРОМКОСТЬ ЗВУКОВ:',
        'sound_empty_hint': 'Пока нет привязанных звуков — нажмите «ДОБАВИТЬ ФРАЗУ»',
        'sound_triggered_log': 'Звук «{phrase}» вызван пользователем {user}',
        'sound_test_placeholder': 'проверить фразу (например: привет, бум!)',
        'sound_test_btn': 'ПРОВЕРИТЬ',
        'sound_test_empty': 'Введите текст сообщения для проверки',
        'sound_test_no_match': 'Совпадений не найдено',
        'sound_test_matched': 'Сработала фраза «{phrase}» → {file}',
        'sound_test_matched_skip': 'Сработала фраза «{phrase}» → {file} (без TTS)',
        'sound_test_playing': 'Воспроизведение: {file}',
        'sound_test_no_audio': 'Сначала выберите аудиофайл',
        'sound_test_log': 'Проверка звука [{phrase}]: "{text}"',
        'rewards_title': '// БАЛЛЫ КАНАЛА TWITCH',
        'test_speech_log': 'Проверка TTS [{voice}, Громкость {vol}%]: "{text}"',
        'test_phrase': 'Проверка звука. Тестовое сообщение.',
        'connected_as': 'Подключено как {nick}',
        'bot_stopped': 'Бот остановлен',
        'connecting': 'Подключение к Twitch...',
        'error_credentials': 'Ошибка: войдите через Twitch (или введите токен) и укажите канал',
        'added_blacklist': 'Добавлен в чёрный список: {name}',
        'removed_blacklist': 'Удалён из чёрного списка: {name}',
        'added_word_blacklist': 'Слово добавлено в чёрный список: {word}',
        'removed_word_blacklist': 'Слово удалено из чёрного списка: {word}',
        'voice_ru': 'РУССКИЙ ГОЛОС:',
        'voice_en': 'АНГЛИЙСКИЙ ГОЛОС:',
    },
    'en': {
        'title': 'TWITCH TTS',
        'offline': '( ○ ) OFFLINE',
        'live': '( ● ) LIVE',
        'tab_log': 'LOG',
        'tab_blacklist': 'BLACKLIST',
        'tab_sounds': 'SOUNDS',
        'tab_rewards': 'REWARDS',
        'config_controls': '// CONFIG & CONTROLS',
        'language': 'INTERFACE LANGUAGE:',
        'lang_system': 'SYSTEM',
        'lang_ru': 'РУССКИЙ',
        'lang_en': 'ENGLISH',
        'twitch_account': 'TWITCH ACCOUNT:',
        'login_twitch': 'LOGIN WITH TWITCH',
        'login_waiting': 'WAITING FOR LOGIN...',
        'logout_twitch': 'LOGOUT',
        'manual_token_tip': 'Enter OAuth token manually',
        'auth_code_hint': 'CODE: {code} — confirm login in your browser',
        'auth_open_browser': 'OPEN',
        'auth_cancel': 'CANCEL',
        'auth_logged_in_log': 'Signed in to Twitch as {login}',
        'auth_logged_out_log': 'Signed out of Twitch',
        'auth_refreshed_log': 'Twitch token refreshed automatically',
        'auth_error': 'Twitch login error: {error}',
        'auth_expired': 'Twitch session expired — please sign in again',
        'oauth_token': 'OAUTH TOKEN (MANUAL):',
        'token_placeholder': 'oauth:xxxxxxxxxxxx',
        'remember_token': 'REMEMBER TOKEN',
        'twitch_channel': 'TWITCH CHANNEL:',
        'channel_placeholder': 'channel_name',
        'tts_prefix': 'TTS COMMAND PREFIX:',
        'tts_prefix_placeholder': 'for example: ! or #',
        'nav_settings': 'SETTINGS',
        'nav_toggle': 'Collapse menu',
        'nav_toggle_expand': 'Expand menu',
        'reward_refresh': 'LOAD CHANNEL REWARDS',
        'reward_name': 'REWARD NAME',
        'reward_id': 'REWARD ID',
        'reward_audio': 'AUDIO FILE',
        'reward_audio_placeholder': 'choose an audio file',
        'reward_audio_browse': 'Choose audio file',
        'reward_remove': 'REMOVE',
        'reward_connected_hint': 'Custom rewards are loaded from Twitch.\nSign in with Twitch or use a broadcaster token with channel:read:redemptions.',
        'reward_list_loading': 'Loading channel rewards...',
        'reward_list_loaded': 'Rewards loaded: {count}',
        'reward_list_empty': 'This channel has no custom rewards.',
        'reward_list_error': 'Could not load rewards: {error}',
        'reward_redeemed_log': 'Reward "{title}" redeemed by {user}',
        'audio_not_found': 'Audio file not found: {path}',
        'audio_playback_error': 'Audio playback error: {error}',
        'voice_engine': 'VOICE ENGINE:',
        'volume': 'VOLUME:',
        'test_voice': 'TEST VOICE',
        'start_bot': 'START BOT',
        'stop_bot': 'STOP BOT',
        'live_chat_log': '// LIVE CHAT LOG',
        'auto_scroll': 'AUTO-SCROLL',
        'clear_log': 'CLEAR LOG',
        'blacklist_title': '// BLACKLIST',
        'blacklist_tab_users': 'USERS',
        'blacklist_tab_words': 'WORDS',
        'blacklist_users_hint': 'Messages from these users are completely ignored',
        'blacklist_words_hint': 'Listed words are skipped; the rest of the message is read',
        'username_placeholder': 'username',
        'word_placeholder': 'word or phrase',
        'add_user': 'ADD',
        'remove_selected': 'REMOVE SELECTED (DEL)',
        'sounds_title': '// PHRASE SOUNDS',
        'sounds_hint': 'Plays the bound audio file whenever the specified phrase appears in chat.',
        'sound_add': 'ADD PHRASE',
        'sound_phrase': 'PHRASE',
        'sound_phrase_placeholder': 'e.g. boom or !meme',
        'sound_skip_tts': 'SKIP TTS',
        'sound_test_tip': 'Preview sound',
        'sound_volume': 'SOUND VOLUME:',
        'sound_empty_hint': 'No phrase sounds yet — click "ADD PHRASE" to add one',
        'sound_triggered_log': 'Sound "{phrase}" triggered by {user}',
        'sound_test_placeholder': 'test a chat message (e.g. hey boom!)',
        'sound_test_btn': 'TEST',
        'sound_test_empty': 'Enter a sample message to test',
        'sound_test_no_match': 'No matching phrase found',
        'sound_test_matched': 'Matched "{phrase}" → {file}',
        'sound_test_matched_skip': 'Matched "{phrase}" → {file} (skip TTS)',
        'sound_test_playing': 'Playing: {file}',
        'sound_test_no_audio': 'Choose an audio file first',
        'sound_test_log': 'Sound test [{phrase}]: "{text}"',
        'rewards_title': '// TWITCH CHANNEL POINTS',
        'test_speech_log': 'Testing TTS [{voice}, Vol {vol}%]: "{text}"',
        'test_phrase': 'Audio check. Speech synthesis system active.',
        'connected_as': 'Connected as {nick}',
        'bot_stopped': 'Bot stopped',
        'connecting': 'Connecting to Twitch...',
        'error_credentials': 'Error: Sign in with Twitch (or enter token) and channel name',
        'added_blacklist': 'Added to blacklist: {name}',
        'removed_blacklist': 'Removed from blacklist: {name}',
        'added_word_blacklist': 'Added blocked word: {word}',
        'removed_word_blacklist': 'Removed blocked word: {word}',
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
        layout.setSpacing(8)

        self.logo_icon = QLabel()
        self.logo_icon.setFixedSize(16, 16)
        self.logo_icon.setAlignment(Qt.AlignCenter)
        self.logo_icon.setPixmap(load_pixel_pixmap('wave', _ACTIVE_ACCENT, 16))
        layout.addWidget(self.logo_icon)

        self.title_label = QLabel(t('title'))
        self.title_label.setObjectName('titleLabel')
        layout.addWidget(self.title_label)

        layout.addStretch()

        self.status_badge = QLabel(t('offline'))
        self.status_badge.setObjectName('statusBadgeIdle')
        layout.addWidget(self.status_badge)

        self.min_btn = PixelIconButton('win_min', '', icon_size=16, role='window')
        self.min_btn.setObjectName('winBtnMin')
        self.min_btn.setCursor(Qt.PointingHandCursor)
        self.min_btn.clicked.connect(self._minimize_window)
        layout.addWidget(self.min_btn)

        self.max_btn = PixelIconButton('win_max', '', icon_size=16, role='window')
        self.max_btn.setObjectName('winBtnMax')
        self.max_btn.setCursor(Qt.PointingHandCursor)
        self.max_btn.clicked.connect(self._toggle_maximize)
        layout.addWidget(self.max_btn)

        self.close_btn = PixelIconButton('win_close', '', icon_size=16, role='window')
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
                self.max_btn.set_icon_name('win_max')
            else:
                w.showMaximized()
                self.max_btn.set_icon_name('win_restore')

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

        self.toggle_btn = PixelIconButton('sidebar_collapse', '', icon_size=16, role='default')
        self.toggle_btn.setObjectName('navToggleBtn')
        self.toggle_btn.setToolTip(t('nav_toggle'))
        self.toggle_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_btn.clicked.connect(self.toggle)
        self.layout.addWidget(self.toggle_btn)

        self.items = [
            ('settings', 'nav_settings'),
            ('log', 'tab_log'),
            ('blacklist', 'tab_blacklist'),
            ('sounds', 'tab_sounds'),
            ('rewards', 'tab_rewards'),
        ]
        for i, (icon_name, label_key) in enumerate(self.items):
            btn = PixelIconButton(icon_name, f'  {t(label_key)}', icon_size=16, role='segment')
            btn.setProperty('class', 'SegmentBtn')
            btn.setProperty('nav', 'true')
            btn.setProperty('collapsed', 'false')
            btn.setProperty('active', 'true' if i == 0 else 'false')
            btn.setToolTip(t(label_key))
            btn.setCursor(Qt.PointingHandCursor)
            btn.refresh_icon()
            btn.clicked.connect(lambda _, idx=i: self.set_index(idx))
            self.layout.addWidget(btn)
            self.buttons.append((btn, icon_name, label_key))

        self.layout.addStretch()
        self.start_btn = PixelIconButton('play', f" {t('start_bot')}", icon_size=16, role='start')
        self.start_btn.setObjectName('startBtn')
        self.start_btn.setProperty('collapsed', 'false')
        self.start_btn.setToolTip(t('start_bot'))
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.layout.addWidget(self.start_btn)
        self.setFixedWidth(196)

    def _refresh_button_layout(self):
        collapsed_val = 'false' if self.expanded else 'true'
        self.setFixedWidth(196 if self.expanded else 60)
        self.toggle_btn.set_icon_name('sidebar_collapse' if self.expanded else 'sidebar_expand')
        self.toggle_btn.setToolTip(t('nav_toggle') if self.expanded else t('nav_toggle_expand'))

        for btn, _, label_key in self.buttons:
            label = t(label_key)
            btn.setText(f'  {label}' if self.expanded else '')
            btn.setToolTip(label)
            btn.setProperty('collapsed', collapsed_val)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.refresh_icon()

    def toggle(self):
        self.expanded = not self.expanded
        self._refresh_button_layout()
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
            btn.refresh_icon()
        self.tab_changed.emit(index)

    def update_texts(self, is_running=False):
        self._refresh_button_layout()
        self.update_running_state(is_running)

    def update_running_state(self, is_running):
        label = t('stop_bot') if is_running else t('start_bot')
        self.start_btn.setText(f' {label}' if self.expanded else '')
        self.start_btn.setToolTip(label)
        self.start_btn.setProperty('collapsed', 'false' if self.expanded else 'true')
        self.start_btn.setObjectName('stopBtn' if is_running else 'startBtn')
        self.start_btn.set_icon_name('stop' if is_running else 'play')
        self.start_btn.set_role('stop' if is_running else 'start')
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)
        self.start_btn.refresh_icon()


class SegmentedSwitch(QWidget):
    tab_changed = pyqtSignal(int)

    def __init__(self, tabs, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'TransparentPage')
        self.buttons = []
        self.current_index = 0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        for i, item in enumerate(tabs):
            if isinstance(item, tuple):
                icon_name, text = item
                btn = PixelIconButton(icon_name, f' {text}', icon_size=16, role='segment')
            else:
                btn = QPushButton(item)
            btn.setProperty('class', 'SegmentBtn')
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setProperty('active', 'true' if i == 0 else 'false')
            if isinstance(btn, PixelIconButton):
                btn.refresh_icon()
            btn.clicked.connect(lambda _, idx=i: self.set_index(idx))
            layout.addWidget(btn, 1)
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
            if isinstance(btn, PixelIconButton):
                btn.refresh_icon()
        self.tab_changed.emit(index)

    def update_texts(self, tabs):
        for i, item in enumerate(tabs):
            if i < len(self.buttons):
                btn = self.buttons[i]
                if isinstance(item, tuple):
                    _, text = item
                    btn.setText(f' {text}')
                else:
                    btn.setText(item)
                btn.style().unpolish(btn)
                btn.style().polish(btn)
                if isinstance(btn, PixelIconButton):
                    btn.refresh_icon()
                btn.updateGeometry()
        if self.layout():
            self.layout().activate()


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
        layout.setSpacing(6)

        hdr_row, self.hdr = _make_section_header('settings', t('config_controls'))
        layout.addLayout(hdr_row)

        self.lang_lbl = QLabel(t('language'))
        layout.addWidget(self.lang_lbl)

        self.lang_box = QComboBox()
        self.lang_box.addItem(f"[ · ] {t('lang_system')}", 'auto')
        self.lang_box.addItem(f"[ RU ] {t('lang_ru')}", 'ru')
        self.lang_box.addItem(f"[ EN ] {t('lang_en')}", 'en')
        layout.addWidget(self.lang_box)

        layout.addSpacing(4)

        self._auth_logged_in = False
        self._auth_login = ''
        self._auth_pending_code = ''

        self.account_lbl = QLabel(t('twitch_account'))
        layout.addWidget(self.account_lbl)

        auth_row = QHBoxLayout()
        auth_row.setSpacing(6)

        self.twitch_login_btn = PixelIconButton(
            'twitch', f" {t('login_twitch')}", icon_size=16, role='default'
        )
        self.twitch_login_btn.setObjectName('twitchLoginBtn')
        self.twitch_login_btn.setCursor(Qt.PointingHandCursor)
        auth_row.addWidget(self.twitch_login_btn, 1)

        self.account_badge = QLabel('')
        self.account_badge.setObjectName('accountBadge')
        self.account_badge.setVisible(False)
        auth_row.addWidget(self.account_badge, 1)

        self.twitch_logout_btn = PixelIconButton(
            'logout', f" {t('logout_twitch')}", icon_size=16, role='default'
        )
        self.twitch_logout_btn.setCursor(Qt.PointingHandCursor)
        self.twitch_logout_btn.setVisible(False)
        auth_row.addWidget(self.twitch_logout_btn)

        self.manual_token_btn = PixelIconButton('key', '', icon_size=16, role='default')
        self.manual_token_btn.setFixedWidth(36)
        self.manual_token_btn.setToolTip(t('manual_token_tip'))
        self.manual_token_btn.setCursor(Qt.PointingHandCursor)
        self.manual_token_btn.clicked.connect(self.toggle_manual_token)
        auth_row.addWidget(self.manual_token_btn)

        layout.addLayout(auth_row)

        # Баннер ожидания подтверждения кода в браузере (Device Code Flow)
        self.auth_pending_box = QFrame()
        self.auth_pending_box.setObjectName('authPendingBox')
        self.auth_pending_box.setVisible(False)
        pending_layout = QHBoxLayout(self.auth_pending_box)
        pending_layout.setContentsMargins(10, 8, 8, 8)
        pending_layout.setSpacing(6)

        self.auth_code_lbl = QLabel('')
        self.auth_code_lbl.setObjectName('authCodeLabel')
        self.auth_code_lbl.setWordWrap(True)
        self.auth_code_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        pending_layout.addWidget(self.auth_code_lbl, 1)

        self.open_browser_btn = QPushButton(t('auth_open_browser'))
        self.open_browser_btn.setCursor(Qt.PointingHandCursor)
        pending_layout.addWidget(self.open_browser_btn)

        self.cancel_login_btn = QPushButton(t('auth_cancel'))
        self.cancel_login_btn.setCursor(Qt.PointingHandCursor)
        pending_layout.addWidget(self.cancel_login_btn)
        layout.addWidget(self.auth_pending_box)

        self.auth_status_lbl = QLabel('')
        self.auth_status_lbl.setObjectName('authStatusLabel')
        self.auth_status_lbl.setWordWrap(True)
        self.auth_status_lbl.setVisible(False)
        layout.addWidget(self.auth_status_lbl)

        # Сворачиваемый блок ручного ввода токена (резервный / для обратной совместимости)
        self.manual_token_box = QWidget()
        self.manual_token_box.setProperty('class', 'TransparentPage')
        self.manual_token_box.setVisible(False)
        manual_layout = QVBoxLayout(self.manual_token_box)
        manual_layout.setContentsMargins(0, 4, 0, 0)
        manual_layout.setSpacing(6)

        self.token_lbl = QLabel(t('oauth_token'))
        manual_layout.addWidget(self.token_lbl)

        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.Password)
        self.token_edit.setPlaceholderText(t('token_placeholder'))
        manual_layout.addWidget(self.token_edit)

        self.remember_check = QCheckBox(t('remember_token'))
        manual_layout.addWidget(self.remember_check)
        layout.addWidget(self.manual_token_box)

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

        self.test_btn = PixelIconButton('speaker', f" {t('test_voice')}", icon_size=16, role='test')
        self.test_btn.setObjectName('testBtn')
        self.test_btn.setCursor(Qt.PointingHandCursor)
        test_footer = QWidget()
        footer_layout = QVBoxLayout(test_footer)
        footer_layout.setContentsMargins(14, 8, 14, 14)
        footer_layout.addWidget(self.test_btn)
        root_layout.addWidget(test_footer)

    def toggle_manual_token(self):
        self.manual_token_box.setVisible(not self.manual_token_box.isVisible())

    def set_auth_state(self, logged_in: bool, login: str = '',
                       pending_code: str = '', status_text: str = ''):
        self._auth_logged_in = bool(logged_in)
        self._auth_login = login or ''
        self._auth_pending_code = pending_code or ''

        is_pending = bool(self._auth_pending_code) and not self._auth_logged_in

        self.twitch_login_btn.setVisible(not self._auth_logged_in)
        self.twitch_login_btn.setEnabled(not is_pending)
        self.twitch_login_btn.setText(
            f" {t('login_waiting')}" if is_pending else f" {t('login_twitch')}"
        )

        self.account_badge.setVisible(self._auth_logged_in)
        self.twitch_logout_btn.setVisible(self._auth_logged_in)
        if self._auth_logged_in:
            self.account_badge.setText(f'( ● ) {self._auth_login}')

        self.auth_pending_box.setVisible(is_pending)
        if is_pending:
            self.auth_code_lbl.setText(t('auth_code_hint', code=self._auth_pending_code))

        if status_text:
            self.auth_status_lbl.setText(status_text)
            self.auth_status_lbl.setVisible(True)
        else:
            self.auth_status_lbl.clear()
            self.auth_status_lbl.setVisible(False)

    def set_auth_controls_enabled(self, enabled: bool):
        is_pending = bool(self._auth_pending_code) and not self._auth_logged_in
        self.twitch_login_btn.setEnabled(enabled and not is_pending)
        self.twitch_logout_btn.setEnabled(enabled)
        self.manual_token_btn.setEnabled(enabled)
        self.token_edit.setEnabled(enabled)
        self.remember_check.setEnabled(enabled)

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

        self.account_lbl.setText(t('twitch_account'))
        self.twitch_logout_btn.setText(f" {t('logout_twitch')}")
        self.manual_token_btn.setToolTip(t('manual_token_tip'))
        self.open_browser_btn.setText(t('auth_open_browser'))
        self.cancel_login_btn.setText(t('auth_cancel'))
        is_pending = bool(self._auth_pending_code) and not self._auth_logged_in
        self.twitch_login_btn.setText(
            f" {t('login_waiting')}" if is_pending else f" {t('login_twitch')}"
        )
        if is_pending:
            self.auth_code_lbl.setText(t('auth_code_hint', code=self._auth_pending_code))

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
        self.test_btn.setText(f" {t('test_voice')}")


class LogPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(8)
        hdr_icon = QLabel()
        hdr_icon.setFixedSize(16, 16)
        hdr_icon.setAlignment(Qt.AlignCenter)
        hdr_icon.setPixmap(load_pixel_pixmap('log', '#888888', 16))
        top_layout.addWidget(hdr_icon)

        self.hdr = QLabel(t('live_chat_log'))
        self.hdr.setProperty('class', 'CardHeader')
        top_layout.addWidget(self.hdr)
        top_layout.addStretch()

        self.auto_scroll_check = QCheckBox(t('auto_scroll'))
        self.auto_scroll_check.setChecked(True)
        top_layout.addWidget(self.auto_scroll_check)

        self.clear_btn = PixelIconButton('trash', f" {t('clear_log')}", icon_size=16, role='default')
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
        self.clear_btn.setText(f" {t('clear_log')}")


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

        hdr_row, self.hdr = _make_section_header('blacklist', t('blacklist_title'))
        layout.addLayout(hdr_row)

        self.mode_switch = SegmentedSwitch([
            ('blacklist', t('blacklist_tab_users')),
            ('word_filter', t('blacklist_tab_words')),
        ], self)
        layout.addWidget(self.mode_switch)

        self.pages = QStackedWidget(self)
        self.pages.setAttribute(Qt.WA_StyledBackground, True)
        self.pages.setProperty('class', 'TransparentPage')

        # --- Вкладка 0: Пользователи ---
        users_page = QWidget()
        users_page.setAttribute(Qt.WA_StyledBackground, True)
        users_page.setProperty('class', 'TransparentPage')
        users_layout = QVBoxLayout(users_page)
        users_layout.setContentsMargins(0, 2, 0, 0)
        users_layout.setSpacing(8)

        self.users_hint = QLabel(t('blacklist_users_hint'))
        self.users_hint.setProperty('class', 'MutedHint')
        self.users_hint.setWordWrap(True)
        users_layout.addWidget(self.users_hint)

        add_layout = QHBoxLayout()
        add_layout.setSpacing(6)

        self.user_edit = QLineEdit()
        self.user_edit.setPlaceholderText(t('username_placeholder'))
        add_layout.addWidget(self.user_edit, 1)

        self.add_btn = PixelIconButton('plus', f" {t('add_user')}", icon_size=16, role='default')
        self.add_btn.setCursor(Qt.PointingHandCursor)
        add_layout.addWidget(self.add_btn)

        users_layout.addLayout(add_layout)

        self.users_list = BlacklistListWidget()
        users_layout.addWidget(self.users_list, 1)

        self.remove_btn = PixelIconButton('trash', f" {t('remove_selected')}", icon_size=16, role='default')
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        users_layout.addWidget(self.remove_btn)

        self.pages.addWidget(users_page)

        # --- Вкладка 1: Слова ---
        words_page = QWidget()
        words_page.setAttribute(Qt.WA_StyledBackground, True)
        words_page.setProperty('class', 'TransparentPage')
        words_layout = QVBoxLayout(words_page)
        words_layout.setContentsMargins(0, 2, 0, 0)
        words_layout.setSpacing(8)

        self.words_hint = QLabel(t('blacklist_words_hint'))
        self.words_hint.setProperty('class', 'MutedHint')
        self.words_hint.setWordWrap(True)
        words_layout.addWidget(self.words_hint)

        add_word_layout = QHBoxLayout()
        add_word_layout.setSpacing(6)

        self.word_edit = QLineEdit()
        self.word_edit.setPlaceholderText(t('word_placeholder'))
        add_word_layout.addWidget(self.word_edit, 1)

        self.add_word_btn = PixelIconButton('plus', f" {t('add_user')}", icon_size=16, role='default')
        self.add_word_btn.setCursor(Qt.PointingHandCursor)
        add_word_layout.addWidget(self.add_word_btn)

        words_layout.addLayout(add_word_layout)

        self.words_list = BlacklistListWidget()
        words_layout.addWidget(self.words_list, 1)

        self.remove_word_btn = PixelIconButton('trash', f" {t('remove_selected')}", icon_size=16, role='default')
        self.remove_word_btn.setCursor(Qt.PointingHandCursor)
        words_layout.addWidget(self.remove_word_btn)

        self.pages.addWidget(words_page)
        layout.addWidget(self.pages, 1)

        self.mode_switch.tab_changed.connect(self.pages.setCurrentIndex)

    def update_texts(self):
        self.hdr.setText(t('blacklist_title'))
        self.mode_switch.update_texts([
            ('blacklist', t('blacklist_tab_users')),
            ('word_filter', t('blacklist_tab_words')),
        ])
        self.users_hint.setText(t('blacklist_users_hint'))
        self.user_edit.setPlaceholderText(t('username_placeholder'))
        self.add_btn.setText(f" {t('add_user')}")
        self.remove_btn.setText(f" {t('remove_selected')}")

        self.words_hint.setText(t('blacklist_words_hint'))
        self.word_edit.setPlaceholderText(t('word_placeholder'))
        self.add_word_btn.setText(f" {t('add_user')}")
        self.remove_word_btn.setText(f" {t('remove_selected')}")
        self.pages.updateGeometry()
        self.updateGeometry()


class SoundTriggerRow(QFrame):
    changed = pyqtSignal()
    preview_requested = pyqtSignal(str)

    def __init__(self, data=None, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')
        data = data or {}

        layout = QGridLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)
        layout.setColumnStretch(1, 1)

        self.phrase_lbl = QLabel(t('sound_phrase'))
        layout.addWidget(self.phrase_lbl, 0, 0)
        self.phrase_edit = QLineEdit(str(data.get('phrase', '')))
        self.phrase_edit.setPlaceholderText(t('sound_phrase_placeholder'))
        self.phrase_edit.textChanged.connect(lambda _: self.changed.emit())
        layout.addWidget(self.phrase_edit, 0, 1)

        self.audio_lbl = QLabel(t('reward_audio'))
        layout.addWidget(self.audio_lbl, 1, 0)
        audio_layout = QHBoxLayout()
        audio_layout.setSpacing(6)
        self.audio_edit = QLineEdit(str(data.get('audio', '')))
        self.audio_edit.setPlaceholderText(t('reward_audio_placeholder'))
        self.audio_edit.textChanged.connect(lambda _: self.changed.emit())
        audio_layout.addWidget(self.audio_edit, 1)

        self.browse_btn = PixelIconButton('folder', '', icon_size=16, role='default')
        self.browse_btn.setFixedWidth(36)
        self.browse_btn.setToolTip(t('reward_audio_browse'))
        self.browse_btn.setCursor(Qt.PointingHandCursor)
        self.browse_btn.clicked.connect(self.browse_audio)
        audio_layout.addWidget(self.browse_btn)

        self.preview_btn = PixelIconButton('play', '', icon_size=16, role='default')
        self.preview_btn.setFixedWidth(36)
        self.preview_btn.setToolTip(t('sound_test_tip'))
        self.preview_btn.setCursor(Qt.PointingHandCursor)
        self.preview_btn.clicked.connect(
            lambda: self.preview_requested.emit(self.audio_edit.text().strip())
        )
        audio_layout.addWidget(self.preview_btn)
        layout.addLayout(audio_layout, 1, 1)

        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)
        self.skip_tts_check = QCheckBox(t('sound_skip_tts'))
        self.skip_tts_check.setChecked(bool(data.get('skip_tts', False)))
        self.skip_tts_check.setCursor(Qt.PointingHandCursor)
        self.skip_tts_check.toggled.connect(lambda _: self.changed.emit())
        bottom_layout.addWidget(self.skip_tts_check)
        bottom_layout.addStretch()

        self.remove_btn = PixelIconButton('trash', f" {t('reward_remove')}", icon_size=16, role='default')
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        bottom_layout.addWidget(self.remove_btn)
        layout.addLayout(bottom_layout, 2, 0, 1, 2)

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
            'phrase': self.phrase_edit.text().strip(),
            'audio': self.audio_edit.text().strip(),
            'skip_tts': self.skip_tts_check.isChecked(),
        }

    def update_texts(self):
        self.phrase_lbl.setText(t('sound_phrase'))
        self.phrase_edit.setPlaceholderText(t('sound_phrase_placeholder'))
        self.audio_lbl.setText(t('reward_audio'))
        self.audio_edit.setPlaceholderText(t('reward_audio_placeholder'))
        self.browse_btn.setToolTip(t('reward_audio_browse'))
        self.preview_btn.setToolTip(t('sound_test_tip'))
        self.skip_tts_check.setText(t('sound_skip_tts'))
        self.remove_btn.setText(f" {t('reward_remove')}")


class SoundsPanel(QWidget):
    changed = pyqtSignal()
    preview_requested = pyqtSignal(str)
    test_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setProperty('class', 'PixelCard')
        self.rows = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        hdr_row, self.title = _make_section_header('sounds', t('sounds_title'))
        layout.addLayout(hdr_row)

        self.desc = QLabel(t('sounds_hint'))
        self.desc.setWordWrap(True)
        self.desc.setProperty('class', 'MutedHint')
        layout.addWidget(self.desc)

        vol_row = QHBoxLayout()
        vol_row.setSpacing(8)
        self.vol_lbl = QLabel(t('sound_volume'))
        vol_row.addWidget(self.vol_lbl)

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        vol_row.addWidget(self.volume_slider, 1)

        self.vol_val_lbl = QLabel('80%')
        self.vol_val_lbl.setObjectName('volValLabel')
        self.vol_val_lbl.setMinimumWidth(36)
        self.vol_val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.volume_slider.valueChanged.connect(lambda v: self.vol_val_lbl.setText(f'{v}%'))
        vol_row.addWidget(self.vol_val_lbl)
        layout.addLayout(vol_row)

        self.add_btn = PixelIconButton('plus', f" {t('sound_add')}", icon_size=16, role='default')
        self.add_btn.setCursor(Qt.PointingHandCursor)
        self.add_btn.clicked.connect(lambda: self.add_sound(focus=True))
        layout.addWidget(self.add_btn)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setAttribute(Qt.WA_StyledBackground, True)
        self.scroll.setProperty('class', 'TransparentPage')
        self.scroll.viewport().setAttribute(Qt.WA_StyledBackground, True)
        self.scroll.viewport().setProperty('class', 'TransparentPage')

        self.list_content = QWidget()
        self.list_content.setAttribute(Qt.WA_StyledBackground, True)
        self.list_content.setProperty('class', 'TransparentPage')
        self.list_layout = QVBoxLayout(self.list_content)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(8)

        self.empty_lbl = QLabel(t('sound_empty_hint'))
        self.empty_lbl.setWordWrap(True)
        self.empty_lbl.setAlignment(Qt.AlignCenter)
        self.empty_lbl.setProperty('class', 'MutedHint')
        self.empty_lbl.setContentsMargins(12, 24, 12, 24)
        self.list_layout.addWidget(self.empty_lbl)
        self.list_layout.addStretch()

        self.scroll.setWidget(self.list_content)
        layout.addWidget(self.scroll, 1)

        divider = QFrame()
        divider.setProperty('class', 'PixelDivider')
        layout.addWidget(divider)

        test_row = QHBoxLayout()
        test_row.setSpacing(6)
        self.test_edit = QLineEdit()
        self.test_edit.setPlaceholderText(t('sound_test_placeholder'))
        self.test_edit.returnPressed.connect(self._emit_test)
        test_row.addWidget(self.test_edit, 1)

        self.test_btn = PixelIconButton('speaker', f" {t('sound_test_btn')}", icon_size=16, role='test')
        self.test_btn.setObjectName('testBtn')
        self.test_btn.setCursor(Qt.PointingHandCursor)
        self.test_btn.clicked.connect(self._emit_test)
        test_row.addWidget(self.test_btn)
        layout.addLayout(test_row)

        self.test_status = QLabel('')
        self.test_status.setObjectName('soundTestStatus')
        self.test_status.setProperty('state', 'muted')
        self.test_status.setWordWrap(True)
        self.test_status.setVisible(False)
        layout.addWidget(self.test_status)

    def _emit_test(self):
        self.test_requested.emit(self.test_edit.text().strip())

    def set_test_status(self, text: str, state: str = 'muted'):
        self.test_status.setText(text)
        self.test_status.setProperty('state', state)
        self.test_status.setVisible(bool(text))
        self.test_status.style().unpolish(self.test_status)
        self.test_status.style().polish(self.test_status)

    def _update_empty_state(self):
        self.empty_lbl.setVisible(not self.rows)

    def add_sound(self, data=None, focus=False, emit_change=True):
        row = SoundTriggerRow(data, self.list_content)
        row.changed.connect(self.changed.emit)
        row.preview_requested.connect(self.preview_requested.emit)
        row.remove_btn.clicked.connect(lambda: self.remove_sound(row))
        self.rows.append(row)
        self.list_layout.insertWidget(self.list_layout.count() - 1, row)
        self._update_empty_state()
        if focus:
            row.phrase_edit.setFocus()
            self.scroll.ensureWidgetVisible(row)
        if emit_change:
            self.changed.emit()
        return row

    def remove_sound(self, row):
        if row in self.rows:
            self.rows.remove(row)
            self.list_layout.removeWidget(row)
            row.deleteLater()
            self._update_empty_state()
            self.changed.emit()

    def load_sounds(self, items):
        for row in self.rows:
            self.list_layout.removeWidget(row)
            row.deleteLater()
        self.rows = []
        for data in items:
            self.add_sound(data, focus=False, emit_change=False)
        self._update_empty_state()
        self.changed.emit()

    def sound_configs(self):
        return [row.to_dict() for row in self.rows]

    def update_texts(self):
        self.title.setText(t('sounds_title'))
        self.desc.setText(t('sounds_hint'))
        self.vol_lbl.setText(t('sound_volume'))
        self.add_btn.setText(f" {t('sound_add')}")
        self.empty_lbl.setText(t('sound_empty_hint'))
        self.test_edit.setPlaceholderText(t('sound_test_placeholder'))
        self.test_btn.setText(f" {t('sound_test_btn')}")
        for row in self.rows:
            row.update_texts()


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
        self.browse_btn = PixelIconButton('folder', '', icon_size=16, role='default')
        self.browse_btn.setFixedWidth(36)
        self.browse_btn.setToolTip(t('reward_audio_browse'))
        self.browse_btn.setCursor(Qt.PointingHandCursor)
        self.browse_btn.clicked.connect(self.browse_audio)
        audio_layout.addWidget(self.browse_btn)
        layout.addLayout(audio_layout, 2, 1)
        self.remove_btn = PixelIconButton('trash', f" {t('reward_remove')}", icon_size=16, role='default')
        self.remove_btn.setCursor(Qt.PointingHandCursor)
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
        self.browse_btn.setToolTip(t('reward_audio_browse'))
        self.remove_btn.setText(f" {t('reward_remove')}")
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

        hdr_row, self.title = _make_section_header('rewards', t('rewards_title'))
        layout.addLayout(hdr_row)

        self.desc = QLabel(t('reward_connected_hint'))
        self.desc.setWordWrap(True)
        self.desc.setStyleSheet('color: #666666; font-size: 10px; line-height: 1.6;')
        layout.addWidget(self.desc)

        self.refresh_btn = PixelIconButton('refresh', f" {t('reward_refresh')}", icon_size=16, role='default')
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.clicked.connect(lambda: self.refresh_requested.emit())
        layout.addWidget(self.refresh_btn)

        self.status = QLabel('')
        self.status.setObjectName('rewardsStatus')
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
        self.refresh_btn.setText(f" {t('reward_refresh')}")
        for row in self.rows:
            row.update_texts()
