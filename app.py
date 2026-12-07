import asyncio
import json
import os
import sys
import threading
import time
import webbrowser
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PyQt5.QtCore import QEvent, QObject, QRect, QThread, QTimer, Qt, QUrl, pyqtSignal
from PyQt5.QtGui import QFont, QFontDatabase, QIcon, QKeySequence
from PyQt5.QtMultimedia import QMediaContent, QMediaPlayer
try:
    from PyQt5.QtWebSockets import QWebSocket
except ImportError:
    QWebSocket = None
from PyQt5.QtWidgets import (
    QApplication, QHBoxLayout, QMainWindow, QShortcut, QSizeGrip, QStackedWidget,
    QVBoxLayout, QWidget,
)
from twitchio.ext import commands

from tts import (
    filter_blocked_words, get_tts_engine, list_voices, list_voices_by_lang,
    match_phrase_sound,
)
from ui import (
    AppTitleBar, BlacklistPanel, ControlsPanel, LogPanel, RewardsPanel,
    SidebarNavigation, SoundsPanel, TRANSLATIONS, load_stylesheet_with_accent,
    set_language, t,
)


def resource_path(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

SETTINGS_PATH = os.path.join(APP_DIR, 'settings.json')
TWITCH_CLIENT_ID = 'xeo0fzl6x9zahy0cvbkeemqlrlw1yj'
TWITCH_OAUTH_SCOPES = 'chat:read channel:read:redemptions'


def normalize_prefix(prefix):
    prefix = (prefix or '!').strip()
    return prefix if prefix else '!'


class TwitchAuthManager(QObject):
    """Авторизация Twitch через OAuth 2.0 Device Code Flow с автообновлением токена."""
    device_code_ready = pyqtSignal(str, str)
    auth_succeeded = pyqtSignal(str, str, str, int)
    token_ready = pyqtSignal(str, str, str, int, bool)
    auth_failed = pyqtSignal(str)
    session_expired = pyqtSignal()

    def __init__(self, client_id=TWITCH_CLIENT_ID, parent=None):
        super().__init__(parent)
        self.client_id = client_id
        self._flow_id = 0
        self._refresh_token = ''
        self.verification_uri = ''
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.timeout.connect(self._on_refresh_timer)

    def _form_post(self, url, params):
        data = urlencode(params).encode('utf-8')
        req = Request(
            url,
            data=data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            method='POST',
        )
        try:
            with urlopen(req, timeout=15) as resp:
                raw = resp.read().decode('utf-8')
                return resp.status, (json.loads(raw) if raw else {})
        except HTTPError as e:
            raw = e.read().decode('utf-8', errors='replace')
            try:
                body = json.loads(raw) if raw else {}
            except Exception:
                body = {'message': raw}
            return e.code, body
        except URLError as e:
            raise RuntimeError(f'Twitch OAuth connection failed: {e.reason}') from e

    def _validate_token(self, access_token):
        token = (access_token or '').replace('oauth:', '').strip()
        req = Request(
            'https://id.twitch.tv/oauth2/validate',
            headers={'Authorization': f'OAuth {token}'},
            method='GET',
        )
        try:
            with urlopen(req, timeout=15) as resp:
                raw = resp.read().decode('utf-8')
                return resp.status, (json.loads(raw) if raw else {})
        except HTTPError as e:
            raw = e.read().decode('utf-8', errors='replace')
            try:
                body = json.loads(raw) if raw else {}
            except Exception:
                body = {'message': raw}
            return e.code, body
        except URLError as e:
            raise RuntimeError(f'Twitch OAuth validation failed: {e.reason}') from e

    def start_device_login(self):
        self._flow_id += 1
        flow_id = self._flow_id
        self.verification_uri = ''
        threading.Thread(
            target=self._device_login_worker,
            args=(flow_id,),
            daemon=True,
        ).start()

    def _sleep_interruptible(self, seconds, flow_id):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if flow_id != self._flow_id:
                return False
            time.sleep(min(0.25, max(0.0, end - time.monotonic())))
        return flow_id == self._flow_id

    def _device_login_worker(self, flow_id):
        try:
            status, body = self._form_post(
                'https://id.twitch.tv/oauth2/device',
                {
                    'client_id': self.client_id,
                    'scopes': TWITCH_OAUTH_SCOPES,
                },
            )
            if flow_id != self._flow_id:
                return
            if status != 200 or not body.get('device_code'):
                msg = body.get('message') or f'HTTP {status}'
                self.auth_failed.emit(str(msg))
                return

            device_code = str(body['device_code'])
            user_code = str(body.get('user_code', ''))
            verification_uri = str(body.get('verification_uri', 'https://www.twitch.tv/activate'))
            interval = max(5, int(body.get('interval', 5)))
            expires_in = int(body.get('expires_in', 1800))

            self.verification_uri = verification_uri
            self.device_code_ready.emit(user_code, verification_uri)

            deadline = time.monotonic() + expires_in
            while time.monotonic() < deadline:
                if not self._sleep_interruptible(interval, flow_id):
                    return

                t_status, t_body = self._form_post(
                    'https://id.twitch.tv/oauth2/token',
                    {
                        'client_id': self.client_id,
                        'scopes': TWITCH_OAUTH_SCOPES,
                        'device_code': device_code,
                        'grant_type': 'urn:ietf:params:oauth:grant-type:device_code',
                    },
                )
                if flow_id != self._flow_id:
                    return

                if t_status == 200 and t_body.get('access_token'):
                    access_token = str(t_body['access_token'])
                    refresh_token = str(t_body.get('refresh_token', ''))
                    tok_expires = int(t_body.get('expires_in', 0))
                    v_status, v_body = self._validate_token(access_token)
                    login = str(v_body.get('login', '')) if v_status == 200 else ''
                    if flow_id == self._flow_id:
                        self.verification_uri = ''
                        self.auth_succeeded.emit(
                            access_token, refresh_token, login, tok_expires
                        )
                    return

                err = str(t_body.get('message', '')).lower()
                if t_status == 400 and err == 'authorization_pending':
                    continue
                if t_status == 400 and err == 'slow_down':
                    interval += 5
                    continue

                self.verification_uri = ''
                self.auth_failed.emit(str(t_body.get('message') or f'HTTP {t_status}'))
                return

            if flow_id == self._flow_id:
                self.verification_uri = ''
                self.auth_failed.emit('Authorization timed out')
        except Exception as e:
            if flow_id == self._flow_id:
                self.verification_uri = ''
                self.auth_failed.emit(str(e))

    def validate_or_refresh(self, access_token, refresh_token=''):
        self._refresh_token = (refresh_token or '').strip()
        flow_id = self._flow_id
        threading.Thread(
            target=self._validate_or_refresh_worker,
            args=(flow_id, (access_token or '').replace('oauth:', '').strip(), self._refresh_token),
            daemon=True,
        ).start()

    def _validate_or_refresh_worker(self, flow_id, access_token, refresh_token):
        try:
            if access_token:
                status, body = self._validate_token(access_token)
                if flow_id != self._flow_id:
                    return
                if status == 200:
                    expires_in = int(body.get('expires_in', 0))
                    login = str(body.get('login', ''))
                    if not refresh_token or expires_in > 300:
                        self.token_ready.emit(
                            access_token, refresh_token, login, expires_in, False
                        )
                        return

            if refresh_token:
                r_status, r_body = self._form_post(
                    'https://id.twitch.tv/oauth2/token',
                    {
                        'client_id': self.client_id,
                        'grant_type': 'refresh_token',
                        'refresh_token': refresh_token,
                    },
                )
                if flow_id != self._flow_id:
                    return
                if r_status == 200 and r_body.get('access_token'):
                    new_access = str(r_body['access_token'])
                    new_refresh = str(r_body.get('refresh_token', refresh_token))
                    new_expires = int(r_body.get('expires_in', 0))
                    v_status, v_body = self._validate_token(new_access)
                    login = str(v_body.get('login', '')) if v_status == 200 else ''
                    if flow_id == self._flow_id:
                        self.token_ready.emit(
                            new_access, new_refresh, login, new_expires, True
                        )
                    return

            if flow_id == self._flow_id:
                self.session_expired.emit()
        except Exception as e:
            if flow_id == self._flow_id:
                self.auth_failed.emit(str(e))

    def schedule_refresh(self, refresh_token, expires_in):
        self._refresh_token = (refresh_token or '').strip()
        self._refresh_timer.stop()
        if self._refresh_token and expires_in > 0:
            delay_sec = max(60, min(expires_in - 300, 3600 * 12))
            self._refresh_timer.start(int(delay_sec * 1000))

    def _on_refresh_timer(self):
        if self._refresh_token:
            self.validate_or_refresh('', self._refresh_token)

    def revoke_token(self, access_token):
        self.stop()
        token = (access_token or '').replace('oauth:', '').strip()
        if not token:
            return
        threading.Thread(
            target=self._revoke_worker,
            args=(token,),
            daemon=True,
        ).start()

    def _revoke_worker(self, token):
        try:
            self._form_post(
                'https://id.twitch.tv/oauth2/revoke',
                {'client_id': self.client_id, 'token': token},
            )
        except Exception:
            pass

    def cancel_login(self):
        self._flow_id += 1
        self.verification_uri = ''

    def stop(self):
        self._flow_id += 1
        self._refresh_token = ''
        self.verification_uri = ''
        self._refresh_timer.stop()


class ChannelPointsEventSub(QObject):
    log = pyqtSignal(str)
    redemption = pyqtSignal(str, str, str)
    rewards_loaded = pyqtSignal(int, object)
    rewards_load_failed = pyqtSignal(int, str)
    authorized = pyqtSignal(int, str, str)
    authorization_failed = pyqtSignal(int, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.token = ''
        self.channel = ''
        self.client_id = ''
        self.broadcaster_id = ''
        self.connect_url = 'wss://eventsub.wss.twitch.tv/ws'
        self._running = False
        self._reconnecting = False
        self._closing_for_reconnect = False
        self._retry_scheduled = False
        self.keepalive_interval = 15000
        self._generation = 0
        self._reward_request_id = 0
        self.socket = None
        self.keepalive_timer = QTimer(self)
        self.keepalive_timer.setSingleShot(True)
        self.keepalive_timer.timeout.connect(self._on_keepalive_timeout)
        self.authorized.connect(self._connect)
        self.authorization_failed.connect(self._on_authorization_failed)

    def start(self, token, channel):
        token = token.replace('oauth:', '').strip()
        channel = channel.strip().lstrip('#')
        if self._running and (token, channel) == (self.token, self.channel):
            return
        self.stop()
        self.token = token
        self.channel = channel
        self.connect_url = 'wss://eventsub.wss.twitch.tv/ws'
        self._reconnecting = False
        self._closing_for_reconnect = False
        self._retry_scheduled = False
        self._running = True
        generation = self._generation
        threading.Thread(
            target=self._authorize,
            args=(token, channel, generation),
            daemon=True,
        ).start()

    def _authorize(self, token, channel, generation):
        try:
            client_id, broadcaster_id = self._resolve_channel(token, channel)
            self.authorized.emit(generation, client_id, broadcaster_id)
        except Exception as e:
            self.authorization_failed.emit(generation, str(e))

    def load_rewards(self, token, channel):
        token = token.replace('oauth:', '').strip()
        channel = channel.strip().lstrip('#')
        self._reward_request_id += 1
        request_id = self._reward_request_id
        threading.Thread(
            target=self._fetch_rewards,
            args=(token, channel, request_id),
            daemon=True,
        ).start()
        return request_id

    def _resolve_channel(self, token, channel):
        validated = self._api_request(
            'https://id.twitch.tv/oauth2/validate',
            auth_scheme='OAuth',
            token=token,
        )
        client_id = validated.get('client_id')
        user_id = validated.get('user_id')
        scopes = validated.get('scopes', [])
        if not client_id or not user_id:
            raise RuntimeError('The token is invalid or is not a user access token')
        required_scopes = {'channel:read:redemptions', 'channel:manage:redemptions'}
        if not required_scopes.intersection(scopes):
            raise RuntimeError(
                'Token needs channel:read:redemptions or '
                'channel:manage:redemptions. Generate a new token with one of these scopes.'
            )

        users = self._api_request(
            'https://api.twitch.tv/helix/users?' + urlencode({'login': channel}),
            client_id=client_id,
            token=token,
        ).get('data', [])
        if not users:
            raise RuntimeError(f'Twitch channel not found: {channel}')
        broadcaster_id = str(users[0]['id'])
        if str(user_id) != broadcaster_id:
            raise RuntimeError('The OAuth token must belong to the channel broadcaster')
        return client_id, broadcaster_id

    def _fetch_rewards(self, token, channel, request_id):
        try:
            client_id, broadcaster_id = self._resolve_channel(token, channel)
            rewards = []
            cursor = None
            while True:
                params = {'broadcaster_id': broadcaster_id, 'first': 50}
                if cursor:
                    params['after'] = cursor
                response = self._api_request(
                    'https://api.twitch.tv/helix/channel_points/custom_rewards?'
                    + urlencode(params),
                    client_id=client_id,
                    token=token,
                )
                rewards.extend(response.get('data', []))
                cursor = response.get('pagination', {}).get('cursor')
                if not cursor:
                    break
            self.rewards_loaded.emit(request_id, rewards)
        except Exception as e:
            self.rewards_load_failed.emit(request_id, str(e))

    def _api_request(self, url, method='GET', body=None, auth_scheme='Bearer',
                     client_id=None, token=None):
        headers = {'Authorization': f'{auth_scheme} {token or self.token}'}
        if client_id:
            headers['Client-Id'] = client_id
        data = None
        if body is not None:
            data = json.dumps(body).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        request = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=15) as response:
                content = response.read().decode('utf-8')
                return json.loads(content) if content else {}
        except HTTPError as e:
            detail = e.read().decode('utf-8', errors='replace')
            raise RuntimeError(f'Twitch API returned HTTP {e.code}: {detail}') from e
        except URLError as e:
            raise RuntimeError(f'Twitch API connection failed: {e.reason}') from e

    def _connect(self, generation, client_id, broadcaster_id):
        if not self._running or generation != self._generation:
            return
        if QWebSocket is None:
            self._running = False
            self.log.emit('Channel points error: PyQt5.QtWebSockets is unavailable')
            return
        self.client_id = client_id
        self.broadcaster_id = broadcaster_id
        self.socket = QWebSocket()
        self.socket.textMessageReceived.connect(self._on_message)
        self.socket.disconnected.connect(self._on_disconnected)
        self.socket.error.connect(self._on_socket_error)
        self.socket.open(QUrl(self.connect_url))

    def _on_message(self, raw):
        if not self._running or self.sender() is not self.socket:
            return
        try:
            payload = json.loads(raw).get('payload', {})
            message_type = payload.get('metadata', {}).get('message_type')
            if message_type == 'session_welcome':
                session = payload.get('session', {})
                timeout = session.get('keepalive_timeout_seconds', 10)
                self.keepalive_interval = (timeout + 5) * 1000
                if not self._reconnecting:
                    threading.Thread(
                        target=self._subscribe,
                        args=(
                            session['id'],
                            self._generation,
                            self.client_id,
                            self.broadcaster_id,
                            self.token,
                        ),
                        daemon=True,
                    ).start()
                self._reconnecting = False
                self.log.emit('Channel points EventSub: connected')
            elif message_type == 'session_reconnect':
                reconnect_url = payload.get('session', {}).get('reconnect_url')
                if not reconnect_url:
                    raise RuntimeError('EventSub returned no reconnect URL')
                self.connect_url = reconnect_url
                self._reconnecting = True
                self._closing_for_reconnect = True
                self.socket.close()
            elif message_type == 'notification':
                event = payload.get('event', {})
                reward = event.get('reward', {})
                reward_id = str(reward.get('id', '')).strip()
                title = str(reward.get('title', '')).strip()
                user = str(event.get('user_login') or event.get('user_name') or '')
                if reward_id:
                    self.redemption.emit(reward_id, title, user)
            elif message_type == 'revocation':
                subscription = payload.get('subscription', {})
                self.log.emit(
                    'Channel points subscription revoked: '
                    + str(subscription.get('status', 'unknown'))
                )
            if self._running:
                self.keepalive_timer.start(self.keepalive_interval)
        except Exception as e:
            self.log.emit(f'Channel points EventSub error: {e}')

    def _subscribe(self, session_id, generation, client_id, broadcaster_id, token):
        if not self._running or generation != self._generation:
            return
        try:
            self._api_request(
                'https://api.twitch.tv/helix/eventsub/subscriptions',
                method='POST',
                client_id=client_id,
                token=token,
                body={
                    'type': 'channel.channel_points_custom_reward_redemption.add',
                    'version': '1',
                    'condition': {'broadcaster_user_id': broadcaster_id},
                    'transport': {'method': 'websocket', 'session_id': session_id},
                },
            )
            if self._running and generation == self._generation:
                self.log.emit('Channel points redemption subscription active')
        except Exception as e:
            if self._running and generation == self._generation:
                self.log.emit(f'Channel points subscription error: {e}')

    def _on_disconnected(self):
        if self.sender() is not self.socket:
            return
        self.keepalive_timer.stop()
        if not self._running:
            return
        if self._closing_for_reconnect:
            self._closing_for_reconnect = False
            self.socket.open(QUrl(self.connect_url))
            return
        self.log.emit('Channel points EventSub disconnected; reconnecting...')
        if not self._retry_scheduled:
            self._retry_scheduled = True
            generation = self._generation
            QTimer.singleShot(5000, lambda: self._retry_connection(generation))

    def _retry_connection(self, generation):
        self._retry_scheduled = False
        if self._running and self.socket and generation == self._generation:
            self.connect_url = 'wss://eventsub.wss.twitch.tv/ws'
            self._reconnecting = False
            self.socket.open(QUrl(self.connect_url))

    def _on_socket_error(self, _error):
        if self._running and self.sender() is self.socket:
            self.log.emit(f'Channel points WebSocket error: {self.socket.errorString()}')

    def _on_keepalive_timeout(self):
        if self._running and self.socket:
            self.log.emit('Channel points EventSub keepalive timed out')
            self.socket.close()

    def _on_authorization_failed(self, generation, error):
        if generation != self._generation:
            return
        self._running = False
        self.log.emit(f'Channel points authorization error: {error}')

    def stop(self):
        self._running = False
        self._generation += 1
        self.keepalive_timer.stop()
        if self.socket:
            self.socket.close()
            self.socket.deleteLater()
            self.socket = None


# ===================================================================
# 5. TWITCH BOT И ФОНОВЫЙ ПОТОК
# ===================================================================
class TwitchBot(commands.Bot):
    def __init__(self, token, channel, loop, on_log, on_text, blacklist,
                 prefix='!', word_blacklist=None, phrase_sounds=None,
                 on_sound=None):
        super().__init__(token=token, prefix='!!!',
                         initial_channels=[channel], loop=loop)
        self.on_log = on_log
        self.on_text = on_text
        self.blacklist = blacklist
        self.word_blacklist = word_blacklist if word_blacklist is not None else set()
        self.phrase_sounds = phrase_sounds if phrase_sounds is not None else []
        self.on_sound = on_sound
        self.prefix = normalize_prefix(prefix)

    async def event_ready(self):
        self.on_log(t('connected_as', nick=self.nick))

    async def event_message(self, message):
        if message.echo or not message.content:
            return
        if message.author.name.lower() in self.blacklist:
            return

        content = message.content
        matched = match_phrase_sound(content, self.phrase_sounds)
        if matched:
            if self.on_sound:
                self.on_sound(matched['phrase'], matched['audio'], message.author.name)
            if matched.get('skip_tts'):
                return

        text = None
        tts_prefix = f'{self.prefix}tts '
        ru_tts_prefix = f'{self.prefix}ттс '
        if content.startswith(tts_prefix) or content.startswith(ru_tts_prefix):
            text = content[len(tts_prefix):]
        elif content.startswith(self.prefix):
            text = content[len(self.prefix):]

        if text and text.strip():
            filtered = filter_blocked_words(text, self.word_blacklist)
            if filtered:
                self.on_log(f'{message.author.name}: {filtered}')
                self.on_text(filtered)


class BotThread(QThread):
    log = pyqtSignal(str)
    sound_triggered = pyqtSignal(str, str, str)
    stopped = pyqtSignal()

    def __init__(self, token, channel, tts, blacklist, prefix='!',
                 word_blacklist=None, phrase_sounds=None):
        super().__init__()
        self.token = token.replace('oauth:', '').strip()
        self.channel = channel.strip().lstrip('#')
        self.tts = tts
        self.blacklist = blacklist
        self.word_blacklist = word_blacklist if word_blacklist is not None else set()
        self.phrase_sounds = phrase_sounds if phrase_sounds is not None else []
        self.prefix = normalize_prefix(prefix)
        self.loop = None
        self.bot = None

    def run(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.bot = TwitchBot(self.token, self.channel, self.loop,
                                 self.log.emit, self.tts.speak, self.blacklist,
                                 self.prefix, self.word_blacklist,
                                 self.phrase_sounds, self.sound_triggered.emit)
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
        self.word_blacklist = set()
        self.phrase_sounds = []
        self.sound_players = {}
        self.reward_players = {}
        self._latest_rewards_request = 0
        self.refresh_token = ''
        self.auth_login = ''
        self._rewards_loaded_once = False

        self._setup_ui()
        self.auth = TwitchAuthManager(parent=self)
        self.auth.device_code_ready.connect(self.on_device_code_ready)
        self.auth.auth_succeeded.connect(self.on_auth_succeeded)
        self.auth.token_ready.connect(self.on_token_ready)
        self.auth.auth_failed.connect(self.on_auth_failed)
        self.auth.session_expired.connect(self.on_session_expired)

        self.eventsub = ChannelPointsEventSub(self)
        self.eventsub.log.connect(self.append_log)
        self.eventsub.redemption.connect(self.on_reward_redemption)
        self.eventsub.rewards_loaded.connect(self.on_channel_rewards_loaded)
        self.eventsub.rewards_load_failed.connect(self.on_channel_rewards_load_failed)
        self._populate_voices()
        self.load_settings()
        self.apply_audio()
        self._connect_signals()

        saved_token = self.controls_panel.token_edit.text().strip()
        if saved_token or self.refresh_token:
            self.auth.validate_or_refresh(saved_token, self.refresh_token)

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

        self.sidebar = SidebarNavigation(self)
        content_layout.addWidget(self.sidebar)

        self.stacked_widget = QStackedWidget(self)
        self.controls_panel = ControlsPanel(self)
        self.log_panel = LogPanel(self)
        self.blacklist_panel = BlacklistPanel(self)
        self.sounds_panel = SoundsPanel(self)
        self.rewards_panel = RewardsPanel(self)

        self.stacked_widget.addWidget(self.controls_panel)
        self.stacked_widget.addWidget(self.log_panel)
        self.stacked_widget.addWidget(self.blacklist_panel)
        self.stacked_widget.addWidget(self.sounds_panel)
        self.stacked_widget.addWidget(self.rewards_panel)

        content_layout.addWidget(self.stacked_widget, stretch=1)

        root_layout.addLayout(content_layout)

    def _populate_voices(self):
        all_voices = list_voices()
        by_lang = list_voices_by_lang()
        self.controls_panel.set_voices(by_lang, all_voices)

    def _connect_signals(self):
        self.sidebar.tab_changed.connect(self.stacked_widget.setCurrentIndex)
        self.controls_panel.lang_box.currentIndexChanged.connect(self.on_language_changed)
        self.controls_panel.voice_ru_box.currentTextChanged.connect(self.apply_audio)
        self.controls_panel.voice_en_box.currentTextChanged.connect(self.apply_audio)
        self.controls_panel.volume_slider.valueChanged.connect(self.apply_audio)
        self.controls_panel.test_btn.clicked.connect(self.test_speech)
        self.controls_panel.twitch_login_btn.clicked.connect(self.start_twitch_login)
        self.controls_panel.open_browser_btn.clicked.connect(self.open_auth_browser)
        self.controls_panel.cancel_login_btn.clicked.connect(self.cancel_twitch_login)
        self.controls_panel.twitch_logout_btn.clicked.connect(self.logout_twitch)
        self.sidebar.start_btn.clicked.connect(self.toggle_bot)
        self.sounds_panel.changed.connect(self.sync_phrase_sounds)
        self.sounds_panel.preview_requested.connect(self.preview_phrase_sound)
        self.sounds_panel.test_requested.connect(self.test_phrase_sound)
        self.sounds_panel.volume_slider.valueChanged.connect(self.apply_sound_volume)
        self.rewards_panel.refresh_requested.connect(self.load_channel_rewards)

        self.blacklist_panel.add_btn.clicked.connect(self.add_blacklist)
        self.blacklist_panel.user_edit.returnPressed.connect(self.add_blacklist)
        self.blacklist_panel.remove_btn.clicked.connect(self.remove_blacklist)
        self.blacklist_panel.users_list.delete_pressed.connect(self.remove_blacklist)

        self.del_shortcut = QShortcut(QKeySequence(Qt.Key_Delete), self.blacklist_panel.users_list)
        self.del_shortcut.setContext(Qt.WidgetShortcut)
        self.del_shortcut.activated.connect(self.remove_blacklist)

        self.blacklist_panel.add_word_btn.clicked.connect(self.add_word_blacklist)
        self.blacklist_panel.word_edit.returnPressed.connect(self.add_word_blacklist)
        self.blacklist_panel.remove_word_btn.clicked.connect(self.remove_word_blacklist)
        self.blacklist_panel.words_list.delete_pressed.connect(self.remove_word_blacklist)

        self.del_word_shortcut = QShortcut(QKeySequence(Qt.Key_Delete), self.blacklist_panel.words_list)
        self.del_word_shortcut.setContext(Qt.WidgetShortcut)
        self.del_word_shortcut.activated.connect(self.remove_word_blacklist)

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
        self.controls_panel.update_texts()
        self.sidebar.update_texts(is_running)
        self.log_panel.update_texts()
        self.blacklist_panel.update_texts()
        self.sounds_panel.update_texts()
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

    def load_channel_rewards(self):
        token = self.controls_panel.token_edit.text().strip()
        channel = self.controls_panel.channel_edit.text().strip()
        if not token or not channel:
            self.rewards_panel.status.setText(t('error_credentials'))
            return
        self.rewards_panel.status.setText(t('reward_list_loading'))
        self._latest_rewards_request = self.eventsub.load_rewards(token, channel)
        self.eventsub.start(token, channel)

    def ensure_eventsub_for_rewards(self):
        token = self.controls_panel.token_edit.text().strip()
        channel = self.controls_panel.channel_edit.text().strip()
        if token and channel:
            self.eventsub.start(token, channel)

    def on_channel_rewards_loaded(self, request_id, rewards):
        if request_id != self._latest_rewards_request:
            return
        self.rewards_panel.load_channel_rewards(rewards)
        if rewards:
            self.rewards_panel.status.setText(
                t('reward_list_loaded', count=len(rewards))
            )
        else:
            self.rewards_panel.status.setText(t('reward_list_empty'))

    def on_channel_rewards_load_failed(self, request_id, error):
        if request_id != self._latest_rewards_request:
            return
        self.rewards_panel.status.setText(t('reward_list_error', error=error))
        self.append_log(t('reward_list_error', error=error))

    def on_reward_redemption(self, reward_id, title, user):
        if user.lower() in self.blacklist:
            return
        for configured in self.rewards_panel.rows:
            reward = configured.to_dict()
            if reward['id'] == reward_id:
                audio_path = reward['audio']
                if audio_path:
                    self.play_reward_audio(reward_id, audio_path)
                self.append_log(t('reward_redeemed_log', title=title, user=user))
                return

    def sync_phrase_sounds(self):
        self.phrase_sounds[:] = self.sounds_panel.sound_configs()

    def apply_sound_volume(self, *_):
        vol = self.sounds_panel.volume_slider.value()
        for player in self.sound_players.values():
            player.setVolume(vol)

    def play_sound_file(self, key, audio_path):
        if not os.path.isfile(audio_path):
            self.append_log(t('audio_not_found', path=audio_path))
            return False
        player = self.sound_players.get(key)
        if player is None:
            player = QMediaPlayer(self)
            player.error.connect(
                lambda _error, p=player: self._on_sound_playback_error(p)
            )
            self.sound_players[key] = player
        player.stop()
        player.setVolume(self.sounds_panel.volume_slider.value())
        player.setMedia(QMediaContent(QUrl.fromLocalFile(audio_path)))
        player.play()
        return True

    def _on_sound_playback_error(self, player):
        msg = t('audio_playback_error', error=player.errorString())
        self.append_log(msg)
        self.sounds_panel.set_test_status(msg, 'error')

    def preview_phrase_sound(self, audio_path):
        audio_path = (audio_path or '').strip()
        if not audio_path:
            self.sounds_panel.set_test_status(t('sound_test_no_audio'), 'muted')
            return
        if self.play_sound_file('__preview__', audio_path):
            self.sounds_panel.set_test_status(
                t('sound_test_playing', file=os.path.basename(audio_path)), 'ok'
            )
        else:
            self.sounds_panel.set_test_status(
                t('audio_not_found', path=audio_path), 'error'
            )

    def test_phrase_sound(self, text):
        text = (text or '').strip()
        if not text:
            self.sounds_panel.set_test_status(t('sound_test_empty'), 'muted')
            self.sounds_panel.test_edit.setFocus()
            return
        self.sync_phrase_sounds()
        matched = match_phrase_sound(text, self.phrase_sounds)
        if not matched:
            self.sounds_panel.set_test_status(t('sound_test_no_match'), 'muted')
            return
        audio_path = matched['audio']
        if self.play_sound_file('__test__', audio_path):
            key = (
                'sound_test_matched_skip'
                if matched.get('skip_tts')
                else 'sound_test_matched'
            )
            self.sounds_panel.set_test_status(
                t(key, phrase=matched['phrase'], file=os.path.basename(audio_path)),
                'ok',
            )
            self.append_log(t('sound_test_log', phrase=matched['phrase'], text=text))
        else:
            self.sounds_panel.set_test_status(
                t('audio_not_found', path=audio_path), 'error'
            )

    def on_phrase_sound_triggered(self, phrase, audio_path, user):
        self.play_sound_file(f'phrase:{phrase.lower()}', audio_path)
        self.append_log(t('sound_triggered_log', phrase=phrase, user=user))

    def play_reward_audio(self, reward_id, audio_path):
        if not os.path.isfile(audio_path):
            self.append_log(t('audio_not_found', path=audio_path))
            return
        player = self.reward_players.get(reward_id)
        if player is None:
            player = QMediaPlayer(self)
            player.error.connect(
                lambda error: self.append_log(
                    t('audio_playback_error', error=player.errorString())
                )
            )
            self.reward_players[reward_id] = player
        player.setMedia(QMediaContent(QUrl.fromLocalFile(audio_path)))
        player.play()

    def append_log(self, text):
        self.log_panel.append_message(text)

    def add_blacklist(self):
        name = self.blacklist_panel.user_edit.text().strip().lstrip('@').lower()
        self.blacklist_panel.user_edit.clear()
        if not name or name in self.blacklist:
            return
        self.blacklist.add(name)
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

    def add_word_blacklist(self):
        word = self.blacklist_panel.word_edit.text().strip().lower()
        self.blacklist_panel.word_edit.clear()
        if not word or word in self.word_blacklist:
            return
        self.word_blacklist.add(word)
        self.refresh_word_blacklist()
        self.append_log(t('added_word_blacklist', word=word))

    def remove_word_blacklist(self):
        for item in self.blacklist_panel.words_list.selectedItems():
            word = item.text().lower()
            self.word_blacklist.discard(word)
            self.append_log(t('removed_word_blacklist', word=word))
        self.refresh_word_blacklist()

    def refresh_word_blacklist(self):
        self.blacklist_panel.words_list.clear()
        for word in sorted(self.word_blacklist):
            self.blacklist_panel.words_list.addItem(word)

    def toggle_bot(self):
        if self.thread and self.thread.isRunning():
            self.sidebar.start_btn.setEnabled(False)
            self.thread.stop()
        else:
            token = self.controls_panel.token_edit.text().strip()
            channel = self.controls_panel.channel_edit.text().strip()
            if not token or not channel:
                self.append_log(t('error_credentials'))
                return

            self._set_ui_running_state(True)
            self.append_log(t('connecting'))
            self.thread = BotThread(
                token,
                channel,
                self.tts,
                self.blacklist,
                self.controls_panel.prefix_edit.text(),
                self.word_blacklist,
                self.phrase_sounds,
            )
            self.thread.log.connect(self.append_log)
            self.thread.sound_triggered.connect(self.on_phrase_sound_triggered)
            self.thread.stopped.connect(self.on_bot_stopped)
            self.thread.start()
            if self.rewards_panel.rows:
                self.ensure_eventsub_for_rewards()

    def start_twitch_login(self):
        self.controls_panel.set_auth_state(False, pending_code='...')
        self.auth.start_device_login()

    def open_auth_browser(self):
        if self.auth.verification_uri:
            webbrowser.open(self.auth.verification_uri)

    def cancel_twitch_login(self):
        self.auth.cancel_login()
        self.controls_panel.set_auth_state(
            bool(self.auth_login and self.controls_panel.token_edit.text().strip()),
            login=self.auth_login,
        )

    def logout_twitch(self):
        old_token = self.controls_panel.token_edit.text().strip()
        self.eventsub.stop()
        self.auth.revoke_token(old_token)
        self.refresh_token = ''
        self.auth_login = ''
        self._rewards_loaded_once = False
        self.controls_panel.token_edit.clear()
        self.controls_panel.remember_check.setChecked(False)
        self.controls_panel.set_auth_state(False)
        self.save_settings()
        self.append_log(t('auth_logged_out_log'))

    def on_device_code_ready(self, user_code, verification_uri):
        self.controls_panel.set_auth_state(False, pending_code=user_code)
        webbrowser.open(verification_uri)

    def on_auth_succeeded(self, access_token, refresh_token, login, expires_in):
        prev_login = self.auth_login
        self.refresh_token = refresh_token
        self.auth_login = login
        self.controls_panel.token_edit.setText(access_token)
        self.controls_panel.remember_check.setChecked(True)
        current_channel = self.controls_panel.channel_edit.text().strip()
        if login and (not current_channel or current_channel.lower() == prev_login.lower()):
            self.controls_panel.channel_edit.setText(login)
        self.controls_panel.set_auth_state(True, login=login or current_channel)
        self.auth.schedule_refresh(refresh_token, expires_in)
        self.save_settings()
        self.append_log(t('auth_logged_in_log', login=login or current_channel))
        if self.controls_panel.channel_edit.text().strip():
            self._rewards_loaded_once = True
            self.load_channel_rewards()

    def on_token_ready(self, access_token, refresh_token, login, expires_in, was_refreshed):
        self.refresh_token = refresh_token
        if login:
            self.auth_login = login
        self.controls_panel.token_edit.setText(access_token)
        if not self.controls_panel.channel_edit.text().strip() and login:
            self.controls_panel.channel_edit.setText(login)
        display_login = self.auth_login or self.controls_panel.channel_edit.text().strip()
        if display_login:
            self.controls_panel.set_auth_state(True, login=display_login)
        self.auth.schedule_refresh(refresh_token, expires_in)
        if was_refreshed:
            self.eventsub.token = access_token
            self.save_settings()
            self.append_log(t('auth_refreshed_log'))
        if (not self._rewards_loaded_once
                and self.controls_panel.channel_edit.text().strip()):
            self._rewards_loaded_once = True
            self.load_channel_rewards()

    def on_auth_failed(self, error):
        is_logged = bool(self.auth_login and self.controls_panel.token_edit.text().strip())
        self.controls_panel.set_auth_state(
            is_logged,
            login=self.auth_login,
            status_text=t('auth_error', error=error),
        )
        self.append_log(t('auth_error', error=error))

    def on_session_expired(self):
        self.refresh_token = ''
        self.auth_login = ''
        self.controls_panel.token_edit.clear()
        self.controls_panel.set_auth_state(False, status_text=t('auth_expired'))
        self.save_settings()
        self.append_log(t('auth_expired'))

    def _set_ui_running_state(self, is_running):
        self.title_bar.set_status(is_running)
        self.controls_panel.set_auth_controls_enabled(not is_running)
        self.controls_panel.channel_edit.setEnabled(not is_running)
        self.controls_panel.prefix_edit.setEnabled(not is_running)
        self.sidebar.start_btn.setEnabled(True)
        self.sidebar.update_running_state(is_running)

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
        self.controls_panel.prefix_edit.setText(s.get('prefix', '!'))
        token = s.get('token', '')
        self.refresh_token = str(s.get('refresh_token', '') or '')
        self.auth_login = str(s.get('auth_login', '') or '')
        self.controls_panel.token_edit.setText(token)
        self.controls_panel.remember_check.setChecked(bool(token or self.refresh_token))
        if token and self.auth_login:
            self.controls_panel.set_auth_state(True, login=self.auth_login)
        rewards = s.get('rewards', [])
        if not isinstance(rewards, list):
            rewards = []
        if not rewards and (s.get('reward_id') or s.get('reward_title')):
            rewards = [{
                'id': s.get('reward_id', ''),
                'title': s.get('reward_title', ''),
                'audio': '',
            }]
        self.rewards_panel.load_rewards(
            [reward for reward in rewards if isinstance(reward, dict)]
        )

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

        self.word_blacklist.update(
            str(w).strip().lower()
            for w in s.get('word_blacklist', [])
            if str(w).strip()
        )
        self.refresh_word_blacklist()

        try:
            sound_vol = max(0, min(100, int(s.get('sound_volume', 80))))
        except (TypeError, ValueError):
            sound_vol = 80
        self.sounds_panel.volume_slider.setValue(sound_vol)
        self.sounds_panel.vol_val_lbl.setText(f'{sound_vol}%')

        phrase_sounds = s.get('phrase_sounds', [])
        if not isinstance(phrase_sounds, list):
            phrase_sounds = []
        self.sounds_panel.load_sounds(
            [item for item in phrase_sounds if isinstance(item, dict)]
        )
        self.sync_phrase_sounds()

    def save_settings(self):
        remember = self.controls_panel.remember_check.isChecked()
        s = {
            'channel': self.controls_panel.channel_edit.text(),
            'prefix': normalize_prefix(self.controls_panel.prefix_edit.text()),
            'voice_ru': self.controls_panel.voice_ru_box.currentText(),
            'voice_en': self.controls_panel.voice_en_box.currentText(),
            'volume': self.controls_panel.volume_slider.value(),
            'token': self.controls_panel.token_edit.text() if remember else '',
            'refresh_token': self.refresh_token if remember else '',
            'auth_login': self.auth_login if remember else '',
            'blacklist': sorted(self.blacklist),
            'word_blacklist': sorted(self.word_blacklist),
            'phrase_sounds': self.sounds_panel.sound_configs(),
            'sound_volume': self.sounds_panel.volume_slider.value(),
            'language': self.controls_panel.lang_box.currentData() or 'auto',
            'rewards': self.rewards_panel.reward_configs(),
        }
        try:
            with open(SETTINGS_PATH, 'w', encoding='utf-8') as f:
                json.dump(s, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'Error saving settings: {e}')

    def closeEvent(self, event):
        self.save_settings()
        self.auth.stop()
        for player in self.sound_players.values():
            player.stop()
        for player in self.reward_players.values():
            player.stop()
        if self.thread and self.thread.isRunning():
            self.thread.stop()
            self.thread.wait()
        self.eventsub.stop()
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
