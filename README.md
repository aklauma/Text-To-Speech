# Twitch Text-To-Speech

Minimalist pixelated desktop application that reads Twitch chat messages aloud using SAPI5 voices on Windows. Features a deep black pixel aesthetic, high-contrast typography, and dynamic adaptation to the Windows system accent color.

![Screenshot](assets/screenshot.png)

## Features
- **Pixel UI**: Custom frameless window with interactive status indicator `( ● ) LIVE` / `( ○ ) OFFLINE` and pixel typography (`Monocraft`).
- **Dashboard (Split View)**: Settings and live chat stream visible side-by-side on a single screen.
- **Voice per language**: choose separate Windows SAPI5 voices for Russian and English. Each chat message is split by alphabet, so mixed text is read by the matching voice. Defaults: the first Russian voice, and Microsoft Zira for English if installed. The `[ TEST VOICE ]` button reads one phrase in each language.
- Volume slider and one-click [ TEST VOICE ] preview
- Configurable command prefix (default `!`, for example `#tts hello` or `#hello`)
- Per-reward audio playback for Twitch channel-points redemptions; load the channel's reward list and choose an audio file for each reward
- Scrollable settings page with a fixed test button; bot start/stop lives in the left navigation
- Collapsible left-side pixel-glyph navigation
- Reward redemption monitoring runs independently from the chat TTS bot
- **System Adaptation**: Automatically inherits the Windows system accent color (via DWM registry) and system language (`SYSTEM`, `RU`, `EN`).
- **Inline Navigation**: Switch between settings, `[ LOG ]`, `[ BLACKLIST ]`, and `[ REWARDS ]` without modal popups.
- **Blacklist Filter**: Ignore specific chat users with fast addition and removal (via button or `Delete` key).

## Built with
- Python 3
- PyQt5
- Qt Multimedia and Qt WebSockets (included with PyQt5)
- TwitchIO
- pywin32 (Windows SAPI5)

## Requirements
- Windows 10 / 11 (64-bit)
- Twitch OAuth token (`oauth:xxxxxx`) and channel name
- At least one Russian and one English SAPI5 voice. Without a Russian voice, Russian text is read by an English voice and sounds wrong.

## Installation
1. Download `TwitchTTS.exe` from [Releases](../../releases).
2. Run `TwitchTTS.exe`.

## Usage
1. Enter your OAuth token and Twitch channel name.
2. Choose Russian and English voices, set the volume, press `[ TEST VOICE ]`.
3. Press `[ START BOT ]` in the left navigation.
4. Messages in chat that start with the configured prefix (default `!`, for example `!tts hello`) are read aloud.
5. In `[ REWARDS ]`, load the channel's rewards and choose an audio file for each one. The app matches redemptions by the reward ID returned by Twitch and plays the selected audio.
6. To ignore a user, add their nickname on the `[ BLACKLIST ]` tab.

The reward list and redemption detection use Twitch APIs. The OAuth token must belong to the channel broadcaster and include either `channel:read:redemptions` or `channel:manage:redemptions`. If the existing token lacks both scopes, generate a new token with one of them. This lets the app read reward IDs automatically rather than waiting for a test redemption or requiring manual ID entry.

## Build executable
```powershell
py -3.13 -m pip install -r requirements.txt pyinstaller
py -3.13 -m PyInstaller --clean --noconfirm --onefile --windowed --name TwitchTTS --icon assets\icon.ico --add-data "assets;assets" app.py
```
The executable is created at `dist\TwitchTTS.exe`.

## Run from source
```bash
pip install -r requirements.txt
python app.py
```

## Settings
Settings are saved to `settings.json` next to the executable: channel, command prefix, voices for each language, volume, blacklist, reward IDs/titles/audio paths, UI language, and optionally the OAuth token. If "Remember token" is on, the token is stored in plain text, so do not share this file.

## Credits
- UI design and window resizing: [@PlYtK](https://github.com/PlYtK)
- Per-language voices and packaging: [@aklauma](https://github.com/aklauma)
- Original creator: [@NayLay0nyan](https://github.com/NayLay0nyan)

## License
Copyright (C) 2026 aklauma

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. See [LICENSE](LICENSE).

Bundled fonts (Monocraft, Doto, Silkscreen) are licensed under the SIL Open Font License 1.1. See the `OFL-*.txt` files in `assets/fonts/`.
