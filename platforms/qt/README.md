# Cross-Platform Edition (`PySide6`) — Windows 10/11 & Linux X11 / GNOME

Runs **Antigravity Terminal** and **Claude Terminal** natively on **Windows 10/11** and **Linux X11 / GNOME / KDE / XFCE** with:
- Frameless translucent glass window (`WindowStaysOnBottomHint`).
- **Free cursor dragging** from the header bar + **padlock lock/unlock** button (position & lock state saved automatically to `config.json`).
- Real system info + live `agy` / `claude` CLI version detection.

> For full device-by-device setup guides, see the main [English README](../../README.md) or [Panduan Bahasa Indonesia](../../README.id.md).

## Download Prebuilt Binaries

Open the repository's **Releases** page or trigger **GitHub Actions** ([`build-release.yml`](../../.github/workflows/build-release.yml)) → `Actions` → `Build & Release`:
- **`windows-widgets-exe`**: `antigravity-terminal.exe` & `claude-terminal.exe` (Windows 10/11)
- **`linux-qt-widgets`**: `wayland-widgets-linux-qt-x86_64.tar.gz` (Linux X11 / GNOME / KDE / XFCE)
- **`wayland-source`**: `wayland-widgets-wayland-source.tar.gz` (GTK3 + GtkLayerShell source bundle)

## Run from Source

```bash
pip install -r platforms/qt/requirements.txt

# Antigravity Terminal
python platforms/qt/antigravity_qt.py

# Claude Terminal
python platforms/qt/claude_qt.py

# Demo mode & language override
python platforms/qt/claude_qt.py --demo --lang id
python platforms/qt/antigravity_qt.py --demo --lang en
```

## Config Locations

- **Windows:** `%APPDATA%\antigravity-terminal\config.json` & `%APPDATA%\claude-terminal\config.json`
- **Linux:** `~/.config/antigravity-terminal/config.json` & `~/.config/claude-terminal/config.json`

## Build Standalone Windows `.exe` Locally

On Windows:
```bat
cd platforms\qt
build_windows.bat
```
Output files will be created at `dist\antigravity-terminal.exe` and `dist\claude-terminal.exe`.
