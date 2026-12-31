# Sholat HUD

Daily prayer schedule, Hijri date, and live countdown widget with **automatic nearest-location detection** (`ipwho.is` → Aladhan API), bilingual **English (`en`) / Bahasa Indonesia (`id`)** support, **header drag-to-move**, and a **padlock lock/unlock toggle**.

## OS Downloads ([Releases](https://github.com/LathifNurHidayat/wayland-widgets/releases))

| OS / Desktop | Package | Source |
| --- | --- | --- |
| **Windows 10/11** | `sholat-hud-windows-x86_64.exe` | [`platforms/qt/sholat_hud_qt.py`](../../platforms/qt/sholat_hud_qt.py) |
| **Linux X11 / GNOME / KDE** | `sholat-hud-linux-qt-x86_64.tar.gz` | [`platforms/qt/sholat_hud_qt.py`](../../platforms/qt/sholat_hud_qt.py) |
| **Linux Wayland** (`niri`, `Hyprland`, `Sway`) | `sholat-hud-wayland.tar.gz` | [`widgets/sholat-hud/`](.) |

<p align="center">
  <img src="../../assets/sholat-hud-demo.gif" alt="Sholat HUD animated demo showing countdown and prayer highlight" width="560" />
</p>

## Auto Location & Calculation Methods

Leave `"city": ""` and `"method": "auto"` (default) to automatically detect your nearest city & coordinates via HTTPS IP geolocation (`ipwho.is`, no API key required). The calculation method automatically matches your country:

| Country | Auto Method | Label |
| --- | --- | --- |
| Indonesia (`ID`) | `20` (Kementerian Agama RI) | `KEMENAG` |
| Malaysia (`MY`) | `17` (JAKIM) | `JAKIM` |
| Singapore (`SG`) | `11` (MUIS) | `MUIS` |
| Saudi Arabia (`SA`) | `4` (Umm al-Qura) | `MAKKAH` |
| Turkey (`TR`) | `13` (Diyanet) | `DIYANET` |
| USA / Canada (`US` / `CA`) | `2` (ISNA) | `ISNA` |
| Others | `3` (Muslim World League) | `MWL` |

> If you use a **VPN** or want exact coordinates, set `"city"` & `"country"` (or `"latitude"` & `"longitude"`) in `config.json`, or pass `--city Bandung`.

## Autostart & Toggle

**niri** (`~/.config/niri/config.kdl`):
```kdl
spawn-sh-at-startup "/path/to/wayland-widgets/widgets/sholat-hud/run.sh"
binds {
    Mod+Shift+S { spawn-sh "/path/to/wayland-widgets/widgets/sholat-hud/toggle.sh"; }
}
```

## Configuration (`~/.config/sholat-hud/config.json`)

| Key | Default | Description |
| --- | --- | --- |
| `language` | `"en"` | `"en"` or `"id"` |
| `city` / `country` | `""` / `""` | Empty = auto-detect nearest location |
| `latitude` / `longitude` | `null` / `null` | Optional exact coordinate override |
| `method` | `"auto"` | `"auto"` or Aladhan method ID (e.g. `20` Kemenag RI) |
| `notify` / `notify_before_minutes` | `true` / `5` | Notify before & at prayer time |
| `notify_sound` | `false` | Optional beep on Qt edition |
| `width` / `opacity` | `560` / `0.42` | Card width & glass background opacity |
| `locked` | `false` | Lock position (toggleable via padlock icon) |
