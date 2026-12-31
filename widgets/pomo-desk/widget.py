#!/usr/bin/env python3
"""Pomo Desk — Offline Pomodoro timer with a growing pixel-art plant for Wayland."""

import argparse
import math
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell  # noqa: E402

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.config import load_config, save_config  # noqa: E402
from shared.i18n import POMO_I18N  # noqa: E402

APP_NAME = "pomo-desk"
PID_FILE = Path.home() / ".cache" / "pomo-desk.pid"

DEFAULT_CONFIG = {
    "language": "en",
    "focus_minutes": 25,
    "short_break_minutes": 5,
    "long_break_minutes": 15,
    "cycles_before_long": 4,
    "daily_goal": 8,
    "auto_start_break": False,
    "auto_start_focus": False,
    "notify": True,
    "notify_sound": False,
    "anchor": "top-right",
    "margin_top": 72,
    "margin_right": 42,
    "margin_left": 42,
    "margin_bottom": 42,
    "width": 520,
    "opacity": 0.42,
    "fps_ms": 240,
    "locked": False,
    "sessions_date": "",
    "sessions_today": 0,
    "total_sessions": 0,
}

# Velvet Dusk palette
C_LAV = (0.769, 0.710, 0.992)
C_MINT = (0.580, 0.886, 0.835)
C_PEACH = (0.961, 0.663, 0.498)
C_AMBER = (0.976, 0.886, 0.686)
C_ROSE = (0.953, 0.545, 0.659)
C_TEXT = (0.960, 0.941, 1.000)
C_MUTED = (0.655, 0.635, 0.733)
C_TRACK = (0.192, 0.173, 0.275)
C_POT = (0.784, 0.443, 0.341)
C_POT_HI = (0.922, 0.584, 0.451)
C_POT_SH = (0.557, 0.298, 0.231)
C_SOIL = (0.208, 0.157, 0.204)
C_STEM = (0.376, 0.745, 0.620)
C_LEAF = (0.580, 0.886, 0.835)
C_LEAF_DK = (0.302, 0.627, 0.557)


def round_rect(ctx, x, y, w, h, r):
    ctx.new_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def stage_from_progress(phase, progress):
    if phase in ("short", "long"):
        return 4
    if progress <= 0.001:
        return 0
    if progress < 0.40:
        return 1
    if progress < 0.80:
        return 2
    if progress < 1.0:
        return 3
    return 4


def send_notify(title, body):
    if shutil.which("notify-send") is None:
        return
    try:
        subprocess.Popen(
            ["notify-send", "-a", "pomo-desk", title, body],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        pass


def replace_previous_instance():
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    if PID_FILE.exists():
        try:
            old_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            if old_pid != os.getpid():
                os.kill(old_pid, signal.SIGTERM)
        except (ValueError, OSError):
            pass
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")


def build_css(opacity):
    return f"""
window {{
    background-color: transparent;
}}

.pm-card {{
    background-color: rgba(22, 19, 34, {opacity:.2f});
    border: 1px solid rgba(196, 181, 253, 0.24);
    border-radius: 20px;
    padding: 0;
}}

.pm-header {{
    padding: 9px 16px 7px 16px;
    border-bottom: 1px solid rgba(196, 181, 253, 0.14);
}}

.pm-dot {{
    border-radius: 999px;
    min-width: 9px;
    min-height: 9px;
}}

.pm-dot-r {{ background-color: #f38ba8; }}
.pm-dot-y {{ background-color: #f5a97f; }}
.pm-dot-g {{ background-color: #94e2d5; }}

.pm-title {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #a7a2bb;
}}

.pm-badge {{
    font-family: "JetBrains Mono", monospace;
    font-size: 9px;
    font-weight: 700;
    color: #c4b5fd;
    background-color: rgba(196, 181, 253, 0.14);
    border: 1px solid rgba(196, 181, 253, 0.30);
    border-radius: 999px;
    padding: 1px 8px;
    letter-spacing: 0.6px;
}}

.pm-badge-break {{
    color: #94e2d5;
    background-color: rgba(148, 226, 213, 0.14);
    border-color: rgba(148, 226, 213, 0.32);
}}

.pm-badge-long {{
    color: #f5a97f;
    background-color: rgba(245, 169, 127, 0.14);
    border-color: rgba(245, 169, 127, 0.32);
}}

.pm-lock-btn {{
    background: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 7px;
    min-width: 22px;
    min-height: 20px;
    padding: 2px;
    box-shadow: none;
}}

.pm-lock-btn:hover {{
    background-color: rgba(196, 181, 253, 0.14);
    border-color: rgba(196, 181, 253, 0.28);
}}
"""


class LockIcon(Gtk.DrawingArea):
    def __init__(self, locked=False, size=14):
        super().__init__()
        self.locked = bool(locked)
        self.set_size_request(size, size)
        self.connect("draw", self._on_draw)

    def set_locked(self, locked):
        self.locked = bool(locked)
        self.queue_draw()

    def _on_draw(self, _widget, ctx):
        w = self.get_allocated_width()
        h = self.get_allocated_height()
        cx, cy = w / 2.0, h / 2.0
        col = C_LAV if self.locked else C_MUTED
        ctx.set_source_rgba(*col, 0.96 if self.locked else 0.80)
        ctx.set_line_width(1.4)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.new_path()
        if self.locked:
            ctx.arc(cx, cy - 1.6, 2.8, math.pi, 2 * math.pi)
            ctx.line_to(cx + 2.8, cy + 0.2)
            ctx.move_to(cx - 2.8, cy - 1.6)
            ctx.line_to(cx - 2.8, cy + 0.2)
        else:
            ctx.arc(cx, cy - 2.4, 2.8, math.pi, 2 * math.pi)
            ctx.move_to(cx - 2.8, cy - 2.4)
            ctx.line_to(cx - 2.8, cy + 0.2)
        ctx.stroke()
        round_rect(ctx, cx - 4.0, cy - 0.2, 8.0, 5.6, 1.4)
        if self.locked:
            ctx.fill()
        else:
            ctx.stroke()
        return True


def draw_pomo_body(ctx, w, h, state, tr):
    """Reusable pure-PyCairo renderer (used by widget.py and demo GIF generator)."""
    phase = state["phase"]
    running = state["running"]
    remaining = max(0.0, state["remaining"])
    duration = max(1.0, state["duration"])
    progress = max(0.0, min(1.0, 1.0 - (remaining / duration)))
    stage = state.get("force_stage")
    if stage is None:
        stage = stage_from_progress(phase, progress)
    tick = state["tick"]
    cycles_total = max(1, int(state["cycles_before_long"]))
    cycle_done = int(state["cycle_done"]) % cycles_total
    sessions_today = int(state["sessions_today"])
    daily_goal = max(1, int(state["daily_goal"]))

    accent = C_LAV if phase == "focus" else (C_MINT if phase == "short" else C_PEACH)
    split_x = 184

    # Vertical hairline divider
    ctx.set_source_rgba(*C_LAV, 0.14)
    ctx.set_line_width(1.0)
    ctx.move_to(split_x, 14)
    ctx.line_to(split_x, h - 14)
    ctx.stroke()

    # ── Left panel: pixel-art growing plant ──
    pcx = split_x / 2.0
    floor_y = h - 24
    px = 5
    sway = int(round(math.sin(tick * 0.42) * 1.0)) if running or phase != "focus" else 0

    # Ambient halo behind plant
    halo = cairo.RadialGradient(pcx, floor_y - 54, 4, pcx, floor_y - 54, 58)
    halo_col = C_AMBER if stage == 4 else accent
    halo.add_color_stop_rgba(0, *halo_col, 0.20 if (running or stage == 4) else 0.10)
    halo.add_color_stop_rgba(1, *halo_col, 0.0)
    ctx.set_source(halo)
    ctx.arc(pcx, floor_y - 54, 58, 0, 2 * math.pi)
    ctx.fill()

    # Ground shadow
    ctx.set_source_rgba(0.04, 0.03, 0.08, 0.50)
    ctx.save()
    ctx.translate(pcx, floor_y + 2)
    ctx.scale(34, 4.5)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()

    def pix(gx, gy, col, rw=1, rh=1, dx=0):
        ctx.set_source_rgb(*col)
        ctx.rectangle(round(pcx + gx * px + dx), round(floor_y + gy * px), rw * px, rh * px)
        ctx.fill()

    # Terracotta pot (always visible)
    pix(-6, -6, C_POT_HI, 12, 1)
    pix(-6, -5, C_POT, 12, 1)
    pix(-5, -4, C_POT, 10, 3)
    pix(-4, -1, C_POT_SH, 8, 1)
    pix(-5, -5, C_POT_HI, 1, 1)
    pix(-4, -4, C_POT_HI, 1, 2)
    pix(4, -4, C_POT_SH, 1, 3)
    # Soil bed
    pix(-5, -7, C_SOIL, 10, 1)

    # Plant stages
    if stage == 0:
        # Seed resting on soil
        pix(-1, -8, C_AMBER, 2, 1)
        pix(0, -9, C_PEACH, 1, 1)
    elif stage == 1:
        # Sprout: tiny stem + 2 leaves
        pix(0, -9, C_STEM, 1, 2)
        pix(-2, -10, C_LEAF, 2, 1, dx=sway)
        pix(1, -10, C_LEAF, 2, 1, dx=sway)
        pix(-3, -11, C_LEAF_DK, 1, 1, dx=sway)
    elif stage == 2:
        # Sapling: taller stem + 4 leaves
        pix(0, -12, C_STEM, 1, 5)
        pix(-3, -10, C_LEAF_DK, 3, 1, dx=sway)
        pix(-4, -11, C_LEAF, 2, 1, dx=sway)
        pix(1, -11, C_LEAF_DK, 3, 1, dx=sway)
        pix(2, -12, C_LEAF, 2, 1, dx=sway)
        pix(-2, -13, C_LEAF, 2, 1, dx=sway)
        pix(1, -14, C_LEAF, 2, 1, dx=sway)
    elif stage == 3:
        # Bud: lavender flower bud emerging
        pix(0, -14, C_STEM, 1, 7)
        pix(-3, -10, C_LEAF_DK, 3, 1, dx=sway)
        pix(-4, -11, C_LEAF, 2, 1, dx=sway)
        pix(1, -11, C_LEAF_DK, 3, 1, dx=sway)
        pix(2, -12, C_LEAF, 2, 1, dx=sway)
        pix(-2, -13, C_LEAF, 2, 1, dx=sway)
        pix(1, -14, C_LEAF, 2, 1, dx=sway)
        pix(-1, -16, C_LAV, 3, 2, dx=sway)
        pix(0, -17, C_PEACH, 1, 1, dx=sway)
    else:
        # Full Bloom: swaying flower + floating sparkles
        pix(0, -15, C_STEM, 1, 8)
        pix(-3, -10, C_LEAF_DK, 3, 1, dx=sway)
        pix(-4, -11, C_LEAF, 2, 1, dx=sway)
        pix(1, -11, C_LEAF_DK, 3, 1, dx=sway)
        pix(2, -12, C_LEAF, 2, 1, dx=sway)
        pix(-3, -13, C_LEAF, 2, 1, dx=sway)
        pix(2, -14, C_LEAF, 2, 1, dx=sway)
        # Petals
        pix(-1, -19, C_LAV, 3, 1, dx=sway)
        pix(-3, -18, C_LAV, 2, 2, dx=sway)
        pix(2, -18, C_LAV, 2, 2, dx=sway)
        pix(-1, -16, C_LAV, 3, 1, dx=sway)
        pix(-1, -18, C_PEACH, 3, 2, dx=sway)
        pix(0, -17, C_AMBER, 1, 1, dx=sway)
        # Floating sparkles
        sp = tick % 8
        for (sx, sy, col) in (
            (-5, -20 - (sp % 3), C_AMBER),
            (5, -19 - ((sp + 1) % 3), C_MINT),
            (0, -22 - ((sp + 2) % 2), C_PEACH),
        ):
            pix(sx, sy, col, 1, 1)

    # Paused "z Z" hint
    if not running and progress > 0.001 and phase == "focus":
        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(9.5)
        ctx.set_source_rgba(*C_LAV, 0.78)
        dy = (tick % 4) * 1.5
        ctx.move_to(pcx + 30, floor_y - 78 - dy)
        ctx.show_text("z Z")

    # Stage label below pot
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(9.0)
    stage_txt = tr["stages"][stage].upper()
    ext = ctx.text_extents(stage_txt)
    ctx.set_source_rgba(*accent, 0.90)
    ctx.move_to(pcx - ext.width / 2, h - 8)
    ctx.show_text(stage_txt)

    # ── Right panel: ring timer, stats & vector buttons ──
    rx = split_x + 24
    rcx = rx + 58
    rcy = h / 2.0 - 2
    rad = 48.0

    # Background ring track
    ctx.new_path()
    ctx.set_line_width(7.5)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*C_TRACK, 0.85)
    ctx.arc(rcx, rcy, rad, 0, 2 * math.pi)
    ctx.stroke()

    # Progress arc
    if progress > 0.002:
        ctx.new_path()
        ctx.set_source_rgba(*accent, 0.95)
        ctx.arc(rcx, rcy, rad, -math.pi / 2, -math.pi / 2 + progress * 2 * math.pi)
        ctx.stroke()

    # Countdown MM:SS
    mins, secs = divmod(int(math.ceil(remaining)), 60)
    time_txt = f"{mins:02d}:{secs:02d}"
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(22.0)
    te = ctx.text_extents(time_txt)
    ctx.set_source_rgba(*C_TEXT, 1.0)
    ctx.move_to(rcx - te.x_bearing - te.width / 2, rcy + 4)
    ctx.show_text(time_txt)

    # Phase label inside ring
    phase_lbl = tr["phase_focus"] if phase == "focus" else (tr["phase_short"] if phase == "short" else tr["phase_long"])
    ctx.set_font_size(7.8)
    pe = ctx.text_extents(phase_lbl)
    ctx.set_source_rgba(*accent, 0.88)
    ctx.move_to(rcx - pe.x_bearing - pe.width / 2, rcy + 20)
    ctx.show_text(phase_lbl)

    # Right info & buttons column
    bx = rcx + rad + 26
    bw = w - bx - 20

    # Cycle dots
    dot_y = 42
    for i in range(cycles_total):
        dx = bx + i * 16 + 5
        ctx.new_path()
        if i < cycle_done:
            ctx.set_source_rgba(*C_LAV, 0.95)
            ctx.arc(dx, dot_y, 4.2, 0, 2 * math.pi)
            ctx.fill()
        else:
            ctx.set_source_rgba(*C_MUTED, 0.45)
            ctx.set_line_width(1.3)
            ctx.arc(dx, dot_y, 3.8, 0, 2 * math.pi)
            ctx.stroke()

    # Daily sessions readout
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(10.0)
    ctx.set_source_rgba(*C_MUTED, 0.92)
    ctx.move_to(bx, 68)
    ctx.show_text(f"{tr['sessions']}:")
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_source_rgba(*C_MINT, 0.96)
    ctx.move_to(bx + 62, 68)
    ctx.show_text(f"{sessions_today} / {daily_goal}")

    # Button hitboxes
    play_rect = (bx, 90, bw, 32)
    reset_rect = (bx, 130, (bw - 8) / 2.0, 28)
    skip_rect = (bx + (bw - 8) / 2.0 + 8, 130, (bw - 8) / 2.0, 28)

    # Play / Pause button
    round_rect(ctx, *play_rect, 9)
    ctx.set_source_rgba(*accent, 0.22 if running else 0.30)
    ctx.fill_preserve()
    ctx.set_source_rgba(*accent, 0.72)
    ctx.set_line_width(1.1)
    ctx.stroke()
    lbl = tr["btn_pause"] if running else tr["btn_start"]
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(10.5)
    le = ctx.text_extents(lbl)
    ic_x = play_rect[0] + (play_rect[2] - (le.width + 14)) / 2.0
    ic_y = play_rect[1] + play_rect[3] / 2.0
    ctx.set_source_rgba(*C_TEXT, 0.96)
    if running:
        ctx.rectangle(ic_x, ic_y - 5, 3, 10)
        ctx.rectangle(ic_x + 5, ic_y - 5, 3, 10)
        ctx.fill()
    else:
        ctx.new_path()
        ctx.move_to(ic_x, ic_y - 5.5)
        ctx.line_to(ic_x + 8.5, ic_y)
        ctx.line_to(ic_x, ic_y + 5.5)
        ctx.close_path()
        ctx.fill()
    ctx.move_to(ic_x + 14, ic_y + 3.8)
    ctx.show_text(lbl)

    # Reset button (circular vector arrow)
    for rect, kind in ((reset_rect, "reset"), (skip_rect, "skip")):
        round_rect(ctx, *rect, 8)
        ctx.set_source_rgba(*C_TRACK, 0.65)
        ctx.fill_preserve()
        ctx.set_source_rgba(*C_LAV, 0.28)
        ctx.set_line_width(1.0)
        ctx.stroke()
        mx = rect[0] + rect[2] / 2.0
        my = rect[1] + rect[3] / 2.0
        ctx.set_source_rgba(*C_TEXT, 0.88)
        ctx.set_line_width(1.4)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if kind == "reset":
            ctx.new_path()
            ctx.arc(mx, my, 5.0, -math.pi * 0.2, math.pi * 1.35)
            ctx.stroke()
            ctx.new_path()
            ctx.move_to(mx - 4.8, my - 5.2)
            ctx.line_to(mx - 1.5, my - 4.8)
            ctx.line_to(mx - 3.8, my - 1.8)
            ctx.close_path()
            ctx.fill()
        else:
            ctx.new_path()
            ctx.move_to(mx - 5.5, my - 4.5)
            ctx.line_to(mx + 1.0, my)
            ctx.line_to(mx - 5.5, my + 4.5)
            ctx.close_path()
            ctx.fill()
            ctx.rectangle(mx + 2.8, my - 4.5, 2.2, 9.0)
            ctx.fill()

    return {"play": play_rect, "reset": reset_rect, "skip": skip_rect}


class PomoCanvas(Gtk.DrawingArea):
    def __init__(self, cfg, cfg_path, tr, demo=False, on_phase_change=None):
        super().__init__()
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.tr = tr
        self.demo = demo
        self.on_phase_change = on_phase_change
        self.width_px = int(cfg.get("width", 520))
        self.height_px = 176
        self.set_size_request(self.width_px, self.height_px)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect("draw", self._on_draw)
        self.connect("button-press-event", self._on_press)
        self.connect("motion-notify-event", self._on_motion)

        self._hitboxes = {}
        self._last_mono = time.monotonic()

        self._roll_daily_counter()
        if demo:
            self.state = {
                "phase": "focus",
                "running": True,
                "duration": 25 * 60.0,
                "remaining": 18 * 60.0 + 42.0,
                "cycle_done": 2,
                "cycles_before_long": int(cfg.get("cycles_before_long", 4)),
                "sessions_today": 2,
                "daily_goal": int(cfg.get("daily_goal", 8)),
                "tick": 0,
            }
        else:
            dur = float(cfg.get("focus_minutes", 25)) * 60.0
            self.state = {
                "phase": "focus",
                "running": False,
                "duration": dur,
                "remaining": dur,
                "cycle_done": 0,
                "cycles_before_long": int(cfg.get("cycles_before_long", 4)),
                "sessions_today": int(cfg.get("sessions_today", 0)),
                "daily_goal": int(cfg.get("daily_goal", 8)),
                "tick": 0,
            }

        GLib.timeout_add(max(80, min(1000, int(cfg.get("fps_ms", 240)))), self._on_tick)

    def _roll_daily_counter(self):
        today = date.today().isoformat()
        if self.cfg.get("sessions_date") != today:
            self.cfg["sessions_date"] = today
            self.cfg["sessions_today"] = 0

    def _phase_duration(self, phase):
        if phase == "focus":
            return max(60.0, float(self.cfg.get("focus_minutes", 25)) * 60.0)
        if phase == "short":
            return max(60.0, float(self.cfg.get("short_break_minutes", 5)) * 60.0)
        return max(60.0, float(self.cfg.get("long_break_minutes", 15)) * 60.0)

    def _notify_badge(self):
        if self.on_phase_change:
            self.on_phase_change(self.state["phase"])

    def _complete_phase(self):
        cur = self.state["phase"]
        self._roll_daily_counter()
        if cur == "focus":
            self.state["sessions_today"] += 1
            self.state["cycle_done"] += 1
            if not self.demo:
                self.cfg["sessions_today"] = self.state["sessions_today"]
                self.cfg["total_sessions"] = int(self.cfg.get("total_sessions", 0)) + 1
                save_config(self.cfg_path, self.cfg)
            if self.cfg.get("notify", True) and not self.demo:
                send_notify("pomo-desk", self.tr["notify_focus_done"])
            nxt = "long" if (self.state["cycle_done"] % self.state["cycles_before_long"] == 0) else "short"
            auto = bool(self.cfg.get("auto_start_break", False))
        else:
            if cur == "long":
                self.state["cycle_done"] = 0
            if self.cfg.get("notify", True) and not self.demo:
                send_notify("pomo-desk", self.tr["notify_break_done"])
            nxt = "focus"
            auto = bool(self.cfg.get("auto_start_focus", False))

        dur = self._phase_duration(nxt)
        self.state["phase"] = nxt
        self.state["duration"] = dur
        self.state["remaining"] = dur
        self.state["running"] = auto
        self._last_mono = time.monotonic()
        self._notify_badge()

    def _on_tick(self):
        self.state["tick"] += 1
        now = time.monotonic()
        dt = max(0.0, now - self._last_mono)
        self._last_mono = now
        if self.state["running"]:
            self.state["remaining"] -= dt
            if self.state["remaining"] <= 0.0:
                self._complete_phase()
        self.queue_draw()
        return True

    def _in_rect(self, x, y, r):
        return r[0] <= x <= r[0] + r[2] and r[1] <= y <= r[1] + r[3]

    def _on_press(self, _w, event):
        if event.button != 1:
            return False
        if "play" in self._hitboxes and self._in_rect(event.x, event.y, self._hitboxes["play"]):
            self.state["running"] = not self.state["running"]
            self._last_mono = time.monotonic()
            self.queue_draw()
            return True
        if "reset" in self._hitboxes and self._in_rect(event.x, event.y, self._hitboxes["reset"]):
            self.state["running"] = False
            self.state["remaining"] = self.state["duration"]
            self.queue_draw()
            return True
        if "skip" in self._hitboxes and self._in_rect(event.x, event.y, self._hitboxes["skip"]):
            self._complete_phase()
            self.queue_draw()
            return True
        return False

    def _on_motion(self, widget, event):
        gdk_win = widget.get_window()
        if gdk_win is None:
            return False
        over = any(self._in_rect(event.x, event.y, r) for r in self._hitboxes.values())
        name = "pointer" if over else "default"
        gdk_win.set_cursor(Gdk.Cursor.new_from_name(widget.get_display(), name))
        return False

    def _on_draw(self, _w, ctx):
        self._hitboxes = draw_pomo_body(ctx, self.get_allocated_width(), self.get_allocated_height(), self.state, self.tr)
        return True


class PomoDeskWidget(Gtk.Window):
    def __init__(self, cfg, cfg_path, demo=False):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.tr = POMO_I18N.get(cfg["language"], POMO_I18N["en"])
        self._dragging = False
        self._grab_x = 0.0
        self._grab_y = 0.0
        self._margin_left = int(cfg["margin_left"])
        self._margin_top = int(cfg["margin_top"])

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)
        self.set_app_paintable(True)
        self.set_decorated(False)
        self.set_resizable(False)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.BOTTOM)
        GtkLayerShell.set_namespace(self, APP_NAME)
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
        card.get_style_context().add_class("pm-card")

        hdr_ev = Gtk.EventBox()
        hdr_ev.set_visible_window(False)
        hdr_ev.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        hdr_ev.connect("button-press-event", self._on_hdr_press)
        hdr_ev.connect("motion-notify-event", self._on_hdr_motion)
        hdr_ev.connect("button-release-event", self._on_hdr_release)
        hdr_ev.connect("realize", lambda w: self._update_cursor(w))
        self._hdr_ev = hdr_ev

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        hdr.get_style_context().add_class("pm-header")
        for cls in ("pm-dot-r", "pm-dot-y", "pm-dot-g"):
            dot = Gtk.Box()
            dot.get_style_context().add_class("pm-dot")
            dot.get_style_context().add_class(cls)
            dot.set_valign(Gtk.Align.CENTER)
            hdr.pack_start(dot, False, False, 0)

        title = Gtk.Label(label=self.tr["title"])
        title.get_style_context().add_class("pm-title")
        title.set_margin_start(8)
        hdr.pack_start(title, False, False, 0)

        self.badge = Gtk.Label(label=self.tr["phase_focus"])
        self.badge.get_style_context().add_class("pm-badge")

        self.lock_icon = LockIcon(locked=cfg["locked"], size=14)
        self.lock_btn = Gtk.Button()
        self.lock_btn.get_style_context().add_class("pm-lock-btn")
        self.lock_btn.set_focus_on_click(False)
        self.lock_btn.add(self.lock_icon)
        self.lock_btn.set_tooltip_text(self.tr["unlock_tip"] if cfg["locked"] else self.tr["lock_tip"])
        self.lock_btn.connect("clicked", self._on_toggle_lock)

        hdr.pack_end(self.badge, False, False, 0)
        hdr.pack_end(self.lock_btn, False, False, 2)
        hdr_ev.add(hdr)

        canvas = PomoCanvas(cfg, cfg_path, self.tr, demo=demo, on_phase_change=self._update_badge)
        card.pack_start(hdr_ev, False, False, 0)
        card.pack_start(canvas, False, False, 0)
        self.add(card)

    def _update_badge(self, phase):
        ctx = self.badge.get_style_context()
        ctx.remove_class("pm-badge-break")
        ctx.remove_class("pm-badge-long")
        if phase == "short":
            ctx.add_class("pm-badge-break")
            self.badge.set_text(self.tr["phase_short"])
        elif phase == "long":
            ctx.add_class("pm-badge-long")
            self.badge.set_text(self.tr["phase_long"])
        else:
            self.badge.set_text(self.tr["phase_focus"])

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
        self._update_cursor(self._hdr_ev)
        save_config(self.cfg_path, self.cfg)

    def _switch_to_top_left_anchor(self):
        display = self.get_display()
        gdk_win = self.get_window()
        mon = display.get_monitor_at_window(gdk_win) if gdk_win else display.get_monitor(0)
        geo = mon.get_geometry()
        alloc = self.get_allocation()
        anchor = self.cfg["anchor"]
        cur_x = int(self.cfg["margin_left"]) if "left" in anchor else max(0, geo.width - alloc.width - int(self.cfg["margin_right"]))
        cur_y = int(self.cfg["margin_top"]) if "top" in anchor else max(0, geo.height - alloc.height - int(self.cfg["margin_bottom"]))
        self._margin_left, self._margin_top = cur_x, cur_y
        self.cfg["anchor"] = "top-left"
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, False)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, False)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.BOTTOM, 0)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 0)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, cur_x)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, cur_y)

    def _on_hdr_press(self, _w, event):
        if event.button != 1 or self.cfg["locked"]:
            return False
        self._switch_to_top_left_anchor()
        self._dragging = True
        self._grab_x, self._grab_y = event.x, event.y
        gdk_win = self._hdr_ev.get_window()
        if gdk_win:
            gdk_win.set_cursor(Gdk.Cursor.new_from_name(self._hdr_ev.get_display(), "grabbing"))
        return True

    def _on_hdr_motion(self, _w, event):
        if not self._dragging:
            return False
        display = self.get_display()
        gdk_win = self.get_window()
        mon = display.get_monitor_at_window(gdk_win) if gdk_win else display.get_monitor(0)
        geo = mon.get_geometry()
        alloc = self.get_allocation()
        nx = max(0, min(max(0, geo.width - alloc.width), round(self._margin_left + (event.x - self._grab_x))))
        ny = max(0, min(max(0, geo.height - alloc.height), round(self._margin_top + (event.y - self._grab_y))))
        if nx != self._margin_left or ny != self._margin_top:
            self._margin_left, self._margin_top = nx, ny
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, nx)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, ny)
        return True

    def _on_hdr_release(self, _w, _e):
        if not self._dragging:
            return False
        self._dragging = False
        self.cfg["margin_left"] = int(self._margin_left)
        self.cfg["margin_top"] = int(self._margin_top)
        self.cfg["margin_bottom"] = 0
        self.cfg["margin_right"] = 0
        save_config(self.cfg_path, self.cfg)
        self._update_cursor(self._hdr_ev)
        return True


def main():
    parser = argparse.ArgumentParser(description="Pomo Desk Wayland widget")
    parser.add_argument("--demo", action="store_true", help="Show demo state for previews")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang

    replace_previous_instance()
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())

    win = PomoDeskWidget(cfg, cfg_path, demo=args.demo)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
