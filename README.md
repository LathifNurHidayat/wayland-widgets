# wayland-widgets

> **[English](README.md)** · [Bahasa Indonesia](README.id.md)

[![CI](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml)
[![Build & Release](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml)
[![Latest Release](https://img.shields.io/github/v/release/LathifNurHidayat/wayland-widgets?label=Release)](https://github.com/LathifNurHidayat/wayland-widgets/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-c4b5fd.svg)](LICENSE)

Lightweight, portable desktop widgets for **Linux Wayland** (`niri`, `Hyprland`, `Sway`, `River`, `Labwc`, `Wayfire`), **Linux X11 / GNOME / KDE / XFCE**, and **Windows 10/11** — zero Electron, zero heavy browser runtimes.

---

## Widgets

| Widget | Description | Platforms |
| --- | --- | --- |
| [`velvet-bento`](widgets/velvet-bento/) | Compact glass dashboard: **Hero Clock & live weather**, **4 Cairo ring gauges** (`CPU`/`RAM`/`DISK`/`BAT`), **Mini Calendar**, **Now Playing (MPRIS)**, and an animated **`Clawd` mini-terminal** (`WALK` / `THINK` / `WAVE` / `SLEEP`) with real `fastfetch`-style sysinfo. **EN / ID**. | Linux Wayland (`wlr-layer-shell`) |
| [`antigravity-terminal`](widgets/antigravity-terminal/) | Standalone single-card mini-terminal with a living **Zero-G Antigravity character** (`FLOAT` / `THINK` / `BOOST` / `DRIFT`), orbiting mini-agent orbs, real sysinfo, and live `agy --version` detection. **EN / ID**. | Wayland, Windows 10/11, Linux X11/GNOME |
| [`claude-terminal`](widgets/claude-terminal/) | Standalone single-card mini-terminal with the pixel-art **`Clawd`** mascot (`WALK` / `THINK` / `WAVE` / `SLEEP`), real sysinfo, live `claude --version` detection, header drag, and lock toggle. **EN / ID**. | Wayland, Windows 10/11, Linux X11/GNOME |

### Velvet Bento — Live Preview

<p align="center">
  <img src="assets/velvet-bento-demo.gif" alt="Velvet Bento animated demo showing Clawd walking, thinking, waving, and sleeping" width="520" />
</p>

### Antigravity Terminal — Live Preview

<p align="center">
  <img src="assets/antigravity-terminal-demo.gif" alt="Antigravity Terminal animated demo showing FLOAT, THINK, BOOST, and DRIFT Zero-G animations" width="560" />
</p>

### Claude Terminal — Live Preview

<p align="center">
  <img src="assets/claude-terminal-demo.gif" alt="Claude Terminal animated demo showing Clawd walking, thinking, waving, and sleeping" width="560" />
</p>

> *Clawd* and the *Antigravity* Zero-G spirit are unofficial community widgets inspired by Claude Code and Google Antigravity.

---

## Which Version Should I Use?

| Your Device / Desktop | Recommended Edition | Download / Folder |
| --- | --- | --- |
| **Linux Wayland** (`niri`, `Hyprland`, `Sway`, `River`, `Labwc`, `Wayfire`) | Native **GTK3 + GtkLayerShell + PyCairo** *(lightest)* | Clone repo or [`wayland-source` tarball](https://github.com/LathifNurHidayat/wayland-widgets/releases) → `widgets/*` |
| **Windows 10 / 11** | Standalone **`.exe`** *(no Python required)* or **PySide6** source | [`antigravity-terminal.exe` / `claude-terminal.exe`](https://github.com/LathifNurHidayat/wayland-widgets/releases) or `platforms/qt/` |
| **Linux X11 / GNOME / KDE / XFCE / Cinnamon / Linux Mint** | Standalone **Linux Qt binary** or **PySide6** source | [`wayland-widgets-linux-qt-x86_64.tar.gz`](https://github.com/LathifNurHidayat/wayland-widgets/releases) or `platforms/qt/` |
| **macOS** | Not officially supported/tested yet | — |

---

## Installation Guides (By Device)

<details open>
<summary><b>1. Linux Wayland — niri, Hyprland, Sway, River, Labwc, Wayfire</b></summary>

#### Step 1 — Install system dependencies

| Distro | Command |
| --- | --- |
| **Fedora** | `sudo dnf install python3-gobject gtk3 gtk-layer-shell python3-cairo playerctl` |
| **Arch Linux / EndeavourOS / Manjaro** | `sudo pacman -S python-gobject gtk3 gtk-layer-shell python-cairo playerctl` |
| **Ubuntu / Debian / Pop!_OS** | `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 python3-cairo playerctl` |
| **openSUSE** | `sudo zypper install python3-gobject-Gdk typelib-1_0-Gtk-3_0 typelib-1_0-GtkLayerShell-0_1 python3-cairo playerctl` |

*(Optional: `playerctl` is used by Velvet Bento's MPRIS media card; `nmcli` from NetworkManager shows your WiFi SSID.)*

#### Step 2 — Download & run

```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets

# Run Velvet Bento (auto-detects libgtk-layer-shell.so.0 across distros)
./widgets/velvet-bento/run.sh

# Or run standalone terminal widgets
./widgets/antigravity-terminal/run.sh
./widgets/claude-terminal/run.sh

# Preview with anonymized demo data or override language
./widgets/velvet-bento/run.sh --demo --lang en
./widgets/claude-terminal/run.sh --demo --lang id
```

#### Step 3 — Customize config (optional)

Copy the example config for the widget you use:

```bash
mkdir -p ~/.config/velvet-bento
cp widgets/velvet-bento/config.example.json ~/.config/velvet-bento/config.json

# Same pattern for standalone widgets:
# ~/.config/antigravity-terminal/config.json
# ~/.config/claude-terminal/config.json
```

See each widget's README for all keys: [`velvet-bento`](widgets/velvet-bento/README.md), [`antigravity-terminal`](widgets/antigravity-terminal/README.md), [`claude-terminal`](widgets/claude-terminal/README.md).

#### Step 4 — Autostart & toggle shortcut

**niri** (`~/.config/niri/config.kdl`):
```kdl
spawn-sh-at-startup "/path/to/wayland-widgets/widgets/velvet-bento/run.sh"
binds {
    Mod+Shift+H { spawn-sh "/path/to/wayland-widgets/widgets/velvet-bento/toggle.sh"; }
    Mod+Shift+A { spawn-sh "/path/to/wayland-widgets/widgets/antigravity-terminal/toggle.sh"; }
    Mod+Shift+C { spawn-sh "/path/to/wayland-widgets/widgets/claude-terminal/toggle.sh"; }
}
```

**Hyprland** (`~/.config/hypr/hyprland.conf`):
```ini
exec-once = /path/to/wayland-widgets/widgets/velvet-bento/run.sh
bind = SUPER SHIFT, H, exec, /path/to/wayland-widgets/widgets/velvet-bento/toggle.sh
```

**Sway** (`~/.config/sway/config`):
```text
exec /path/to/wayland-widgets/widgets/velvet-bento/run.sh
bindsym $mod+Shift+h exec /path/to/wayland-widgets/widgets/velvet-bento/toggle.sh
```

</details>

<details>
<summary><b>2. Windows 10 / 11</b></summary>

#### Option A — Easiest: Prebuilt `.exe` (No Python Needed)
1. Open the [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases) page.
2. Download `antigravity-terminal.exe` and/or `claude-terminal.exe` (and verify with `SHA256SUMS.txt` if desired).
3. Double-click the `.exe` to launch.

> **SmartScreen Notice:** Because the `.exe` is built automatically via GitHub Actions without a paid code-signing certificate, Windows may show *"Windows protected your PC"*. Click **More info → Run anyway** if you downloaded it directly from this repository's Releases page.

#### Option B — Run from Python Source
1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/) (check *Add Python to PATH*).
2. Open **PowerShell** or **Command Prompt**:
   ```powershell
   git clone https://github.com/LathifNurHidayat/wayland-widgets.git
   cd wayland-widgets
   pip install -r platforms/qt/requirements.txt

   python platforms\qt\antigravity_qt.py
   # or
   python platforms\qt\claude_qt.py
   ```

#### Option C — Build `.exe` Yourself Locally
```bat
cd platforms\qt
build_windows.bat
```
Output files will appear at `platforms\qt\dist\antigravity-terminal.exe` and `platforms\qt\dist\claude-terminal.exe`.

#### Autostart on Windows Login
1. Press `Win + R`, type `shell:startup`, and press **Enter**.
2. Create a shortcut to `antigravity-terminal.exe` or `claude-terminal.exe` inside that Startup folder.

#### Configuration & Language (`en` / `id`)
Config files are saved automatically at:
- `%APPDATA%\antigravity-terminal\config.json`
- `%APPDATA%\claude-terminal\config.json`

Example to switch to Bahasa Indonesia and adjust opacity:
```json
{
  "language": "id",
  "opacity": 0.56,
  "locked": false
}
```

</details>

<details>
<summary><b>3. Linux X11 / GNOME / KDE / XFCE / Cinnamon / Linux Mint</b></summary>

GNOME (Mutter) and pure X11 sessions do not implement `wlr-layer-shell`, so use the **PySide6 Qt edition** instead.

#### Option A — Prebuilt Standalone Binary
1. Download `wayland-widgets-linux-qt-x86_64.tar.gz` from [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases).
2. Extract and run:
   ```bash
   tar -xzf wayland-widgets-linux-qt-x86_64.tar.gz
   cd wayland-widgets-linux-qt-x86_64
   chmod +x antigravity-terminal claude-terminal

   ./claude-terminal
   # or
   ./antigravity-terminal
   ```
   *(On minimal Ubuntu 24.04+ / Debian systems, if Qt complains about missing xcb-cursor, install `sudo apt install libxcb-cursor0`.)*

#### Option B — Run from Source (`venv`)
```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets
python3 -m venv .venv
source .venv/bin/activate
pip install -r platforms/qt/requirements.txt

python platforms/qt/claude_qt.py
# or
python platforms/qt/antigravity_qt.py
```

#### Autostart (`.desktop` file)
Create `~/.config/autostart/claude-terminal.desktop`:
```ini
[Desktop Entry]
Type=Application
Name=Claude Terminal Widget
Exec=/full/path/to/claude-terminal
Terminal=false
```

</details>

---

## How to Use

- **Move widget:** Drag directly from the **header bar** (position saves automatically to `config.json`).
- **Lock / unlock position:** Click the small **padlock icon** on the right side of the header bar.
- **Switch animation mode manually:** Click the body of the terminal card (it also auto-cycles automatically).
- **CLI flags (all widgets):**

| Flag | Example | Description |
| --- | --- | --- |
| `--demo` | `--demo` | Show anonymized sample values (safe for screenshots) |
| `--lang` | `--lang en` / `--lang id` | Override language from `config.json` |

---

## Troubleshooting

| Problem | Solution |
| --- | --- |
| **Windows shows "Windows protected your PC"** | Unsigned PyInstaller `.exe`. Click **More info → Run anyway** (only if downloaded from this repo's Releases). |
| **Linux Wayland: `GtkLayerShell` / `libgtk-layer-shell.so.0` error** | Make sure the `gtk-layer-shell` package for your distro is installed, and launch via `./widgets/<name>/run.sh` (it auto-preloads the shared library). |
| **Widget doesn't stay on desktop in GNOME / X11** | GNOME/Mutter and X11 don't support `wlr-layer-shell`. Use the **Qt edition** (`platforms/qt/` or `linux-qt-x86_64.tar.gz`). |
| **Qt binary fails on Ubuntu 24.04+ with `xcb` error** | Run `sudo apt install libxcb-cursor0` and try again. |
| **`agy` / `claude` shows `Not installed`** | The widget checks `agy --version` / `claude --version` in your `PATH`. Make sure the CLI binary is available in your system/login `PATH`. |
| **Widget moved off-screen after disconnecting a monitor** | Open the widget's `config.json` and reset `x`/`y` (Qt) or `margin_top`/`margin_left` (Wayland), or delete the file to restore defaults. |

---

## Build & Release (GitHub Actions)

This repository includes two workflows:
- [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — runs automatically on pushes/PRs to `main` (checks Python syntax, JSON configs, shell scripts, and workflow YAML).
- [`.github/workflows/build-release.yml`](.github/workflows/build-release.yml) — builds:
  - `windows-widgets-exe` (`antigravity-terminal.exe` & `claude-terminal.exe`)
  - `linux-qt-widgets` (`wayland-widgets-linux-qt-x86_64.tar.gz`)
  - `wayland-source` (`wayland-widgets-wayland-source.tar.gz`)

**Trigger a test build manually:** `GitHub → Actions → Build & Release → Run workflow`.

**Publish a new GitHub Release automatically:**
```bash
git tag v1.0.0
git push origin v1.0.0
```
GitHub Actions will build all Windows & Linux packages, generate `SHA256SUMS.txt`, and publish them to the **Releases** page automatically.

---

## Adding Your Own Widget

Drop any new widget into `widgets/<your-widget>/` with its own `widget.py`, `run.sh`, `config.example.json`, and `README.md` so the repository stays clean and modular.

## License

[MIT](LICENSE) © 2026 LathifNurHidayat
