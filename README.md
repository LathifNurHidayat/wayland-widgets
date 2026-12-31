# wayland-widgets

> **[English](README.md)** · [Bahasa Indonesia](README.id.md)

Lightweight, portable desktop widgets for Wayland compositors supporting `wlr-layer-shell` (**niri**, **Hyprland**, **Sway**, **River**, **Labwc**, **Wayfire**) — built with **GTK3 + GtkLayerShell + PyCairo**, zero Electron, zero heavy frameworks.

---

## Widgets

| Widget | Description | Preview |
| --- | --- | --- |
| [`velvet-bento`](widgets/velvet-bento/) | Compact glass dashboard: **Hero Clock & live weather**, **4 Cairo ring gauges** (`CPU`/`RAM`/`DISK`/`BAT`), **Mini Calendar**, **Now Playing (MPRIS)**, and an animated **`Clawd` mini-terminal** (`WALK` / `THINK` / `WAVE` / `SLEEP`) with real `fastfetch`-style sysinfo. Supports **EN / ID**. | Below |
| [`antigravity-terminal`](widgets/antigravity-terminal/) | Standalone single-card mini-terminal with a living **Zero-G Antigravity character** (`FLOAT` / `THINK` / `BOOST` / `DRIFT`), orbiting mini-agent orbs, real sysinfo, and live `agy --version` detection. Supports **EN / ID**. | Below |
| [`claude-terminal`](widgets/claude-terminal/) | Standalone single-card mini-terminal with the pixel-art **`Clawd`** mascot (`WALK` / `THINK` / `WAVE` / `SLEEP`), real sysinfo, live `claude --version` detection, header drag, and lock toggle. Supports **EN / ID**. | Below |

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

## Requirements

- A Wayland compositor with `wlr-layer-shell` support (`niri`, `Hyprland`, `Sway`, etc.)
  *(Not directly supported on GNOME/Mutter or pure X11.)*
- Python 3, `PyGObject` (GTK3), `gtk-layer-shell`, `PyCairo`
- Optional: `playerctl` (MPRIS media card), `nmcli` (WiFi SSID readout)

### Install Dependencies

| Distro | Command |
| --- | --- |
| **Fedora** | `sudo dnf install python3-gobject gtk3 gtk-layer-shell python3-cairo playerctl` |
| **Arch Linux** | `sudo pacman -S python-gobject gtk3 gtk-layer-shell python-cairo playerctl` |
| **Ubuntu / Debian** | `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 python3-cairo playerctl` |
| **openSUSE** | `sudo zypper install python3-gobject-Gdk typelib-1_0-Gtk-3_0 typelib-1_0-GtkLayerShell-0_1 python3-cairo playerctl` |

---

## Quick Start

```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets

# Run Velvet Bento (auto-detects libgtk-layer-shell.so.0 across distros)
./widgets/velvet-bento/run.sh

# Or run the standalone Antigravity / Claude Terminal widgets
./widgets/antigravity-terminal/run.sh
./widgets/claude-terminal/run.sh

# Or preview with anonymized demo data / switch language
./widgets/velvet-bento/run.sh --demo --lang en
./widgets/velvet-bento/run.sh --demo --lang id
```

### Configuration

Copy the example config to customize language (`"en"` or `"id"`), greeting name, anchor corner, opacity, or toggle individual cards:

```bash
mkdir -p ~/.config/velvet-bento
cp widgets/velvet-bento/config.example.json ~/.config/velvet-bento/config.json
```

See [`widgets/velvet-bento/README.md`](widgets/velvet-bento/README.md) for all options and autostart snippets (`niri`, `Hyprland`, `Sway`).

---

## Cross-Platform Support (Windows 10/11 & Linux X11 / GNOME)

- **Linux Wayland (`niri`, `Hyprland`, `Sway`, etc.):** Use `widgets/*` (GTK3 + GtkLayerShell). Drag any widget's **header bar** to reposition it — click the small padlock icon to lock/unlock. Coordinates save automatically to `config.json`.
- **Windows 10/11 & Linux X11 / GNOME:** Use [`platforms/qt/`](platforms/qt/) (`PySide6` edition) with native cursor dragging, lock toggle, and a **GitHub Actions** workflow (`.github/workflows/build-windows.yml`) that builds a standalone `antigravity-terminal.exe`.

## Adding Your Own Widget

Drop any new widget into `widgets/<your-widget>/` with its own `widget.py`, `run.sh`, and `README.md` so the repository stays clean and modular.

## License

[MIT](LICENSE) © 2026 LathifNurHidayat
