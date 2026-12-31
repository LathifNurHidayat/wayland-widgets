#!/usr/bin/env python3
"""Antigravity Terminal — Standalone living Zero-G mascot & sysinfo widget for Wayland."""

import argparse
import getpass
import json
import math
import os
import signal
import socket
import subprocess
from pathlib import Path

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell  # noqa: E402

CONFIG_PATH = Path.home() / ".config" / "antigravity-terminal" / "config.json"
PID_FILE = Path.home() / ".cache" / "antigravity-terminal.pid"

DEFAULT_CONFIG = {
    "language": "en",
    "anchor": "bottom-left",
    "margin_top": 42,
    "margin_bottom": 36,
    "margin_left": 42,
    "margin_right": 42,
    "width": 648,
    "opacity": 0.42,
    "fps_ms": 95,
    "show_sysinfo": True,
    "locked": False,
}

I18N = {
    "en": {
        "title": "antigravity — agy",
        "hint": "click: next mode",
        "lock_tip": "Lock position",
        "unlock_tip": "Unlock to drag header",
        "think_words": ["Thinking...", "Orchestrating...", "Planning...", "Verifying..."],
        "boost_word": "lift off!",
        "offline": "Offline",
        "cli_missing": "Not installed",
    },
    "id": {
        "title": "antigravity — agy",
        "hint": "klik: ganti mode",
        "lock_tip": "Kunci posisi",
        "unlock_tip": "Buka kunci untuk geser header",
        "think_words": ["Thinking...", "Orchestrating...", "Planning...", "Verifying..."],
        "boost_word": "meluncur!",
        "offline": "Offline",
        "cli_missing": "Belum terpasang",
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
    cfg["fps_ms"] = max(40, min(500, int(cfg["fps_ms"])))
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

.ag-card {{
    background-color: rgba(22, 19, 34, {opacity:.2f});
    border: 1px solid rgba(96, 165, 250, 0.28);
    border-radius: 20px;
    padding: 0;
}}

.ag-header {{
    padding: 10px 18px 8px 18px;
    border-bottom: 1px solid rgba(129, 140, 248, 0.16);
}}

.ag-dot {{
    border-radius: 999px;
    min-width: 9px;
    min-height: 9px;
}}

.ag-dot-c {{ background-color: #38bdf8; }}
.ag-dot-i {{ background-color: #818cf8; }}
.ag-dot-v {{ background-color: #c4b5fd; }}

.ag-title {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #a7b4d0;
}}

.ag-badge {{
    font-family: "JetBrains Mono", monospace;
    font-size: 9px;
    font-weight: 700;
    color: #38bdf8;
    background-color: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.34);
    border-radius: 999px;
    padding: 1px 8px;
    letter-spacing: 0.6px;
}}

.ag-lock-btn {{
    background: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 7px;
    min-width: 22px;
    min-height: 20px;
    padding: 2px;
    box-shadow: none;
}}

.ag-lock-btn:hover {{
    background-color: rgba(56, 189, 248, 0.14);
    border-color: rgba(56, 189, 248, 0.32);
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


def _cmd_first_line(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=1.5, check=False)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError):
        pass
    return None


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
    return os.environ.get("XDG_CURRENT_DESKTOP", "").strip() or "Wayland"


def read_agy_version(tr):
    ver = _cmd_first_line(["agy", "--version"])
    if ver:
        return ver if ver.lower().startswith("agy") else f"agy {ver}"
    return tr["cli_missing"]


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


def round_rect_path(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_star4(ctx, cx, cy, r_outer, angle, rgba):
    """Crisp 4-point Gemini/Antigravity sparkle star."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(angle)
    r_inner = r_outer * 0.28
    ctx.new_path()
    for i in range(8):
        rad = r_outer if i % 2 == 0 else r_inner
        a = i * (math.pi / 4.0)
        x, y = math.cos(a) * rad, math.sin(a) * rad
        ctx.move_to(x, y) if i == 0 else ctx.line_to(x, y)
    ctx.close_path()
    ctx.set_source_rgba(*rgba)
    ctx.fill()
    ctx.restore()


class AntigravityCanvas(Gtk.DrawingArea):
    """Living Zero-G Antigravity arched spirit + orbiting mini-agent orbs + real sysinfo."""

    MODES = ["FLOAT", "THINK", "BOOST", "DRIFT"]
    SWATCHES = [
        (49, 44, 70),
        (56, 189, 248),   # electric cyan
        (96, 165, 250),   # sky blue
        (129, 140, 248),  # indigo
        (196, 181, 253),  # lavender
        (245, 169, 127),  # peach accent
    ]

    def __init__(self, tr, fps_ms, show_sysinfo, demo, width_px, on_mode_change):
        super().__init__()
        self.set_size_request(width_px, 168)
        self.tr = tr
        self.show_sysinfo = show_sysinfo
        self.demo = demo
        self.on_mode_change = on_mode_change
        self.t = 0.0
        self.tick = 0
        self.mode_idx = 0
        self.auto_ticks = 0

        if demo:
            self.user_host = "user@wayland"
            self.os_name = "Linux Desktop"
            self.wm_ver = "niri 26.04"
            self.cli_ver = "agy 1.6.6"
            self.kernel = "6.18.x-generic"
            self.shell_name = "zsh"
            self.ssid = "HomeWiFi-5G"
            self.ip_addr = "192.168.1.42"
        else:
            self.user_host = f"{getpass.getuser()}@{socket.gethostname()}"
            self.os_name = read_os_name()
            self.wm_ver = read_wm_name()
            self.cli_ver = read_agy_version(tr)
            self.kernel = os.uname().release
            self.shell_name = os.path.basename(os.environ.get("SHELL", "")) or "sh"
            self.ssid = tr["offline"]
            self.ip_addr = "—"
            if show_sysinfo:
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
        self.queue_draw()
        return True

    def _on_tick(self):
        self.tick += 1
        self.t += 0.14
        self.auto_ticks += 1

        # Auto-cycle every ~14 seconds
        if self.auto_ticks >= 145:
            self.auto_ticks = 0
            self.mode_idx = (self.mode_idx + 1) % len(self.MODES)
            self.on_mode_change(self.mode)

        w, h = self.get_allocated_width(), self.get_allocated_height()
        if self.show_sysinfo:
            self.queue_draw_area(0, 0, 214, h)
            self.queue_draw_area(0, max(0, h - 28), w, 28)
        else:
            self.queue_draw()
        return True

    def _draw_arch_body(self, ctx, w_b=52.0, h_b=56.0):
        """Sleek Antigravity-inspired floating arched-A silhouette with inner rounded cutout."""
        ctx.new_path()
        # Outer smooth arch (rounded apex, softly flared playful legs)
        ctx.move_to(-w_b * 0.50, h_b * 0.44)
        ctx.curve_to(-w_b * 0.44, -h_b * 0.12, -w_b * 0.28, -h_b * 0.52, 0.0, -h_b * 0.52)
        ctx.curve_to(w_b * 0.28, -h_b * 0.52, w_b * 0.44, -h_b * 0.12, w_b * 0.50, h_b * 0.44)
        # Right foot curve
        ctx.curve_to(w_b * 0.51, h_b * 0.54, w_b * 0.34, h_b * 0.54, w_b * 0.26, h_b * 0.43)
        # Inner lifted arch cutout (gives the unmistakable zero-gravity floating A feel)
        ctx.curve_to(w_b * 0.16, h_b * 0.16, -w_b * 0.16, h_b * 0.16, -w_b * 0.26, h_b * 0.43)
        # Left foot curve
        ctx.curve_to(-w_b * 0.34, h_b * 0.54, -w_b * 0.51, h_b * 0.54, -w_b * 0.50, h_b * 0.44)
        ctx.close_path()

    def _draw_character(self, ctx, base_cx, floor_y):
        mode = self.mode
        t = self.t

        # Motion curves per mode
        if mode == "FLOAT":
            dx = math.sin(t * 0.65) * 18.0
            dy = math.sin(t * 1.30) * 7.0 - 16.0
            tilt = math.sin(t * 0.65) * 0.08
            scale_y = 1.0 + math.sin(t * 1.30) * 0.025
        elif mode == "THINK":
            dx = math.sin(t * 0.50) * 5.0
            dy = math.sin(t * 1.60) * 4.5 - 20.0
            tilt = math.sin(t * 0.80) * 0.11
            scale_y = 1.0
        elif mode == "BOOST":
            wave = abs(math.sin(t * 1.75))
            dx = math.sin(t * 0.90) * 4.0
            dy = -14.0 - wave * 24.0
            tilt = math.sin(t * 0.90) * 0.05
            scale_y = 1.0 + wave * 0.08
        else:  # DRIFT (calm zero-g sleep)
            dx = math.sin(t * 0.35) * 4.0
            dy = math.sin(t * 0.70) * 3.5 - 9.0
            tilt = -0.10 + math.sin(t * 0.35) * 0.04
            scale_y = 0.97 + math.sin(t * 0.70) * 0.02

        cx = base_cx + dx
        cy = floor_y - 26.0 + dy

        # Anti-gravity pulsing glow aura on floor (shrinks subtly as character floats higher)
        height_norm = max(0.25, min(1.0, 1.0 + dy / 56.0))
        glow_r = 34.0 * (0.65 + 0.35 * height_norm)
        ctx.save()
        ctx.translate(cx, floor_y + 1)
        ctx.scale(glow_r, 6.2)
        g = cairo.RadialGradient(0, 0, 0.05, 0, 0, 1.0)
        if mode == "BOOST":
            g.add_color_stop_rgba(0, 56 / 255, 189 / 255, 248 / 255, 0.60)
            g.add_color_stop_rgba(0.55, 196 / 255, 181 / 255, 253 / 255, 0.25)
        else:
            g.add_color_stop_rgba(0, 96 / 255, 165 / 255, 250 / 255, 0.42 * height_norm)
            g.add_color_stop_rgba(0.6, 129 / 255, 140 / 255, 248 / 255, 0.14 * height_norm)
        g.add_color_stop_rgba(1, 19 / 255, 17 / 255, 28 / 255, 0.0)
        ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
        ctx.set_source(g)
        ctx.fill()
        ctx.restore()

        # BOOST thrust ripples underneath
        if mode == "BOOST":
            for ri in range(2):
                prog = ((t * 1.1 + ri * 0.5) % 1.0)
                ry = cy + 28 + prog * 28
                rw = 14 + prog * 20
                alpha = (1.0 - prog) * 0.72
                ctx.new_path()
                ctx.save()
                ctx.translate(cx, ry)
                ctx.scale(rw, 4.2)
                ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
                ctx.restore()
                ctx.set_line_width(1.6)
                ctx.set_source_rgba(56 / 255, 189 / 255, 248 / 255, alpha)
                ctx.stroke()

        # Ambient floating sparkles in zero-g
        for si in range(3):
            prog = (t * 0.22 + si * 0.33) % 1.0
            sx = base_cx + math.sin(t * 0.5 + si * 2.1) * 52.0
            sy = floor_y - 12 - prog * 96.0
            sa = math.sin(prog * math.pi) * (0.75 if mode != "DRIFT" else 0.45)
            col = [(56 / 255, 189 / 255, 248 / 255, sa), (196 / 255, 181 / 255, 253 / 255, sa), (245 / 255, 169 / 255, 127 / 255, sa)][si]
            draw_star4(ctx, sx, sy, 4.2 if si == 0 else 3.0, t * 0.6 + si, col)

        # Back half of orbiting agent orbs (THINK mode)
        orbs = [
            (0.0, (56 / 255, 189 / 255, 248 / 255)),
            (2.09, (196 / 255, 181 / 255, 253 / 255)),
            (4.18, (245 / 255, 169 / 255, 127 / 255)),
        ]
        if mode == "THINK":
            for phase, rgb in orbs:
                ang = t * 1.45 + phase
                if math.sin(ang) < 0:
                    ox = cx + math.cos(ang) * 44.0
                    oy = cy + math.sin(ang) * 14.0
                    ctx.new_path()
                    ctx.arc(ox, oy, 4.5, 0, 2 * math.pi)
                    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.65)
                    ctx.fill()

        # Soft body halo behind character
        ctx.save()
        ctx.translate(cx, cy - 2)
        bg_halo = cairo.RadialGradient(0, 0, 4, 0, 0, 44)
        bg_halo.add_color_stop_rgba(0, 96 / 255, 165 / 255, 250 / 255, 0.24)
        bg_halo.add_color_stop_rgba(1, 19 / 255, 17 / 255, 28 / 255, 0.0)
        ctx.arc(0, 0, 44, 0, 2 * math.pi)
        ctx.set_source(bg_halo)
        ctx.fill()
        ctx.restore()

        # Draw arched Antigravity body
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(tilt)
        ctx.scale(1.0 / math.sqrt(scale_y), scale_y)

        self._draw_arch_body(ctx, 54.0, 56.0)
        grad = cairo.LinearGradient(-26, -28, 28, 26)
        grad.add_color_stop_rgb(0.0, 56 / 255, 189 / 255, 248 / 255)   # cyan
        grad.add_color_stop_rgb(0.42, 96 / 255, 165 / 255, 250 / 255)  # sky
        grad.add_color_stop_rgb(0.75, 129 / 255, 140 / 255, 248 / 255) # indigo
        grad.add_color_stop_rgb(1.0, 196 / 255, 181 / 255, 253 / 255)  # violet
        ctx.set_source(grad)
        ctx.fill_preserve()
        ctx.set_line_width(1.2)
        ctx.set_source_rgba(236 / 255, 246 / 255, 255 / 255, 0.45)
        ctx.stroke()

        # Expressive dark glossy visor area / eyes
        eye_look_x = math.sin(t * 0.65) * 2.2 if mode == "FLOAT" else (2.0 if mode == "THINK" else 0.0)
        eye_y = -6.0
        blink = (mode in ("FLOAT", "THINK")) and (self.tick % 38 in (0, 1))

        if mode == "DRIFT" or blink:
            # Closed peaceful curved eyes
            ctx.set_source_rgba(19 / 255, 17 / 255, 28 / 255, 0.90)
            ctx.set_line_width(2.2)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for ex in (-8.5, 8.5):
                ctx.new_path()
                ctx.move_to(ex - 4, eye_y)
                ctx.curve_to(ex - 2, eye_y + 2.5, ex + 2, eye_y + 2.5, ex + 4, eye_y)
                ctx.stroke()
        elif mode == "BOOST":
            # Happy ^ ^ crescent eyes
            ctx.set_source_rgba(19 / 255, 17 / 255, 28 / 255, 0.92)
            ctx.set_line_width(2.4)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for ex in (-8.5, 8.5):
                ctx.new_path()
                ctx.move_to(ex - 4, eye_y + 2)
                ctx.curve_to(ex - 2, eye_y - 3.5, ex + 2, eye_y - 3.5, ex + 4, eye_y + 2)
                ctx.stroke()
        else:
            # Bright expressive eyes with tiny white catchlights
            for ex in (-8.5 + eye_look_x, 8.5 + eye_look_x):
                ctx.new_path()
                ctx.save()
                ctx.translate(ex, eye_y)
                ctx.scale(3.6, 5.2)
                ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
                ctx.restore()
                ctx.set_source_rgba(19 / 255, 17 / 255, 28 / 255, 0.95)
                ctx.fill()
                # Catchlight dot
                ctx.new_path()
                ctx.arc(ex - 1.1, eye_y - 1.9, 1.4, 0, 2 * math.pi)
                ctx.set_source_rgba(240 / 255, 250 / 255, 255 / 255, 0.96)
                ctx.fill()

        # Subtle cute tiny smile inside FLOAT/BOOST
        if mode in ("FLOAT", "BOOST"):
            ctx.new_path()
            ctx.set_source_rgba(19 / 255, 17 / 255, 28 / 255, 0.65)
            ctx.set_line_width(1.6)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(-3.2 + eye_look_x * 0.6, eye_y + 7.5)
            ctx.curve_to(-1.2 + eye_look_x * 0.6, eye_y + 9.8, 1.2 + eye_look_x * 0.6, eye_y + 9.8, 3.2 + eye_look_x * 0.6, eye_y + 7.5)
            ctx.stroke()

        ctx.restore()

        # Front half of orbiting agent orbs (THINK mode)
        if mode == "THINK":
            for phase, rgb in orbs:
                ang = t * 1.45 + phase
                if math.sin(ang) >= 0:
                    ox = cx + math.cos(ang) * 44.0
                    oy = cy + math.sin(ang) * 14.0
                    ctx.new_path()
                    ctx.arc(ox, oy, 7.5, 0, 2 * math.pi)
                    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.22)
                    ctx.fill()
                    ctx.new_path()
                    ctx.arc(ox, oy, 4.6, 0, 2 * math.pi)
                    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.98)
                    ctx.fill()

        # Floating status label above character
        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        if mode == "THINK":
            word = self.tr["think_words"][(self.tick // 28) % len(self.tr["think_words"])]
            ctx.set_font_size(10)
            ext = ctx.text_extents(word)
            total_w = 14 + ext.width
            lx = base_cx - total_w / 2
            draw_star4(ctx, lx + 4, cy - 42, 4.8, t * 0.9, (56 / 255, 189 / 255, 248 / 255, 0.98))
            ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.98)
            ctx.move_to(lx + 14 - ext.x_bearing, cy - 38)
            ctx.show_text(word)
        elif mode == "BOOST":
            txt = self.tr["boost_word"]
            ctx.set_font_size(10)
            ext = ctx.text_extents(txt)
            ctx.set_source_rgba(56 / 255, 189 / 255, 248 / 255, 0.98)
            ctx.move_to(cx - ext.width / 2 - ext.x_bearing, cy - 38)
            ctx.show_text(txt)
        elif mode == "DRIFT":
            off = (self.tick % 18) * 1.1
            ctx.set_font_size(9.5)
            ctx.set_source_rgba(148 / 255, 163 / 255, 204 / 255, max(0.25, 0.95 - (self.tick % 18) * 0.045))
            ctx.move_to(cx + 22, cy - 18 - off)
            ctx.show_text("z")
            ctx.set_font_size(12)
            ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, max(0.20, 0.90 - (self.tick % 18) * 0.042))
            ctx.move_to(cx + 31, cy - 30 - off)
            ctx.show_text("Z")

    def _on_draw(self, widget, ctx):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        floor_y = h - 42

        if self.show_sysinfo:
            stage_l, stage_r = 18, 198
            ctx.new_path()
            ctx.set_source_rgba(96 / 255, 165 / 255, 250 / 255, 0.16)
            ctx.set_line_width(1.0)
            ctx.move_to(stage_l, floor_y + 4)
            ctx.line_to(stage_r, floor_y + 4)
            ctx.stroke()
            self._draw_character(ctx, (stage_l + stage_r) / 2.0, floor_y)

            # Vertical divider
            ctx.new_path()
            ctx.set_source_rgba(129 / 255, 140 / 255, 248 / 255, 0.16)
            ctx.move_to(stage_r + 16, 16)
            ctx.line_to(stage_r + 16, h - 38)
            ctx.stroke()

            # Right side: real sysinfo + agy CLI version
            rx = stage_r + 34
            ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(11.5)
            ctx.set_source_rgba(56 / 255, 189 / 255, 248 / 255, 1.0)
            ctx.move_to(rx, 27)
            ctx.show_text(self.user_host)

            ext_u = ctx.text_extents(self.user_host)
            ctx.new_path()
            ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.55)
            ctx.set_line_width(1.0)
            ctx.move_to(rx, 32)
            ctx.line_to(rx + ext_u.width, 32)
            ctx.stroke()

            sx = w - 146
            for i, rgb in enumerate(self.SWATCHES):
                round_rect_path(ctx, sx + i * 21, 17, 15, 9, 3)
                ctx.set_source_rgba(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 0.96)
                ctx.fill()

            rows = [
                ("OS", self.os_name),
                ("WM", self.wm_ver),
                ("CLI", self.cli_ver),
                ("Kernel", self.kernel),
                ("Shell", self.shell_name),
                ("WiFi", self.ssid),
                ("IP", self.ip_addr),
            ]
            y = 48
            for key, val in rows:
                ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(9.8)
                ctx.set_source_rgba(129 / 255, 140 / 255, 248 / 255, 0.98)
                ctx.move_to(rx, y)
                ctx.show_text(f"{key:<7}")

                ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                ctx.set_source_rgba(236 / 255, 233 / 255, 248 / 255, 0.94)
                ctx.move_to(rx + 56, y)
                ctx.show_text(val if len(val) <= 34 else val[:33] + "…")
                y += 14.5
        else:
            self._draw_character(ctx, w / 2.0, floor_y)

        # Bottom prompt line
        ctx.new_path()
        ctx.set_source_rgba(129 / 255, 140 / 255, 248 / 255, 0.14)
        ctx.move_to(16, h - 28)
        ctx.line_to(w - 16, h - 28)
        ctx.stroke()

        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(10)
        ctx.set_source_rgba(56 / 255, 189 / 255, 248 / 255, 0.98)
        ctx.move_to(18, h - 10)
        ctx.show_text("> ")

        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_source_rgba(236 / 255, 233 / 255, 248 / 255, 0.86)
        cmd = f"agy --{self.mode.lower()}"
        ctx.move_to(32, h - 10)
        ctx.show_text(cmd)

        if (self.tick // 6) % 2 == 0:
            ext_c = ctx.text_extents(cmd)
            ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.95)
            ctx.rectangle(36 + ext_c.x_advance, h - 20, 6.5, 12)
            ctx.fill()

        hint = self.tr["hint"]
        ctx.set_font_size(9.5)
        ext_h = ctx.text_extents(hint)
        ctx.set_source_rgba(148 / 255, 163 / 255, 204 / 255, 0.72)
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
        col = (56 / 255, 189 / 255, 248 / 255, 0.96) if self.locked else (148 / 255, 163 / 255, 204 / 255, 0.78)
        ctx.set_source_rgba(*col)
        ctx.set_line_width(1.4)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        # Shackle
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
        # Body
        round_rect_path(ctx, 3.0, 6.8, 8.0, 5.8, 1.5)
        if self.locked:
            ctx.fill()
        else:
            ctx.stroke()


class AntigravityTerminalWidget(Gtk.Window):
    def __init__(self, cfg, demo=False):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.cfg = cfg
        self.tr = I18N[cfg["language"]]
        self._dragging = False
        self._grab_x = 0.0
        self._grab_y = 0.0
        self._margin_left = int(cfg["margin_left"])
        self._margin_top = int(cfg["margin_top"])

        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.set_app_paintable(True)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.BOTTOM)
        GtkLayerShell.set_namespace(self, "antigravity-terminal-widget")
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

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        card.get_style_context().add_class("ag-card")

        # Draggable header bar wrapped in EventBox
        hdr_event = Gtk.EventBox()
        hdr_event.set_visible_window(False)
        hdr_event.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        hdr_event.connect("button-press-event", self._on_hdr_press)
        hdr_event.connect("motion-notify-event", self._on_hdr_motion)
        hdr_event.connect("button-release-event", self._on_hdr_release)
        hdr_event.connect("realize", lambda w: self._update_cursor(w))
        self._hdr_event = hdr_event

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        hdr.get_style_context().add_class("ag-header")

        for cls in ("ag-dot-c", "ag-dot-i", "ag-dot-v"):
            dot = Gtk.Box()
            dot.get_style_context().add_class("ag-dot")
            dot.get_style_context().add_class(cls)
            dot.set_valign(Gtk.Align.CENTER)
            hdr.pack_start(dot, False, False, 0)

        title = Gtk.Label(label=self.tr["title"])
        title.get_style_context().add_class("ag-title")
        title.set_margin_start(8)
        hdr.pack_start(title, False, False, 0)

        self.badge = Gtk.Label(label="FLOAT")
        self.badge.get_style_context().add_class("ag-badge")

        self.lock_icon = LockIcon(locked=cfg["locked"], size=14)
        self.lock_btn = Gtk.Button()
        self.lock_btn.get_style_context().add_class("ag-lock-btn")
        self.lock_btn.set_focus_on_click(False)
        self.lock_btn.add(self.lock_icon)
        self.lock_btn.set_tooltip_text(self.tr["unlock_tip"] if cfg["locked"] else self.tr["lock_tip"])
        self.lock_btn.connect("clicked", self._on_toggle_lock)

        hdr.pack_end(self.badge, False, False, 0)
        hdr.pack_end(self.lock_btn, False, False, 2)
        hdr_event.add(hdr)

        canvas = AntigravityCanvas(
            tr=self.tr,
            fps_ms=cfg["fps_ms"],
            show_sysinfo=cfg["show_sysinfo"],
            demo=demo,
            width_px=int(cfg["width"]),
            on_mode_change=lambda m: self.badge.set_text(m),
        )

        card.pack_start(hdr_event, False, False, 0)
        card.pack_start(canvas, False, False, 0)
        self.add(card)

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
        self._update_cursor(self._hdr_event)
        save_config(self.cfg)

    def _switch_to_top_left_anchor(self):
        """Convert current anchor into exact TOP+LEFT margins before live dragging."""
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

    def _on_hdr_press(self, _widget, event):
        if event.button != 1 or self.cfg["locked"]:
            return False
        self._switch_to_top_left_anchor()
        self._dragging = True
        self._grab_x = event.x
        self._grab_y = event.y
        gdk_win = self._hdr_event.get_window()
        if gdk_win:
            gdk_win.set_cursor(Gdk.Cursor.new_from_name(self._hdr_event.get_display(), "grabbing"))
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
        self._update_cursor(self._hdr_event)
        return True


def main():
    parser = argparse.ArgumentParser(description="Antigravity Terminal Wayland widget")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample values")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg = load_config()
    if args.lang:
        cfg["language"] = args.lang

    replace_previous_instance()
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())
    win = AntigravityTerminalWidget(cfg, demo=args.demo)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
