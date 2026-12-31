# Antigravity Terminal

Standalone mini-terminal widget for Wayland compositors (`niri`, `Hyprland`, `Sway`, etc.) featuring a living **Zero-G Antigravity character** drawn cleanly with **PyCairo**, plus real system info and `agy` CLI version detection.

<p align="center">
  <img src="../../assets/antigravity-terminal-demo.gif" alt="Antigravity Terminal animated demo" width="560" />
</p>

Supports **English (`en`)** and **Bahasa Indonesia (`id`)**.

## Modes (auto-cycles every ~14s, click card to switch manually)

- **`FLOAT`** — Gentle zero-gravity figure-8 levitation with blinking eyes & pulsing floor aura.
- **`THINK`** — 3 orbiting mini-agent orbs (`cyan`, `lavender`, `peach`) + rotating 4-point star.
- **`BOOST`** — Anti-gravity lift-off with thrust ripples and happy `^ ^` eyes.
- **`DRIFT`** — Calm sleeping drift with closed eyes and floating `z  Z`.

## Configuration (`~/.config/antigravity-terminal/config.json`)

| Key | Default | Description |
| --- | --- | --- |
| `language` | `"en"` | `"en"` or `"id"` |
| `anchor` | `"bottom-left"` | `"top-left"`, `"top-right"`, `"bottom-left"`, `"bottom-right"` |
| `margin_top` / `bottom` / `left` / `right` | `42` / `36` / `42` / `42` | Edge offsets in pixels |
| `width` | `648` | Card width in pixels |
| `opacity` | `0.42` | Glass card background opacity (`0.05` – `1.0`) |
| `fps_ms` | `95` | Animation tick interval in ms |
| `show_sysinfo` | `true` | Show sysinfo & `agy` CLI panel beside the character |

## Autostart & Toggle

**niri** (`~/.config/niri/config.kdl`):
```kdl
spawn-sh-at-startup "/path/to/wayland-widgets/widgets/antigravity-terminal/run.sh"
binds {
    Mod+Shift+A { spawn-sh "/path/to/wayland-widgets/widgets/antigravity-terminal/toggle.sh"; }
}
```
