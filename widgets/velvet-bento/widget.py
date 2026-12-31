#!/usr/bin/env python3
"""Velvet Bento — Portable GTK3 + GtkLayerShell + PyCairo widget for Wayland compositors."""

import argparse
import calendar
import getpass
import json
import math
import os
import shutil
import signal
import socket
import subprocess
import threading
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, GtkLayerShell  # noqa: E402

CONFIG_PATH = Path.home() / ".config" / "velvet-bento" / "config.json"
PID_FILE = Path.home() / ".cache" / "velvet-bento.pid"

DEFAULT_CONFIG = {
    "language": "en",
    "greeting_name": "",
    "anchor": "top-left",
    "margin_top": 72,
    "margin_left": 42,
    "margin_right": 42,
    "margin_bottom": 42,
    "width": 648,
    "opacity": 0.42,
    "weather_city": "",
    "clawd_fps_ms": 220,
    "show_weather": True,
    "show_calendar": True,
    "show_media": True,
    "show_clawd": True,
    "locked": False,
}

I18N = {
    "en": {
        "morning": "Good Morning",
        "afternoon": "Good Afternoon",
        "evening": "Good Evening",
        "night": "Good Night",
        "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "months": [
            "", "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December",
        ],
        "day_headers": ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"],
        "week_prefix": "Wk",
        "loading_weather": "LOADING WEATHER...",
        "connecting": "Connecting...",
        "weather_offline": "WEATHER OFFLINE",
        "humidity": "Humidity",
        "feels_like": "Feels like",
        "system_status": "SYSTEM STATUS",
        "uptime_prefix": "Up",
        "media_idle_eyebrow": "MEDIA",
        "media_playing": "NOW PLAYING",
        "media_paused": "PAUSED",
        "media_none": "No media playing",
        "media_hint": "Play audio in a browser or media player",
        "ram_tip": "RAM",
        "disk_free": "Disk free",
        "clawd_title": "claude-code — sysinfo",
        "clawd_hint": "click: next pose",
        "lock_tip": "Lock position",
        "unlock_tip": "Unlock to drag header",
        "think_words": ["Thinking...", "Brewing...", "Crafting...", "Analyzing..."],
        "offline": "Offline",
        "not_charging": "AC · Not charging",
        "weather_map": {},
    },
    "id": {
        "morning": "Selamat Pagi",
        "afternoon": "Selamat Siang",
        "evening": "Selamat Sore",
        "night": "Selamat Malam",
        "days": ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"],
        "months": [
            "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
            "Juli", "Agustus", "September", "Oktober", "November", "Desember",
        ],
        "day_headers": ["Sn", "Sl", "Rb", "Km", "Jm", "Sb", "Mg"],
        "week_prefix": "Mgg",
        "loading_weather": "MEMUAT CUACA...",
        "connecting": "Menghubungkan...",
        "weather_offline": "CUACA OFFLINE",
        "humidity": "Lembap",
        "feels_like": "Terasa",
        "system_status": "STATUS SISTEM",
        "uptime_prefix": "Aktif",
        "media_idle_eyebrow": "MEDIA",
        "media_playing": "SEDANG DIPUTAR",
        "media_paused": "DIJEDA",
        "media_none": "Tidak ada media",
        "media_hint": "Putar musik di browser atau player",
        "ram_tip": "RAM",
        "disk_free": "Disk bebas",
        "clawd_title": "claude-code — sysinfo",
        "clawd_hint": "klik: ganti pose",
        "lock_tip": "Kunci posisi",
        "unlock_tip": "Buka kunci untuk geser header",
        "think_words": ["Thinking...", "Brewing...", "Crafting...", "Analyzing..."],
        "offline": "Offline",
        "not_charging": "AC · Tidak mengisi",
        "weather_map": {
            "Clear": "Cerah",
            "Sunny": "Cerah",
            "Partly cloudy": "Berawan Sebagian",
            "Partly Cloudy": "Berawan Sebagian",
            "Cloudy": "Berawan",
            "Overcast": "Mendung",
            "Mist": "Berkabut",
            "Fog": "Kabut",
            "Patchy rain possible": "Potensi Hujan",
            "Patchy rain nearby": "Hujan Ringan",
            "Light rain": "Hujan Ringan",
            "Light drizzle": "Gerimis Ringan",
            "Light rain shower": "Gerimis Ringan",
            "Moderate rain": "Hujan Sedang",
            "Heavy rain": "Hujan Lebat",
            "Thundery outbreaks possible": "Potensi Petir",
            "Patchy light rain with thunder": "Hujan Petir",
            "Moderate or heavy rain with thunder": "Hujan Petir",
        },
    },
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        user_cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(user_cfg, dict):
            cfg.update(user_cfg)
    if cfg["language"] not in I18N:
        cfg["language"] = "en"
    cfg["opacity"] = max(0.05, min(1.0, float(cfg["opacity"])))
    cfg["clawd_fps_ms"] = max(80, min(1000, int(cfg["clawd_fps_ms"])))
    cfg["locked"] = bool(cfg.get("locked", False))
    return cfg


def save_config(cfg):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def build_css(opacity):
    return f"""
window {{
    background-color: transparent;
}}

.bento-card {{
    background-color: rgba(22, 19, 34, {opacity:.2f});
    border: 1px solid rgba(196, 181, 253, 0.22);
    border-radius: 20px;
    padding: 20px 24px;
}}

.bento-card-tight {{
    background-color: rgba(22, 19, 34, {opacity:.2f});
    border: 1px solid rgba(196, 181, 253, 0.22);
    border-radius: 20px;
    padding: 16px 20px;
}}

.greeting {{
    font-family: "Inter", sans-serif;
    font-size: 13.5px;
    font-weight: 500;
    color: #c4b5fd;
    letter-spacing: 0.3px;
}}

.clock-hm {{
    font-family: "Inter", sans-serif;
    font-size: 64px;
    font-weight: 300;
    color: #ece9f8;
}}

.clock-sec {{
    font-family: "JetBrains Mono", monospace;
    font-size: 19px;
    font-weight: 400;
    color: rgba(148, 143, 168, 0.85);
    margin-bottom: 10px;
}}

.date-lbl {{
    font-family: "Inter", sans-serif;
    font-size: 13px;
    font-weight: 400;
    color: #a7a2bb;
}}

.hero-divider {{
    background-color: rgba(196, 181, 253, 0.16);
    min-width: 1px;
    margin: 6px 18px;
}}

.card-eyebrow {{
    font-family: "JetBrains Mono", "Inter", monospace;
    font-size: 10px;
    font-weight: 700;
    color: #948fa8;
    letter-spacing: 0.9px;
}}

.card-eyebrow-accent {{
    font-family: "JetBrains Mono", "Inter", monospace;
    font-size: 10px;
    font-weight: 700;
    color: #c4b5fd;
    letter-spacing: 0.9px;
}}

.card-meta-peach {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10px;
    font-weight: 600;
    color: #f5a97f;
}}

.card-meta-muted {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10px;
    font-weight: 500;
    color: #948fa8;
}}

.weather-temp {{
    font-family: "Inter", sans-serif;
    font-size: 38px;
    font-weight: 700;
    color: #f5a97f;
}}

.weather-desc {{
    font-family: "Inter", sans-serif;
    font-size: 12.5px;
    font-weight: 500;
    color: #ece9f8;
}}

.weather-sub {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10px;
    color: #94e2d5;
}}

.cal-header {{
    font-family: "Inter", sans-serif;
    font-size: 10.5px;
    font-weight: 700;
    color: #948fa8;
}}

.cal-day {{
    font-family: "JetBrains Mono", monospace;
    font-size: 11px;
    font-weight: 500;
    color: #ece9f8;
    padding: 3px 0;
}}

.cal-sun {{
    color: #f5a97f;
}}

.cal-today {{
    background-image: linear-gradient(135deg, #c4b5fd, #f5a97f);
    border-radius: 8px;
    color: #13111c;
    font-weight: 700;
}}

.media-eyebrow {{
    font-family: "JetBrains Mono", monospace;
    font-size: 9.5px;
    font-weight: 700;
    color: #94e2d5;
    letter-spacing: 0.9px;
}}

.media-title {{
    font-family: "Inter", sans-serif;
    font-size: 15px;
    font-weight: 700;
    color: #ece9f8;
}}

.media-artist {{
    font-family: "Inter", sans-serif;
    font-size: 11.5px;
    font-weight: 400;
    color: #a7a2bb;
}}

.media-time {{
    font-family: "JetBrains Mono", monospace;
    font-size: 9.5px;
    color: #948fa8;
}}

.media-btn {{
    background: rgba(49, 44, 70, 0.58);
    background-image: none;
    border: 1px solid rgba(196, 181, 253, 0.16);
    border-radius: 999px;
    color: #ece9f8;
    min-width: 36px;
    min-height: 36px;
    padding: 0;
    font-family: "Maple Mono NF", "JetBrains Mono", sans-serif;
    font-size: 14px;
    box-shadow: none;
}}

.media-btn:hover {{
    background: rgba(66, 58, 96, 0.85);
    border-color: rgba(196, 181, 253, 0.45);
}}

.media-btn:disabled {{
    opacity: 0.38;
}}

.media-btn-play {{
    background: #c4b5fd;
    background-image: none;
    border: none;
    color: #13111c;
    min-width: 40px;
    min-height: 40px;
    font-size: 16px;
}}

.media-btn-play:hover {{
    background: #f5a97f;
}}

progressbar trough {{
    background-color: rgba(49, 44, 70, 0.82);
    border-radius: 999px;
    min-height: 5px;
    border: none;
}}

progressbar progress {{
    background-image: linear-gradient(90deg, #c4b5fd, #f5a97f);
    border-radius: 999px;
    min-height: 5px;
    border: none;
}}

.term-card {{
    background-color: rgba(22, 19, 34, {opacity:.2f});
    border: 1px solid rgba(196, 181, 253, 0.22);
    border-radius: 20px;
    padding: 0;
}}

.term-header {{
    padding: 10px 18px 8px 18px;
    border-bottom: 1px solid rgba(196, 181, 253, 0.14);
}}

.term-dot {{
    border-radius: 999px;
    min-width: 9px;
    min-height: 9px;
}}

.term-dot-r {{ background-color: #f38ba8; }}
.term-dot-y {{ background-color: #f5a97f; }}
.term-dot-g {{ background-color: #94e2d5; }}

.term-title {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #a7a2bb;
}}

.term-badge {{
    font-family: "JetBrains Mono", monospace;
    font-size: 9px;
    font-weight: 700;
    color: #c4b5fd;
    background-color: rgba(196, 181, 253, 0.14);
    border: 1px solid rgba(196, 181, 253, 0.28);
    border-radius: 999px;
    padding: 1px 8px;
    letter-spacing: 0.6px;
}}

.lock-btn {{
    background: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 7px;
    min-width: 22px;
    min-height: 20px;
    padding: 2px;
    box-shadow: none;
}}

.lock-btn:hover {{
    background-color: rgba(196, 181, 253, 0.14);
    border-color: rgba(196, 181, 253, 0.32);
}}
""".encode("utf-8")


def replace_previous_instance():
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    if PID_FILE.exists():
        raw = PID_FILE.read_text(encoding="utf-8").strip()
        if raw.isdigit():
            old_pid = int(raw)
            if old_pid != os.getpid():
                try:
                    os.kill(old_pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")


def read_cpu_times():
    with open("/proc/stat", "r", encoding="utf-8") as f:
        parts = f.readline().split()[1:]
    nums = [int(x) for x in parts[:8]]
    return nums[3] + nums[4], sum(nums)


def read_memory_ratio():
    info = {}
    with open("/proc/meminfo", "r", encoding="utf-8") as f:
        for line in f:
            key, val = line.split(":", 1)
            info[key] = int(val.strip().split()[0])
    total_kb = info["MemTotal"]
    avail_kb = info["MemAvailable"]
    used_gb = (total_kb - avail_kb) / (1024 * 1024)
    total_gb = total_kb / (1024 * 1024)
    return (total_kb - avail_kb) / total_kb, used_gb, total_gb


def read_disk_ratio():
    usage = shutil.disk_usage("/")
    return usage.used / usage.total, usage.free / (1024 ** 3)


def find_battery_dir():
    ps_dir = Path("/sys/class/power_supply")
    if ps_dir.exists():
        for entry in sorted(ps_dir.glob("BAT*")):
            if (entry / "capacity").exists():
                return entry
    return None


def read_battery_pct():
    bat_dir = find_battery_dir()
    if bat_dir is not None:
        return int((bat_dir / "capacity").read_text(encoding="utf-8").strip())
    return None


def read_cpu_temp():
    thermal = Path("/sys/class/thermal")
    preferred = ("x86_pkg_temp", "k10temp", "coretemp", "TCPU")
    if thermal.exists():
        zones = sorted(thermal.glob("thermal_zone*"))
        for target in preferred:
            for z in zones:
                t_file = z / "type"
                v_file = z / "temp"
                if t_file.exists() and v_file.exists():
                    if t_file.read_text(encoding="utf-8").strip() == target:
                        return int(v_file.read_text(encoding="utf-8").strip()) // 1000
    return None


def read_uptime(lang):
    secs = int(float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0]))
    hours, rem = divmod(secs, 3600)
    mins = rem // 60
    h_unit = "j" if lang == "id" else "h"
    return f"{hours}{h_unit} {mins}m" if hours > 0 else f"{mins}m"


def read_os_name():
    path = Path("/etc/os-release")
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"').split(" (", 1)[0]
    return "Linux"


def read_wm_name():
    if os.environ.get("NIRI_SOCKET"):
        return _cmd_first_line(["niri", "--version"]) or "niri"
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return "Hyprland"
    if os.environ.get("SWAYSOCK"):
        return _cmd_first_line(["sway", "--version"]) or "Sway"
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").strip()
    return desktop or "Wayland"


def _cmd_first_line(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=1.5, check=False)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def read_network_info(tr):
    ssid = None
    ip_addr = None
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "TYPE,NAME", "connection", "show", "--active"],
            capture_output=True, text=True, timeout=1.5, check=False,
        )
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                if line.startswith("802-11-wireless:") or line.startswith("802-3-ethernet:"):
                    ssid = line.split(":", 1)[1].strip()
                    break
    except (OSError, subprocess.SubprocessError):
        pass

    try:
        res = subprocess.run(
            ["ip", "-4", "-brief", "addr", "show", "scope", "global"],
            capture_output=True, text=True, timeout=1.5, check=False,
        )
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 3 and parts[1] == "UP":
                    ip_addr = parts[2].split("/", 1)[0]
                    break
    except (OSError, subprocess.SubprocessError):
        pass

    return ssid or tr["offline"], ip_addr or "—"


def read_power_label(tr):
    bat_dir = find_battery_dir()
    if bat_dir is None:
        return "AC"
    status = (bat_dir / "status").read_text(encoding="utf-8").strip() if (bat_dir / "status").exists() else "Unknown"
    watts = None
    if (bat_dir / "power_now").exists():
        watts = int((bat_dir / "power_now").read_text(encoding="utf-8").strip()) / 1_000_000
    elif (bat_dir / "current_now").exists() and (bat_dir / "voltage_now").exists():
        cur = int((bat_dir / "current_now").read_text(encoding="utf-8").strip())
        vol = int((bat_dir / "voltage_now").read_text(encoding="utf-8").strip())
        watts = (cur * vol) / 1_000_000_000_000
    if watts is not None and watts > 0.1:
        return f"{status} · {watts:.1f}W"
    if status == "Not charging":
        return tr["not_charging"]
    return status


def fmt_duration(seconds):
    if seconds is None or seconds < 0:
        return "0:00"
    total = int(seconds)
    mins, secs = divmod(total, 60)
    hrs, mins = divmod(mins, 60)
    return f"{hrs}:{mins:02d}:{secs:02d}" if hrs > 0 else f"{mins}:{secs:02d}"


def run_playerctl(args):
    try:
        res = subprocess.run(["playerctl"] + args, capture_output=True, text=True, timeout=1.5, check=False)
        return res.stdout.strip() if res.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def round_rect_path(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


class RingGaugesCanvas(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.set_size_request(280, 178)
        self.items = [
            ("CPU", 0.0, "—", (196, 181, 253)),
            ("RAM", 0.0, "—", (148, 226, 213)),
            ("DISK", 0.0, "—", (245, 169, 127)),
            ("BAT", 0.0, "—", (186, 210, 255)),
        ]
        self.connect("draw", self._on_draw)

    def update_values(self, items):
        self.items = items
        self.queue_draw()

    def _on_draw(self, widget, ctx):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        col_w, row_h = width / 2.0, height / 2.0
        radius = min(col_w, row_h) * 0.34

        for idx, (label, frac, pct_text, rgb) in enumerate(self.items):
            cx = (idx % 2) * col_w + col_w / 2.0
            cy = (idx // 2) * row_h + row_h * 0.44

            ctx.new_path()
            ctx.set_line_width(6.0)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_source_rgba(49 / 255, 44 / 255, 70 / 255, 0.80)
            ctx.arc(cx, cy, radius, 0, 2 * math.pi)
            ctx.stroke()

            clamped = max(0.0, min(1.0, frac))
            if clamped > 0.0:
                ctx.new_path()
                ctx.set_source_rgba(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 0.98)
                ctx.arc(cx, cy, radius, -math.pi / 2, -math.pi / 2 + 2 * math.pi * clamped)
                ctx.stroke()

            ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(12.5)
            ext = ctx.text_extents(pct_text)
            ctx.set_source_rgba(236 / 255, 233 / 255, 248 / 255, 1.0)
            ctx.move_to(cx - ext.width / 2 - ext.x_bearing, cy + ext.height / 2)
            ctx.show_text(pct_text)

            ctx.set_font_size(9.5)
            ext_l = ctx.text_extents(label)
            ctx.set_source_rgba(148 / 255, 143 / 255, 168 / 255, 0.95)
            ctx.move_to(cx - ext_l.width / 2 - ext_l.x_bearing, cy + radius + 16)
            ctx.show_text(label)


class AlbumArtBadge(Gtk.DrawingArea):
    def __init__(self, size=68):
        super().__init__()
        self.art_size = size
        self.pixbuf = None
        self.set_size_request(size, size)
        self.connect("draw", self._on_draw)

    def set_art_url(self, art_url):
        self.pixbuf = None
        if art_url and art_url.startswith("file://"):
            path = urllib.parse.unquote(art_url[7:])
            if os.path.exists(path):
                try:
                    self.pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                        path, self.art_size, self.art_size, True
                    )
                except GLib.Error:
                    self.pixbuf = None
        self.queue_draw()

    def _on_draw(self, _widget, ctx):
        s = self.art_size
        round_rect_path(ctx, 0, 0, s, s, 12)
        if self.pixbuf is not None:
            ctx.clip()
            pw, ph = self.pixbuf.get_width(), self.pixbuf.get_height()
            Gdk.cairo_set_source_pixbuf(ctx, self.pixbuf, (s - pw) / 2, (s - ph) / 2)
            ctx.paint()
            return

        grad = cairo.LinearGradient(0, 0, s, s)
        grad.add_color_stop_rgb(0, 196 / 255, 181 / 255, 253 / 255)
        grad.add_color_stop_rgb(1, 245 / 255, 169 / 255, 127 / 255)
        ctx.set_source(grad)
        ctx.fill()

        ctx.set_source_rgba(19 / 255, 17 / 255, 28 / 255, 0.88)
        cx, cy = s / 2.0, s / 2.0
        for dx, dy in ((-9, 9), (8, 6)):
            ctx.save()
            ctx.translate(cx + dx, cy + dy)
            ctx.rotate(-0.3)
            ctx.scale(6.2, 4.6)
            ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
            ctx.restore()
            ctx.fill()
        ctx.set_line_width(3.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx - 4, cy + 8)
        ctx.line_to(cx - 4, cy - 11)
        ctx.line_to(cx + 13, cy - 14)
        ctx.line_to(cx + 13, cy + 5)
        ctx.stroke()


class ClawdTerminalCanvas(Gtk.DrawingArea):
    MODES = ["WALK", "THINK", "WAVE", "SLEEP"]
    SWATCHES = [
        (49, 44, 70),
        (196, 181, 253),
        (245, 169, 127),
        (148, 226, 213),
        (249, 226, 175),
        (243, 139, 168),
    ]

    def __init__(self, tr, fps_ms, demo, on_mode_change):
        super().__init__()
        self.set_size_request(608, 172)
        self.tr = tr
        self.demo = demo
        self.on_mode_change = on_mode_change
        self.tick = 0
        self.mode_idx = 0
        self.pos_x = 0.5
        self.vel_x = 0.025
        self.auto_ticks = 0

        if demo:
            self.user_host = "user@wayland"
            self.os_name = "Linux Desktop"
            self.wm_ver = "niri 26.04"
            self.kernel = "6.18.x-generic"
            self.shell_name = "zsh"
            self.ssid = "HomeWiFi-5G"
            self.ip_addr = "192.168.1.42"
            self.power_label = "AC · Not charging"
        else:
            self.user_host = f"{getpass.getuser()}@{socket.gethostname()}"
            self.os_name = read_os_name()
            self.wm_ver = read_wm_name()
            self.kernel = os.uname().release
            self.shell_name = os.path.basename(os.environ.get("SHELL", "")) or "sh"
            self.ssid = tr["offline"]
            self.ip_addr = "—"
            self.power_label = "—"
            self.refresh_dynamic_info()
            GLib.timeout_add_seconds(10, self.refresh_dynamic_info)

        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("button-press-event", self._on_click)
        self.connect("draw", self._on_draw)
        GLib.timeout_add(fps_ms, self._on_tick)

    @property
    def mode(self):
        return self.MODES[self.mode_idx]

    def _on_click(self, _widget, _event):
        self.mode_idx = (self.mode_idx + 1) % len(self.MODES)
        self.auto_ticks = 0
        self.on_mode_change(self.mode)
        self.queue_draw()
        return True

    def refresh_dynamic_info(self):
        self.ssid, self.ip_addr = read_network_info(self.tr)
        self.power_label = read_power_label(self.tr)
        self.queue_draw()
        return True

    def _on_tick(self):
        self.tick += 1
        self.auto_ticks += 1

        if self.mode == "WALK":
            self.pos_x += self.vel_x
            if self.pos_x >= 0.88:
                self.pos_x = 0.88
                self.vel_x = -abs(self.vel_x)
            elif self.pos_x <= 0.12:
                self.pos_x = 0.12
                self.vel_x = abs(self.vel_x)

        if self.auto_ticks >= 72:
            self.auto_ticks = 0
            self.mode_idx = (self.mode_idx + 1) % len(self.MODES)
            self.on_mode_change(self.mode)

        w, h = self.get_allocated_width(), self.get_allocated_height()
        self.queue_draw_area(0, 0, 212, h)
        self.queue_draw_area(0, max(0, h - 28), w, 28)
        return True

    def _draw_clawd(self, ctx, cx, floor_y):
        px = 7
        mode, t = self.mode, self.tick
        bob = 0
        if mode == "WALK":
            bob = -1 if (t % 2 == 0) else 0
        elif mode == "WAVE":
            bob = -2 if (t % 4 in (1, 2)) else 0
        elif mode == "THINK":
            bob = -1 if (t % 6 in (2, 3)) else 0
        elif mode == "SLEEP":
            bob = 1 if (t % 10 >= 5) else 0

        ctx.new_path()
        ctx.save()
        ctx.translate(cx, floor_y + 2)
        ctx.scale(34 if bob >= 0 else 28, 4.5)
        ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(10 / 255, 8 / 255, 18 / 255, 0.55)
        ctx.fill()

        ox = int(cx - (11 * px) / 2)
        oy = int(floor_y - 8 * px + bob * 3)
        body = (224 / 255, 122 / 255, 95 / 255, 1.0)
        hi = (245 / 255, 169 / 255, 127 / 255, 1.0)
        sh = (190 / 255, 95 / 255, 76 / 255, 1.0)
        eye = (19 / 255, 17 / 255, 28 / 255, 1.0)

        def draw_px(gx, gy, col=body, rw=1, rh=1):
            ctx.set_source_rgba(*col)
            ctx.rectangle(ox + gx * px, oy + gy * px, rw * px, rh * px)
            ctx.fill()

        draw_px(1, 0, hi, 9, 1)
        draw_px(1, 1, body, 9, 4)
        draw_px(1, 5, sh, 9, 1)

        if mode == "WAVE":
            ly = 1 if (t % 4 in (1, 2)) else 2
            ry = 2 if (t % 4 in (1, 2)) else 1
            draw_px(0, ly, body, 1, 2)
            draw_px(10, ry, body, 1, 2)
        else:
            draw_px(0, 2, body, 1, 2)
            draw_px(10, 2, body, 1, 2)

        if mode == "WALK" and (t % 4 in (0, 1)):
            draw_px(2, 6, sh, 1, 2); draw_px(4, 6, sh, 1, 1)
            draw_px(6, 6, sh, 1, 2); draw_px(8, 6, sh, 1, 1)
        elif mode == "WALK":
            draw_px(2, 6, sh, 1, 1); draw_px(4, 6, sh, 1, 2)
            draw_px(6, 6, sh, 1, 1); draw_px(8, 6, sh, 1, 2)
        else:
            draw_px(2, 6, sh, 1, 2); draw_px(4, 6, sh, 1, 2)
            draw_px(6, 6, sh, 1, 2); draw_px(8, 6, sh, 1, 2)

        blink = (mode != "SLEEP") and (t % 22 == 0)
        if mode == "SLEEP" or blink:
            ctx.set_source_rgba(*eye)
            ctx.rectangle(ox + 3 * px, oy + 2.6 * px, px, 2.5)
            ctx.rectangle(ox + 7 * px, oy + 2.6 * px, px, 2.5)
            ctx.fill()
        else:
            draw_px(3, 2, eye, 1, 2)
            draw_px(7, 2, eye, 1, 2)

        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        if mode == "THINK":
            word = self.tr["think_words"][(t // 16) % len(self.tr["think_words"])]
            ctx.set_font_size(10.5)
            ext = ctx.text_extents(word)
            total_w = 14 + ext.width
            sx = cx - total_w / 2
            # Vector rotating 6-ray star (no font-glyph fallback needed on any distro)
            angle = t * 0.52
            ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.98)
            ctx.set_line_width(1.6)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for k in range(6):
                a_rad = angle + k * (math.pi / 3.0)
                ctx.new_path()
                ctx.move_to(sx + 4 + math.cos(a_rad) * 1.4, oy - 20 + math.sin(a_rad) * 1.4)
                ctx.line_to(sx + 4 + math.cos(a_rad) * 5.0, oy - 20 + math.sin(a_rad) * 5.0)
                ctx.stroke()
            ctx.move_to(sx + 14 - ext.x_bearing, oy - 16)
            ctx.show_text(word)
        elif mode == "SLEEP":
            off = (t % 10) * 1.6
            ctx.set_font_size(10)
            ctx.set_source_rgba(148 / 255, 143 / 255, 168 / 255, max(0.25, 1.0 - (t % 10) * 0.08))
            ctx.move_to(cx + 22, oy - 8 - off)
            ctx.show_text("z")
            ctx.set_font_size(12.5)
            ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, max(0.2, 0.9 - (t % 10) * 0.08))
            ctx.move_to(cx + 32, oy - 20 - off)
            ctx.show_text("Z")
        elif mode == "WAVE":
            ctx.set_font_size(10.5)
            txt = "hi!"
            ext = ctx.text_extents(txt)
            ctx.set_source_rgba(148 / 255, 226 / 255, 213 / 255, 0.95)
            ctx.move_to(cx - ext.width / 2 - ext.x_bearing, oy - 14)
            ctx.show_text(txt)

    def _on_draw(self, widget, ctx):
        w, h = widget.get_allocated_width(), widget.get_allocated_height()
        stage_l, stage_r, floor_y = 18, 198, h - 42

        ctx.new_path()
        ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.22)
        ctx.set_line_width(1.0)
        ctx.move_to(stage_l, floor_y + 4)
        ctx.line_to(stage_r, floor_y + 4)
        ctx.stroke()

        cx = stage_l + 38 + (stage_r - stage_l - 76) * self.pos_x
        self._draw_clawd(ctx, cx, floor_y)

        ctx.new_path()
        ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.14)
        ctx.move_to(stage_r + 16, 16)
        ctx.line_to(stage_r + 16, h - 38)
        ctx.stroke()

        rx = stage_r + 34
        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(11.5)
        ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 1.0)
        ctx.move_to(rx, 28)
        ctx.show_text(self.user_host)

        ext_u = ctx.text_extents(self.user_host)
        ctx.new_path()
        ctx.set_source_rgba(245 / 255, 169 / 255, 127 / 255, 0.55)
        ctx.set_line_width(1.0)
        ctx.move_to(rx, 33)
        ctx.line_to(rx + ext_u.width, 33)
        ctx.stroke()

        rows = [
            ("OS", self.os_name),
            ("WM", self.wm_ver),
            ("Kernel", self.kernel),
            ("Shell", self.shell_name),
            ("WiFi", self.ssid),
            ("IP", self.ip_addr),
            ("Power", self.power_label),
        ]
        y = 50
        for key, val in rows:
            ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(10)
            ctx.set_source_rgba(148 / 255, 226 / 255, 213 / 255, 0.95)
            ctx.move_to(rx, y)
            ctx.show_text(f"{key:<7}")

            ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_source_rgba(236 / 255, 233 / 255, 248 / 255, 0.94)
            ctx.move_to(rx + 58, y)
            ctx.show_text(val if len(val) <= 33 else val[:32] + "…")
            y += 15

        sx = w - 148
        for i, rgb in enumerate(self.SWATCHES):
            round_rect_path(ctx, sx + i * 21, 18, 15, 9, 3)
            ctx.set_source_rgba(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 0.95)
            ctx.fill()

        ctx.new_path()
        ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.12)
        ctx.move_to(16, h - 28)
        ctx.line_to(w - 16, h - 28)
        ctx.stroke()

        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(10)
        ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.95)
        ctx.move_to(18, h - 10)
        ctx.show_text("> ")

        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_source_rgba(236 / 255, 233 / 255, 248 / 255, 0.85)
        cmd = "fastfetch --clawd"
        ctx.move_to(32, h - 10)
        ctx.show_text(cmd)

        if (self.tick // 3) % 2 == 0:
            ext_c = ctx.text_extents(cmd)
            ctx.set_source_rgba(245 / 255, 169 / 255, 127 / 255, 0.95)
            ctx.rectangle(36 + ext_c.x_advance, h - 20, 6.5, 12)
            ctx.fill()

        hint = self.tr["clawd_hint"]
        ctx.set_font_size(9.5)
        ext_h = ctx.text_extents(hint)
        ctx.set_source_rgba(148 / 255, 143 / 255, 168 / 255, 0.72)
        ctx.move_to(w - 18 - ext_h.width - ext_h.x_bearing, h - 10)
        ctx.show_text(hint)


class LockIcon(Gtk.DrawingArea):
    """Crisp vector padlock icon (no font-glyph dependency on any distro)."""

    def __init__(self, locked=False, size=14):
        super().__init__()
        self.locked = locked
        self.set_size_request(size, size)
        self.connect("draw", self._on_draw)

    def set_locked(self, locked):
        self.locked = locked
        self.queue_draw()

    def _on_draw(self, _widget, ctx):
        col = (196 / 255, 181 / 255, 253 / 255, 0.96) if self.locked else (148 / 255, 143 / 255, 168 / 255, 0.78)
        ctx.set_source_rgba(*col)
        ctx.set_line_width(1.4)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.new_path()
        if self.locked:
            ctx.arc(7, 5.2, 2.7, math.pi, 0)
            ctx.line_to(9.7, 7.2)
            ctx.move_to(4.3, 5.2)
            ctx.line_to(4.3, 7.2)
        else:
            ctx.arc(7, 4.4, 2.7, math.pi, 0)
            ctx.move_to(4.3, 4.4)
            ctx.line_to(4.3, 7.2)
        ctx.stroke()
        round_rect_path(ctx, 3.0, 6.8, 8.0, 5.8, 1.5)
        if self.locked:
            ctx.fill()
        else:
            ctx.stroke()


class VelvetBentoWidget(Gtk.Window):
    def __init__(self, cfg, demo=False):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.cfg = cfg
        self.demo = demo
        self.tr = I18N[cfg["language"]]
        self._dragging = False
        self._grab_x = 0.0
        self._grab_y = 0.0
        self._margin_left = int(cfg["margin_left"])
        self._margin_top = int(cfg["margin_top"])
        self._drag_widgets = []

        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.set_app_paintable(True)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.BOTTOM)
        GtkLayerShell.set_namespace(self, "velvet-bento-widget")
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)
        GtkLayerShell.set_exclusive_zone(self, -1)

        anchor = cfg["anchor"]
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, "top" in anchor)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, "bottom" in anchor)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, "left" in anchor)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, "right" in anchor)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, int(cfg["margin_top"]))
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.BOTTOM, int(cfg["margin_bottom"]))
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, int(cfg["margin_left"]))
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, int(cfg["margin_right"]))

        provider = Gtk.CssProvider()
        provider.load_from_data(build_css(cfg["opacity"]))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self._prev_idle, self._prev_total = read_cpu_times()
        self._cal_day_key = None
        self._last_art_url = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_size_request(int(cfg["width"]), -1)
        self.add(root)

        root.pack_start(self._build_hero_card(), False, False, 0)

        if cfg["show_calendar"]:
            mid_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            mid_row.set_homogeneous(True)
            mid_row.pack_start(self._build_gauges_card(), True, True, 0)
            mid_row.pack_start(self._build_calendar_card(), True, True, 0)
            root.pack_start(mid_row, False, False, 0)
        else:
            root.pack_start(self._build_gauges_card(), False, False, 0)

        if cfg["show_media"]:
            root.pack_start(self._build_media_card(), False, False, 0)

        if cfg["show_clawd"]:
            root.pack_start(self._build_terminal_card(), False, False, 0)

        self.update_clock()
        self.update_stats()
        if cfg["show_media"]:
            self.update_media()
            if not demo:
                GLib.timeout_add_seconds(2, self.update_media)
        if cfg["show_weather"]:
            if demo:
                self._set_weather("TOKYO, JP", "22°C", "Clear", f"{self.tr['humidity']} 54% · {self.tr['feels_like']} 21°C")
            else:
                self.refresh_weather_async()
                GLib.timeout_add_seconds(1800, self.refresh_weather_async)

        GLib.timeout_add_seconds(1, self.update_clock)
        GLib.timeout_add_seconds(3, self.update_stats)

    def _build_hero_card(self):
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        card.get_style_context().add_class("bento-card")

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        left.set_hexpand(True)

        # Draggable greeting header row + vector lock button
        hdr_ev = self._make_drag_handle()
        greet_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        self.greeting_lbl = Gtk.Label()
        self.greeting_lbl.get_style_context().add_class("greeting")
        self.greeting_lbl.set_xalign(0.0)
        greet_row.pack_start(self.greeting_lbl, True, True, 0)

        self.lock_icon = LockIcon(locked=self.cfg["locked"], size=14)
        self.lock_btn = Gtk.Button()
        self.lock_btn.get_style_context().add_class("lock-btn")
        self.lock_btn.set_focus_on_click(False)
        self.lock_btn.add(self.lock_icon)
        self.lock_btn.set_tooltip_text(self.tr["unlock_tip"] if self.cfg["locked"] else self.tr["lock_tip"])
        self.lock_btn.connect("clicked", self._on_toggle_lock)
        greet_row.pack_end(self.lock_btn, False, False, 0)
        hdr_ev.add(greet_row)

        clock_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.clock_hm_lbl = Gtk.Label()
        self.clock_hm_lbl.get_style_context().add_class("clock-hm")
        self.clock_sec_lbl = Gtk.Label()
        self.clock_sec_lbl.get_style_context().add_class("clock-sec")
        self.clock_sec_lbl.set_valign(Gtk.Align.END)
        clock_row.pack_start(self.clock_hm_lbl, False, False, 0)
        clock_row.pack_start(self.clock_sec_lbl, False, False, 0)

        self.date_lbl = Gtk.Label()
        self.date_lbl.get_style_context().add_class("date-lbl")
        self.date_lbl.set_xalign(0.0)

        left.pack_start(hdr_ev, False, False, 0)
        left.pack_start(clock_row, False, False, 0)
        left.pack_start(self.date_lbl, False, False, 0)
        card.pack_start(left, True, True, 0)

        if self.cfg["show_weather"]:
            div = Gtk.Box()
            div.get_style_context().add_class("hero-divider")
            right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            right.set_valign(Gtk.Align.CENTER)
            right.set_size_request(196, -1)

            self.weather_loc_lbl = Gtk.Label(label=self.tr["loading_weather"])
            self.weather_loc_lbl.get_style_context().add_class("card-eyebrow")
            self.weather_loc_lbl.set_xalign(0.0)
            self.weather_temp_lbl = Gtk.Label(label="--°C")
            self.weather_temp_lbl.get_style_context().add_class("weather-temp")
            self.weather_temp_lbl.set_xalign(0.0)
            self.weather_desc_lbl = Gtk.Label(label=self.tr["connecting"])
            self.weather_desc_lbl.get_style_context().add_class("weather-desc")
            self.weather_desc_lbl.set_xalign(0.0)
            self.weather_sub_lbl = Gtk.Label(label="")
            self.weather_sub_lbl.get_style_context().add_class("weather-sub")
            self.weather_sub_lbl.set_xalign(0.0)

            for w in (self.weather_loc_lbl, self.weather_temp_lbl, self.weather_desc_lbl, self.weather_sub_lbl):
                right.pack_start(w, False, False, 0)
            card.pack_start(div, False, False, 0)
            card.pack_start(right, False, False, 0)

        return card

    def _build_gauges_card(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.get_style_context().add_class("bento-card-tight")

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title = Gtk.Label(label=self.tr["system_status"])
        title.get_style_context().add_class("card-eyebrow")
        title.set_xalign(0.0)
        self.sys_meta_lbl = Gtk.Label(label="")
        self.sys_meta_lbl.get_style_context().add_class("card-meta-peach")
        self.sys_meta_lbl.set_xalign(1.0)
        hdr.pack_start(title, True, True, 0)
        hdr.pack_end(self.sys_meta_lbl, False, False, 0)

        self.gauges = RingGaugesCanvas()
        card.pack_start(hdr, False, False, 0)
        card.pack_start(self.gauges, True, True, 0)
        return card

    def _build_calendar_card(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.get_style_context().add_class("bento-card-tight")

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.cal_title_lbl = Gtk.Label()
        self.cal_title_lbl.get_style_context().add_class("card-eyebrow-accent")
        self.cal_title_lbl.set_xalign(0.0)
        self.cal_week_lbl = Gtk.Label()
        self.cal_week_lbl.get_style_context().add_class("card-meta-muted")
        self.cal_week_lbl.set_xalign(1.0)
        hdr.pack_start(self.cal_title_lbl, True, True, 0)
        hdr.pack_end(self.cal_week_lbl, False, False, 0)

        self.cal_grid = Gtk.Grid()
        self.cal_grid.set_column_homogeneous(True)
        self.cal_grid.set_row_homogeneous(True)
        self.cal_grid.set_row_spacing(3)
        self.cal_grid.set_column_spacing(2)

        card.pack_start(hdr, False, False, 0)
        card.pack_start(self.cal_grid, True, True, 0)
        return card

    def _build_media_card(self):
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        card.get_style_context().add_class("bento-card-tight")

        self.art_badge = AlbumArtBadge(size=68)
        self.art_badge.set_valign(Gtk.Align.CENTER)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        info.set_hexpand(True)
        info.set_valign(Gtk.Align.CENTER)

        self.media_eyebrow_lbl = Gtk.Label(label=self.tr["media_idle_eyebrow"])
        self.media_eyebrow_lbl.get_style_context().add_class("media-eyebrow")
        self.media_eyebrow_lbl.set_xalign(0.0)

        self.media_title_lbl = Gtk.Label(label=self.tr["media_none"])
        self.media_title_lbl.get_style_context().add_class("media-title")
        self.media_title_lbl.set_xalign(0.0)
        self.media_title_lbl.set_ellipsize(3)
        self.media_title_lbl.set_max_width_chars(34)

        self.media_artist_lbl = Gtk.Label(label=self.tr["media_hint"])
        self.media_artist_lbl.get_style_context().add_class("media-artist")
        self.media_artist_lbl.set_xalign(0.0)
        self.media_artist_lbl.set_ellipsize(3)
        self.media_artist_lbl.set_max_width_chars(36)

        prog_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        prog_row.set_margin_top(4)
        self.media_bar = Gtk.ProgressBar()
        self.media_bar.set_hexpand(True)
        self.media_bar.set_valign(Gtk.Align.CENTER)
        self.media_time_lbl = Gtk.Label(label="")
        self.media_time_lbl.get_style_context().add_class("media-time")
        prog_row.pack_start(self.media_bar, True, True, 0)
        prog_row.pack_end(self.media_time_lbl, False, False, 0)

        for w in (self.media_eyebrow_lbl, self.media_title_lbl, self.media_artist_lbl, prog_row):
            info.pack_start(w, False, False, 0)

        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btns.set_valign(Gtk.Align.CENTER)

        self.btn_prev = Gtk.Button(label="⏮")
        self.btn_prev.get_style_context().add_class("media-btn")
        self.btn_prev.set_focus_on_click(False)
        self.btn_prev.connect("clicked", lambda *_: self._media_action("previous"))

        self.btn_play = Gtk.Button(label="▶")
        self.btn_play.get_style_context().add_class("media-btn")
        self.btn_play.get_style_context().add_class("media-btn-play")
        self.btn_play.set_focus_on_click(False)
        self.btn_play.connect("clicked", lambda *_: self._media_action("play-pause"))

        self.btn_next = Gtk.Button(label="⏭")
        self.btn_next.get_style_context().add_class("media-btn")
        self.btn_next.set_focus_on_click(False)
        self.btn_next.connect("clicked", lambda *_: self._media_action("next"))

        for b in (self.btn_prev, self.btn_play, self.btn_next):
            btns.pack_start(b, False, False, 0)

        card.pack_start(self.art_badge, False, False, 0)
        card.pack_start(info, True, True, 0)
        card.pack_end(btns, False, False, 0)
        return card

    def _build_terminal_card(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        card.get_style_context().add_class("term-card")

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        hdr.get_style_context().add_class("term-header")

        for cls in ("term-dot-r", "term-dot-y", "term-dot-g"):
            dot = Gtk.Box()
            dot.get_style_context().add_class("term-dot")
            dot.get_style_context().add_class(cls)
            dot.set_valign(Gtk.Align.CENTER)
            hdr.pack_start(dot, False, False, 0)

        title = Gtk.Label(label=self.tr["clawd_title"])
        title.get_style_context().add_class("term-title")
        title.set_margin_start(8)
        hdr.pack_start(title, False, False, 0)

        self.term_badge_lbl = Gtk.Label(label="WALK")
        self.term_badge_lbl.get_style_context().add_class("term-badge")
        hdr.pack_end(self.term_badge_lbl, False, False, 0)

        self.clawd_canvas = ClawdTerminalCanvas(
            tr=self.tr,
            fps_ms=self.cfg["clawd_fps_ms"],
            demo=self.demo,
            on_mode_change=lambda mode: self.term_badge_lbl.set_text(mode),
        )
        hdr_ev = self._make_drag_handle()
        hdr_ev.add(hdr)
        card.pack_start(hdr_ev, False, False, 0)
        card.pack_start(self.clawd_canvas, False, False, 0)
        return card

    def _make_drag_handle(self):
        ev = Gtk.EventBox()
        ev.set_visible_window(False)
        ev.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        ev.connect("button-press-event", self._on_hdr_press)
        ev.connect("motion-notify-event", self._on_hdr_motion)
        ev.connect("button-release-event", self._on_hdr_release)
        ev.connect("realize", lambda w: self._update_cursor(w))
        self._drag_widgets.append(ev)
        return ev

    def _update_cursor(self, widget):
        gdk_win = widget.get_window()
        if gdk_win is None:
            return
        name = "default" if self.cfg["locked"] else "grab"
        gdk_win.set_cursor(Gdk.Cursor.new_from_name(widget.get_display(), name))

    def _on_toggle_lock(self, _btn):
        self.cfg["locked"] = not self.cfg["locked"]
        self.lock_icon.set_locked(self.cfg["locked"])
        self.lock_btn.set_tooltip_text(self.tr["unlock_tip"] if self.cfg["locked"] else self.tr["lock_tip"])
        for w in self._drag_widgets:
            self._update_cursor(w)
        save_config(self.cfg)

    def _switch_to_top_left_anchor(self):
        display = self.get_display()
        gdk_win = self.get_window()
        mon = display.get_monitor_at_window(gdk_win) if gdk_win else display.get_monitor(0)
        geo = mon.get_geometry()
        alloc = self.get_allocation()
        anchor = self.cfg["anchor"]

        cur_x = int(self.cfg["margin_left"]) if "left" in anchor else max(0, geo.width - alloc.width - int(self.cfg["margin_right"]))
        cur_y = int(self.cfg["margin_top"]) if "top" in anchor else max(0, geo.height - alloc.height - int(self.cfg["margin_bottom"]))

        self._margin_left = cur_x
        self._margin_top = cur_y
        self.cfg["anchor"] = "top-left"
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, False)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, False)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.BOTTOM, 0)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 0)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, cur_x)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, cur_y)

    def _on_hdr_press(self, widget, event):
        if event.button != 1 or self.cfg["locked"]:
            return False
        self._switch_to_top_left_anchor()
        self._dragging = True
        self._grab_x = event.x
        self._grab_y = event.y
        gdk_win = widget.get_window()
        if gdk_win:
            gdk_win.set_cursor(Gdk.Cursor.new_from_name(widget.get_display(), "grabbing"))
        return True

    def _on_hdr_motion(self, _widget, event):
        if not self._dragging:
            return False
        display = self.get_display()
        gdk_win = self.get_window()
        mon = display.get_monitor_at_window(gdk_win) if gdk_win else display.get_monitor(0)
        geo = mon.get_geometry()
        alloc = self.get_allocation()

        new_x = max(0, min(max(0, geo.width - alloc.width), round(self._margin_left + (event.x - self._grab_x))))
        new_y = max(0, min(max(0, geo.height - alloc.height), round(self._margin_top + (event.y - self._grab_y))))
        if new_x != self._margin_left or new_y != self._margin_top:
            self._margin_left = new_x
            self._margin_top = new_y
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, new_x)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, new_y)
        return True

    def _on_hdr_release(self, _widget, _event):
        if not self._dragging:
            return False
        self._dragging = False
        self.cfg["margin_left"] = int(self._margin_left)
        self.cfg["margin_top"] = int(self._margin_top)
        self.cfg["margin_bottom"] = 0
        self.cfg["margin_right"] = 0
        save_config(self.cfg)
        for w in self._drag_widgets:
            self._update_cursor(w)
        return True

    def _media_action(self, action):
        if self.demo:
            return
        subprocess.Popen(["playerctl", action], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        GLib.timeout_add(250, lambda: (self.update_media(), False)[1])

    def _rebuild_calendar(self, now):
        for child in self.cal_grid.get_children():
            self.cal_grid.remove(child)

        self.cal_title_lbl.set_text(f"{self.tr['months'][now.month].upper()} {now.year}")
        self.cal_week_lbl.set_text(f"{self.tr['week_prefix']} {now.isocalendar()[1]}")

        for col, name in enumerate(self.tr["day_headers"]):
            lbl = Gtk.Label(label=name)
            lbl.get_style_context().add_class("cal-header")
            if col == 6:
                lbl.get_style_context().add_class("cal-sun")
            self.cal_grid.attach(lbl, col, 0, 1, 1)

        for r_idx, week in enumerate(calendar.monthcalendar(now.year, now.month), start=1):
            for c_idx, day in enumerate(week):
                if day == 0:
                    continue
                lbl = Gtk.Label(label=str(day))
                lbl.get_style_context().add_class("cal-day")
                if day == now.day:
                    lbl.get_style_context().add_class("cal-today")
                elif c_idx == 6:
                    lbl.get_style_context().add_class("cal-sun")
                self.cal_grid.attach(lbl, c_idx, r_idx, 1, 1)

        self.cal_grid.show_all()
        self._cal_day_key = (now.year, now.month, now.day)

    def update_clock(self):
        now = datetime.now()
        h = now.hour
        if 4 <= h < 11:
            greet = self.tr["morning"]
        elif 11 <= h < 15:
            greet = self.tr["afternoon"]
        elif 15 <= h < 18:
            greet = self.tr["evening"]
        else:
            greet = self.tr["night"]

        name = self.cfg.get("greeting_name", "").strip()
        self.greeting_lbl.set_text(f"{greet}, {name}" if name else greet)
        self.clock_hm_lbl.set_text(now.strftime("%H:%M"))
        self.clock_sec_lbl.set_text(now.strftime("%S"))
        self.date_lbl.set_text(f"{self.tr['days'][now.weekday()]}, {now.day} {self.tr['months'][now.month]} {now.year}")

        if self.cfg["show_calendar"] and self._cal_day_key != (now.year, now.month, now.day):
            self._rebuild_calendar(now)
        return True

    def update_stats(self):
        if self.demo:
            self.sys_meta_lbl.set_text(f"48°C  ·  {self.tr['uptime_prefix']} 3h 24m")
            self.gauges.update_values([
                ("CPU", 0.18, "18%", (196, 181, 253)),
                ("RAM", 0.42, "42%", (148, 226, 213)),
                ("DISK", 0.56, "56%", (245, 169, 127)),
                ("BAT", 0.88, "88%", (186, 210, 255)),
            ])
            return True

        idle, total = read_cpu_times()
        d_total = max(total - self._prev_total, 1)
        d_idle = idle - self._prev_idle
        cpu_ratio = max(0.0, min(1.0, 1.0 - (d_idle / d_total)))
        self._prev_idle, self._prev_total = idle, total

        ram_ratio, used_gb, total_gb = read_memory_ratio()
        disk_ratio, free_gb = read_disk_ratio()
        bat_pct = read_battery_pct()
        temp = read_cpu_temp()

        temp_part = f"{temp}°C  ·  " if temp is not None else ""
        self.sys_meta_lbl.set_text(f"{temp_part}{self.tr['uptime_prefix']} {read_uptime(self.cfg['language'])}")

        bat_ratio = (bat_pct / 100.0) if bat_pct is not None else 0.0
        bat_text = f"{bat_pct}%" if bat_pct is not None else "AC"

        self.gauges.update_values([
            ("CPU", cpu_ratio, f"{round(cpu_ratio * 100)}%", (196, 181, 253)),
            ("RAM", ram_ratio, f"{round(ram_ratio * 100)}%", (148, 226, 213)),
            ("DISK", disk_ratio, f"{round(disk_ratio * 100)}%", (245, 169, 127)),
            ("BAT", bat_ratio, bat_text, (186, 210, 255)),
        ])
        self.gauges.set_tooltip_text(
            f"{self.tr['ram_tip']} {used_gb:.1f}/{total_gb:.1f}G  ·  {self.tr['disk_free']} {free_gb:.1f}G"
        )
        return True

    def update_media(self):
        if self.demo:
            self.media_eyebrow_lbl.set_text(self.tr["media_playing"])
            self.media_title_lbl.set_text("Midnight Lo-Fi Session")
            self.media_artist_lbl.set_text("Velvet Dusk  ·  player")
            self.media_bar.set_fraction(0.62)
            self.media_time_lbl.set_text("2:14 / 3:36")
            self.btn_play.set_label("⏸")
            for b in (self.btn_prev, self.btn_play, self.btn_next):
                b.set_sensitive(True)
            return True

        raw = run_playerctl(
            ["metadata", "--format", "{{status}}\t{{playerName}}\t{{title}}\t{{artist}}\t{{position}}\t{{mpris:length}}\t{{mpris:artUrl}}"]
        )
        if not raw:
            self.media_eyebrow_lbl.set_text(self.tr["media_idle_eyebrow"])
            self.media_title_lbl.set_text(self.tr["media_none"])
            self.media_artist_lbl.set_text(self.tr["media_hint"])
            self.media_bar.set_fraction(0.0)
            self.media_time_lbl.set_text("")
            self.btn_play.set_label("▶")
            for b in (self.btn_prev, self.btn_play, self.btn_next):
                b.set_sensitive(False)
            if self._last_art_url is not None:
                self._last_art_url = None
                self.art_badge.set_art_url(None)
            return True

        parts = raw.split("\t")
        while len(parts) < 7:
            parts.append("")
        status, player, title, artist, pos_raw, len_raw, art_url = parts[:7]

        for b in (self.btn_prev, self.btn_play, self.btn_next):
            b.set_sensitive(True)

        self.media_eyebrow_lbl.set_text(self.tr["media_playing"] if status == "Playing" else self.tr["media_paused"])
        self.media_title_lbl.set_text(title or "Untitled")
        self.media_artist_lbl.set_text(f"{artist}  ·  {player}" if artist else player)
        self.btn_play.set_label("⏸" if status == "Playing" else "▶")

        if pos_raw.isdigit() and len_raw.isdigit() and int(len_raw) > 0:
            pos_s, len_s = int(pos_raw) / 1_000_000, int(len_raw) / 1_000_000
            self.media_bar.set_fraction(max(0.0, min(1.0, pos_s / len_s)))
            self.media_time_lbl.set_text(f"{fmt_duration(pos_s)} / {fmt_duration(len_s)}")
        else:
            self.media_bar.set_fraction(0.0)
            self.media_time_lbl.set_text("")

        if art_url != self._last_art_url:
            self._last_art_url = art_url
            self.art_badge.set_art_url(art_url)
        return True

    def refresh_weather_async(self):
        city_q = urllib.parse.quote(str(self.cfg.get("weather_city", "")).strip())
        url = f"https://wttr.in/{city_q}?format=j1"

        def fetch():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                cur = data["current_condition"][0]
                area = data["nearest_area"][0]
                city = area["areaName"][0]["value"]
                cc = area["country"][0]["value"]
                temp_c, feels_c, hum = cur["temp_C"], cur["FeelsLikeC"], cur["humidity"]
                raw_desc = cur["weatherDesc"][0]["value"].strip()
                desc = self.tr["weather_map"].get(raw_desc, raw_desc)
                sub = f"{self.tr['humidity']} {hum}% · {self.tr['feels_like']} {feels_c}°C"
                GLib.idle_add(self._set_weather, f"{city}, {cc}".upper(), f"{temp_c}°C", desc, sub)
            except Exception as err:
                GLib.idle_add(self._set_weather, self.tr["weather_offline"], "--°C", type(err).__name__, "")

        threading.Thread(target=fetch, daemon=True).start()
        return True

    def _set_weather(self, loc, temp, desc, sub):
        self.weather_loc_lbl.set_text(loc)
        self.weather_temp_lbl.set_text(temp)
        self.weather_desc_lbl.set_text(desc)
        self.weather_sub_lbl.set_text(sub)
        return False


def main():
    parser = argparse.ArgumentParser(description="Velvet Bento Wayland desktop widget")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample values for screenshots")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg = load_config()
    if args.lang:
        cfg["language"] = args.lang

    replace_previous_instance()
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())
    win = VelvetBentoWidget(cfg, demo=args.demo)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
