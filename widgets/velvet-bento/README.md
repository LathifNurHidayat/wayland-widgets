# Velvet Bento

Glass desktop dashboard widget with **English (`en`) / Bahasa Indonesia (`id`)** support.

## OS Downloads ([Releases](https://github.com/LathifNurHidayat/wayland-widgets/releases))

| OS / Desktop | Package | Source |
| --- | --- | --- |
| **Windows 10/11** | `velvet-bento-windows-x86_64.exe` | [`platforms/qt/velvet_bento_qt.py`](../../platforms/qt/velvet_bento_qt.py) |
| **Linux X11 / GNOME / KDE** | `velvet-bento-linux-qt-x86_64.tar.gz` | [`platforms/qt/velvet_bento_qt.py`](../../platforms/qt/velvet_bento_qt.py) |
| **Linux Wayland** (`niri`, `Hyprland`, `Sway`) | `velvet-bento-wayland.tar.gz` | [`widgets/velvet-bento/`](.) |

## Contents

1. **Hero Clock & Weather** — Dynamic greeting, `HH:MM:SS` clock, localized date, live weather via `wttr.in`.
2. **System Status & Mini Calendar** — 4 PyCairo ring gauges (`CPU`, `RAM`, `DISK`, `BAT` — auto-detects `BAT*` and thermal sensor), uptime, and monthly calendar highlighting today.
3. **Now Playing (MPRIS)** — Track title, artist, album art (when local `file://` URL is exposed), progress bar, and interactive `previous / play-pause / next` buttons via `playerctl`.
4. **Clawd Mini-Terminal** — Pixel-art mascot cycling through `WALK`, `THINK`, `WAVE`, and `SLEEP` (click the card to switch poses manually) alongside real `fastfetch`-style sysinfo (`OS`, `WM`, `Kernel`, `Shell`, `WiFi`, `IP`, `Power`).

## Configuration (`~/.config/velvet-bento/config.json`)

| Key | Default | Description |
| --- | --- | --- |
| `language` | `"en"` | `"en"` (English) or `"id"` (Bahasa Indonesia) |
| `greeting_name` | `""` | Optional name appended to greeting |
| `anchor` | `"top-left"` | `"top-left"`, `"top-right"`, `"bottom-left"`, `"bottom-right"` |
| `margin_top` / `left` / `right` / `bottom` | `72` / `42` / `42` / `42` | Edge offsets in pixels |
| `width` | `648` | Card stack width in pixels |
| `opacity` | `0.42` | Glass card background opacity (`0.05` – `1.0`) |
| `weather_city` | `""` | Empty = auto-detect via IP (`wttr.in`), or e.g. `"Jakarta"` |
| `clawd_fps_ms` | `220` | Animation tick interval in ms (higher = lower CPU) |
| `show_weather` / `show_calendar` / `show_media` / `show_clawd` | `true` | Toggle individual cards |

## Autostart & Toggle

**niri** (`~/.config/niri/config.kdl`):
```kdl
spawn-sh-at-startup "/path/to/wayland-widgets/widgets/velvet-bento/run.sh"
binds {
    Mod+Shift+H { spawn-sh "/path/to/wayland-widgets/widgets/velvet-bento/toggle.sh"; }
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
