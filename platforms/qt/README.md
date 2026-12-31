# Cross-Platform Edition (`PySide6`) — Windows 10/11 & Linux X11 / GNOME

Runs **all 5 widgets** natively on **Windows 10/11** and **Linux X11 / GNOME / KDE / XFCE** with:
- Frameless translucent glass window (`WindowStaysOnBottomHint`).
- **Free cursor dragging** from the header bar + **padlock lock/unlock** button (position & lock state saved automatically to `config.json`).
- Real system info via `psutil` + `shared.sysinfo`.

> For full device-by-device setup guides, see [README.md](../../README.md) or [README.id.md](../../README.id.md).

## Per-Widget Release Packages

Built automatically by [`.github/workflows/build-release.yml`](../../.github/workflows/build-release.yml):

| Widget | Windows 10/11 (`.exe`) | Linux X11 / GNOME (`tar.gz`) | Linux Wayland (`tar.gz`) |
| --- | --- | --- | --- |
| `velvet-bento` | `velvet-bento-windows-x86_64.exe` | `velvet-bento-linux-qt-x86_64.tar.gz` | `velvet-bento-wayland.tar.gz` |
| `antigravity-terminal` | `antigravity-terminal-windows-x86_64.exe` | `antigravity-terminal-linux-qt-x86_64.tar.gz` | `antigravity-terminal-wayland.tar.gz` |
| `claude-terminal` | `claude-terminal-windows-x86_64.exe` | `claude-terminal-linux-qt-x86_64.tar.gz` | `claude-terminal-wayland.tar.gz` |
| `pomo-desk` | `pomo-desk-windows-x86_64.exe` | `pomo-desk-linux-qt-x86_64.tar.gz` | `pomo-desk-wayland.tar.gz` |
| `sholat-hud` | `sholat-hud-windows-x86_64.exe` | `sholat-hud-linux-qt-x86_64.tar.gz` | `sholat-hud-wayland.tar.gz` |

## Run from Source

```bash
pip install -r platforms/qt/requirements.txt

# Velvet Bento
python platforms/qt/velvet_bento_qt.py

# Antigravity Terminal
python platforms/qt/antigravity_qt.py

# Claude Terminal
python platforms/qt/claude_qt.py

# Pomo Desk
python platforms/qt/pomo_desk_qt.py

# Sholat HUD
python platforms/qt/sholat_hud_qt.py

# Demo mode & language override
python platforms/qt/velvet_bento_qt.py --demo --lang id
```

## Config Locations

- **Windows:** `%APPDATA%\<widget>\config.json`
- **Linux:** `~/.config/<widget>/config.json`

## Build All 5 Windows `.exe` Files Locally

```bat
cd platforms\qt
build_windows.bat
```
Output files: `dist\velvet-bento-windows-x86_64.exe`, `dist\antigravity-terminal-windows-x86_64.exe`, `dist\claude-terminal-windows-x86_64.exe`, `dist\pomo-desk-windows-x86_64.exe`, `dist\sholat-hud-windows-x86_64.exe`.
