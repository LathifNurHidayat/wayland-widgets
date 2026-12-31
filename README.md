# wayland-widgets

> **[English](README.md)** · [Bahasa Indonesia](README.id.md)

[![CI](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml)
[![Build & Release](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml)
[![Latest Release](https://img.shields.io/github/v/release/LathifNurHidayat/wayland-widgets?label=Release)](https://github.com/LathifNurHidayat/wayland-widgets/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-c4b5fd.svg)](LICENSE)

Lightweight, portable desktop widgets with dedicated **Windows 10/11**, **Linux X11 / GNOME / KDE / XFCE**, and **Linux Wayland** builds for **every widget** — zero Electron, zero heavy browser runtimes.

---

## Widgets & Per-OS Downloads

Each widget ships with its own separate package for every supported OS on the [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases) page (plus `SHA256SUMS.txt`):

| Widget | Windows 10/11 (`.exe`) | Linux X11 / GNOME / KDE (`tar.gz`) | Linux Wayland (`tar.gz`) |
| --- | --- | --- | --- |
| [**`velvet-bento`**](widgets/velvet-bento/) | `velvet-bento-windows-x86_64.exe` | `velvet-bento-linux-qt-x86_64.tar.gz` | `velvet-bento-wayland.tar.gz` |
| [**`antigravity-terminal`**](widgets/antigravity-terminal/) | `antigravity-terminal-windows-x86_64.exe` | `antigravity-terminal-linux-qt-x86_64.tar.gz` | `antigravity-terminal-wayland.tar.gz` |
| [**`claude-terminal`**](widgets/claude-terminal/) | `claude-terminal-windows-x86_64.exe` | `claude-terminal-linux-qt-x86_64.tar.gz` | `claude-terminal-wayland.tar.gz` |
| [**`pomo-desk`**](widgets/pomo-desk/) | `pomo-desk-windows-x86_64.exe` | `pomo-desk-linux-qt-x86_64.tar.gz` | `pomo-desk-wayland.tar.gz` |
| [**`sholat-hud`**](widgets/sholat-hud/) | `sholat-hud-windows-x86_64.exe` | `sholat-hud-linux-qt-x86_64.tar.gz` | `sholat-hud-wayland.tar.gz` |

> **macOS:** Not officially supported/tested yet.

### Overview

- **`velvet-bento`** — Compact glass dashboard: **Hero Clock & live weather**, **4 ring gauges** (`CPU`/`RAM`/`DISK`/`BAT`), **Mini Calendar**, **Now Playing** (`playerctl` on Linux; idle notice on Windows), and an animated **`Clawd` mini-terminal**. Supports **EN / ID**.
- **`antigravity-terminal`** — Standalone single-card mini-terminal with a living **Zero-G Antigravity character** (`FLOAT` / `THINK` / `BOOST` / `DRIFT`), orbiting mini-agent orbs, real sysinfo, and live `agy --version` detection. Supports **EN / ID**.
- **`claude-terminal`** — Standalone single-card mini-terminal with the pixel-art **`Clawd`** mascot (`WALK` / `THINK` / `WAVE` / `SLEEP`), real sysinfo, live `claude --version` detection, header drag, and lock toggle. Supports **EN / ID**.
- **`pomo-desk`** — 100% offline Pomodoro timer (`25 / 5 / 15`) with a **growing pixel-art plant** (`Seed` → `Sprout` → `Sapling` → `Bud` → `Bloom`), daily session counter, vector controls, header drag, and lock toggle. Supports **EN / ID**.
- **`sholat-hud`** — Daily prayer schedule, Hijri date & live countdown with **automatic nearest-location detection** (`ipwho.is` → Aladhan API, auto Kemenag RI `method=20` for Indonesia), daily offline cache, reminders, header drag, and lock toggle. Supports **EN / ID**.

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

### Pomo Desk — Live Preview

<p align="center">
  <img src="assets/pomo-desk-demo.gif" alt="Pomo Desk animated demo showing plant growing from Seed to Bloom" width="520" />
</p>

### Sholat HUD — Live Preview

<p align="center">
  <img src="assets/sholat-hud-demo.gif" alt="Sholat HUD animated demo showing prayer countdown and active tile" width="560" />
</p>

> *Clawd* and the *Antigravity* Zero-G spirit are unofficial community widgets inspired by Claude Code and Google Antigravity.

---

## Installation Guides (By Device)

<details open>
<summary><b>1. Linux Wayland — niri, Hyprland, Sway, River, Labwc, Wayfire</b></summary>

Native **GTK3 + GtkLayerShell + PyCairo** edition (lightest & best integrated).

#### Step 1 — Install system dependencies

| Distro | Command |
| --- | --- |
| **Fedora** | `sudo dnf install python3-gobject gtk3 gtk-layer-shell python3-cairo playerctl` |
| **Arch Linux / EndeavourOS / Manjaro** | `sudo pacman -S python-gobject gtk3 gtk-layer-shell python-cairo playerctl` |
| **Ubuntu / Debian / Pop!_OS** | `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 python3-cairo playerctl` |
| **openSUSE** | `sudo zypper install python3-gobject-Gdk typelib-1_0-Gtk-3_0 typelib-1_0-GtkLayerShell-0_1 python3-cairo playerctl` |

*(Optional: `playerctl` powers Velvet Bento's MPRIS media card; `nmcli` from NetworkManager shows your WiFi SSID.)*

#### Step 2 — Download one widget package (or clone the repo)

**From Releases (single widget):**
```bash
tar -xzf claude-terminal-wayland.tar.gz
cd claude-terminal-wayland
./widgets/claude-terminal/run.sh
```

**Or from Git (all widgets):**
```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets

./widgets/velvet-bento/run.sh
./widgets/antigravity-terminal/run.sh
./widgets/claude-terminal/run.sh

# Demo data / language override
./widgets/velvet-bento/run.sh --demo --lang en
./widgets/claude-terminal/run.sh --demo --lang id
```

#### Step 3 — Customize config (optional)

```bash
mkdir -p ~/.config/velvet-bento
cp widgets/velvet-bento/config.example.json ~/.config/velvet-bento/config.json

# Same pattern for:
# ~/.config/antigravity-terminal/config.json
# ~/.config/claude-terminal/config.json
```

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
2. Download whichever widget you want:
   - `velvet-bento-windows-x86_64.exe`
   - `antigravity-terminal-windows-x86_64.exe`
   - `claude-terminal-windows-x86_64.exe`
   - `pomo-desk-windows-x86_64.exe`
   - `sholat-hud-windows-x86_64.exe`
3. Double-click the `.exe` to launch.

> **SmartScreen Notice:** Because the `.exe` files are built automatically via GitHub Actions without a paid code-signing certificate, Windows may show *"Windows protected your PC"*. Click **More info → Run anyway** if downloaded directly from this repository's Releases page.

#### Option B — Run from Python Source
1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/) (check *Add Python to PATH*).
2. Open **PowerShell** or **Command Prompt**:
   ```powershell
   git clone https://github.com/LathifNurHidayat/wayland-widgets.git
   cd wayland-widgets
   pip install -r platforms/qt/requirements.txt

   python platforms\qt\velvet_bento_qt.py
   # or
   python platforms\qt\antigravity_qt.py
   # or
   python platforms\qt\claude_qt.py
   ```

#### Option C — Build All 5 `.exe` Files Locally
```bat
cd platforms\qt
build_windows.bat
```
Output files appear in `platforms\qt\dist\*-windows-x86_64.exe`.

#### Autostart on Windows Login
1. Press `Win + R`, type `shell:startup`, and press **Enter**.
2. Place a shortcut to your chosen `.exe` inside that Startup folder.

#### Configuration & Language (`en` / `id`)
Saved automatically at:
- `%APPDATA%\velvet-bento\config.json`
- `%APPDATA%\antigravity-terminal\config.json`
- `%APPDATA%\claude-terminal\config.json`

Example (`velvet-bento` in Indonesian, hiding the idle media card on Windows):
```json
{
  "language": "id",
  "opacity": 0.56,
  "show_media": false,
  "locked": false
}
```

</details>

<details>
<summary><b>3. Linux X11 / GNOME / KDE / XFCE / Cinnamon / Linux Mint</b></summary>

GNOME (Mutter) and pure X11 sessions do not implement `wlr-layer-shell`, so use each widget's **Qt (`PySide6`) edition**.

#### Option A — Prebuilt Standalone Package (Per Widget)
1. Download the package for the widget you want from [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases):
   - `velvet-bento-linux-qt-x86_64.tar.gz`
   - `antigravity-terminal-linux-qt-x86_64.tar.gz`
   - `claude-terminal-linux-qt-x86_64.tar.gz`
   - `pomo-desk-linux-qt-x86_64.tar.gz`
   - `sholat-hud-linux-qt-x86_64.tar.gz`
2. Extract and run (example for `claude-terminal`):
   ```bash
   tar -xzf claude-terminal-linux-qt-x86_64.tar.gz
   cd claude-terminal-linux-qt-x86_64
   chmod +x claude-terminal
   ./claude-terminal
   ```
   *(On minimal Ubuntu 24.04+ / Debian systems, if Qt reports a missing `xcb-cursor` library, install `sudo apt install libxcb-cursor0`.)*

#### Option B — Run from Source (`venv`)
```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets
python3 -m venv .venv
source .venv/bin/activate
pip install -r platforms/qt/requirements.txt

python platforms/qt/velvet_bento_qt.py
# or antigravity_qt.py / claude_qt.py
```

#### Autostart (`.desktop` file)
Create `~/.config/autostart/<widget>.desktop`:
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
| **Linux Wayland: `GtkLayerShell` / `libgtk-layer-shell.so.0` error** | Install `gtk-layer-shell` for your distro and launch via `./widgets/<name>/run.sh`. |
| **Widget doesn't stay on desktop in GNOME / X11** | GNOME/Mutter and X11 don't support `wlr-layer-shell`. Use the widget's **`linux-qt-x86_64.tar.gz`** edition. |
| **Qt binary fails on Ubuntu 24.04+ with `xcb` error** | Run `sudo apt install libxcb-cursor0` and try again. |
| **`velvet-bento` Media card says `No player` on Windows** | `playerctl` is Linux-only. Set `"show_media": false` in `%APPDATA%\velvet-bento\config.json` to hide that card. |
| **`agy` / `claude` shows `Not installed`** | The widget checks `agy --version` / `claude --version` in your `PATH`. |
| **Widget moved off-screen after disconnecting a monitor** | Reset `x`/`y` (Qt) or `margin_top`/`margin_left` (Wayland) in `config.json`, or delete the file to restore defaults. |

---

## Build & Release (GitHub Actions)

- [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — validates Python syntax, JSON configs, shell scripts, and workflow YAML on push/PR.
- [`.github/workflows/build-release.yml`](.github/workflows/build-release.yml) — matrix-builds **all 15 per-widget OS packages** (5 widgets × Windows `.exe`, Linux Qt `tar.gz`, Wayland `tar.gz`), generates `SHA256SUMS.txt`, and publishes automatically on tag `v*`:

```bash
git tag v1.0.0
git push origin v1.0.0
```

## License

[MIT](LICENSE) © 2026 LathifNurHidayat
