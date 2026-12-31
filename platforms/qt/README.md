# Cross-Platform Edition (`PySide6`) — Windows 10/11 & Linux X11 / GNOME

Runs **Antigravity Terminal** natively on **Windows 10/11** and **Linux X11 / GNOME** with:
- Frameless translucent glass window (`WindowStaysOnBottomHint`).
- **Free cursor dragging** from the header bar + **padlock lock/unlock** button (position & lock state saved automatically to `config.json`).
- Real system info + live `agy` CLI version detection (zero external dependencies beyond `PySide6`).

## Run from Source

```bash
pip install -r platforms/qt/requirements.txt
python platforms/qt/antigravity_qt.py

# Or preview demo mode in Indonesian / English
python platforms/qt/antigravity_qt.py --demo --lang id
python platforms/qt/antigravity_qt.py --demo --lang en
```

## Config Location

- **Windows:** `%APPDATA%\antigravity-terminal\config.json`
- **Linux:** `~/.config/antigravity-terminal/config.json`

## Build Standalone Windows `.exe`

On Windows:
```bat
cd platforms\qt
build_windows.bat
```
Or use the **GitHub Actions** workflow (`.github/workflows/build-windows.yml`) → `Actions` → `Build Windows EXE` → download the `antigravity-terminal-windows` artifact.
