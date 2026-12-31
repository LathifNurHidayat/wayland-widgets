# Pomo Desk

Offline Pomodoro focus timer (`25 / 5 / 15`) with a **growing pixel-art plant** inside a terracotta pot, bilingual **English (`en`) / Bahasa Indonesia (`id`)** support, **header drag-to-move**, and a **padlock lock/unlock toggle**.

## OS Downloads ([Releases](https://github.com/LathifNurHidayat/wayland-widgets/releases))

| OS / Desktop | Package | Source |
| --- | --- | --- |
| **Windows 10/11** | `pomo-desk-windows-x86_64.exe` | [`platforms/qt/pomo_desk_qt.py`](../../platforms/qt/pomo_desk_qt.py) |
| **Linux X11 / GNOME / KDE** | `pomo-desk-linux-qt-x86_64.tar.gz` | [`platforms/qt/pomo_desk_qt.py`](../../platforms/qt/pomo_desk_qt.py) |
| **Linux Wayland** (`niri`, `Hyprland`, `Sway`) | `pomo-desk-wayland.tar.gz` | [`widgets/pomo-desk/`](.) |

<p align="center">
  <img src="../../assets/pomo-desk-demo.gif" alt="Pomo Desk animated demo showing plant growing from Seed to Bloom" width="520" />
</p>

## Plant Growth Stages

1. **Seed** (`0%` / idle)
2. **Sprout** (`1–39%`)
3. **Sapling** (`40–79%`)
4. **Bud** (`80–99%`)
5. **Bloom** (`100%` / break / done)

## Autostart & Toggle

**niri** (`~/.config/niri/config.kdl`):
```kdl
spawn-sh-at-startup "/path/to/wayland-widgets/widgets/pomo-desk/run.sh"
binds {
    Mod+Shift+P { spawn-sh "/path/to/wayland-widgets/widgets/pomo-desk/toggle.sh"; }
}
```

## Configuration (`~/.config/pomo-desk/config.json`)

| Key | Default | Description |
| --- | --- | --- |
| `language` | `"en"` | `"en"` or `"id"` |
| `focus_minutes` / `short_break_minutes` / `long_break_minutes` | `25` / `5` / `15` | Phase lengths in minutes |
| `cycles_before_long` / `daily_goal` | `4` / `8` | Sessions before long break & daily target |
| `auto_start_break` / `auto_start_focus` | `false` / `false` | Automatically start the next phase |
| `notify` / `notify_sound` | `true` / `false` | Desktop notification (`notify-send`) / Qt beep |
| `width` / `opacity` | `520` / `0.42` | Card width & glass background opacity |
| `locked` | `false` | Lock position (also toggleable via padlock icon) |
