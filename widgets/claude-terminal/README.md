# Claude Terminal

Standalone mini-terminal widget featuring the animated pixel-art **Clawd** mascot, real system info, `claude` CLI version detection, **header drag-to-move**, and a **padlock lock/unlock toggle**.

## OS Downloads ([Releases](https://github.com/LathifNurHidayat/wayland-widgets/releases))

| OS / Desktop | Package | Source |
| --- | --- | --- |
| **Windows 10/11** | `claude-terminal-windows-x86_64.exe` | [`platforms/qt/claude_qt.py`](../../platforms/qt/claude_qt.py) |
| **Linux X11 / GNOME / KDE** | `claude-terminal-linux-qt-x86_64.tar.gz` | [`platforms/qt/claude_qt.py`](../../platforms/qt/claude_qt.py) |
| **Linux Wayland** (`niri`, `Hyprland`, `Sway`) | `claude-terminal-wayland.tar.gz` | [`widgets/claude-terminal/`](.) |

<p align="center">
  <img src="../../assets/claude-terminal-demo.gif" alt="Claude Terminal animated demo" width="560" />
</p>

## Modes (auto-cycles every ~16s, click card body to switch)

- **`WALK`** — Clawd paces across the terminal floor with alternating legs.
- **`THINK`** — Rotating 6-ray vector star + `Thinking...` / `Brewing...` / `Crafting...`.
- **`WAVE`** — Bounces happily waving with `hi!`.
- **`SLEEP`** — Closed eyes with floating `z  Z`.

## Autostart & Toggle

**niri** (`~/.config/niri/config.kdl`):
```kdl
spawn-sh-at-startup "/path/to/wayland-widgets/widgets/claude-terminal/run.sh"
binds {
    Mod+Shift+C { spawn-sh "/path/to/wayland-widgets/widgets/claude-terminal/toggle.sh"; }
}
```

## Configuration (`~/.config/claude-terminal/config.json`)

| Key | Default | Description |
| --- | --- | --- |
| `language` | `"en"` | `"en"` or `"id"` |
| `anchor` | `"bottom-left"` | `"top-left"`, `"top-right"`, `"bottom-left"`, `"bottom-right"` |
| `width` / `opacity` | `648` / `0.42` | Card width & glass background opacity |
| `fps_ms` | `220` | Tick interval in ms |
| `show_sysinfo` | `true` | Show sysinfo & `claude` CLI version |
| `locked` | `false` | Lock position (also toggleable via padlock icon in header) |
