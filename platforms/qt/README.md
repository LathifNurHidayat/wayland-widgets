# Cross-Platform Edition (`PySide6`) — Windows 10/11 & Linux X11 / GNOME

Runs **Antigravity Terminal** and **Claude Terminal** natively on **Windows 10/11** and **Linux X11 / GNOME** with:
- Frameless translucent glass window (`WindowStaysOnBottomHint`).
- **Free cursor dragging** from the header bar + **padlock lock/unlock** button (position & lock state saved automatically to `config.json`).
- Real system info + live `agy` / `claude` CLI version detection.

## Run from Source

```bash
pip install -r platforms/qt/requirements.txt

# Antigravity Terminal
python platforms/qt/antigravity_qt.py

# Claude Terminal
python platforms/qt/claude_qt.py

# Demo mode & language override
python platforms/qt/claude_qt.py --demo --lang id
```

## Config Locations

- **Windows:** `%APPDATA%\antigravity-terminal\config.json` & `%APPDATA%\claude-terminal\config.json`
- **Linux:** `~/.config/antigravity-terminal/config.json` & `~/.config/claude-terminal/config.json`

## Build Standalone Windows `.exe`

On Windows:
```bat
cd platforms\qt
build_windows.bat
```
Or trigger **GitHub Actions** (`.github/workflows/build-windows.yml`) → `Actions` → `Build Windows EXE` → download `windows-widgets-exe`.
