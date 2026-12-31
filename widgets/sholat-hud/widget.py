#!/usr/bin/env python3
"""Sholat HUD — Daily prayer schedule & countdown widget for Wayland (Aladhan API + auto location)."""

import argparse
import math
import os
import shutil
import signal
import subprocess
import sys
import threading
from datetime import date, datetime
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
from shared.i18n import SHOLAT_I18N  # noqa: E402
from shared.prayer import (  # noqa: E402
    PRAYER_KEYS,
    compute_next_prayer,
    fetch_prayer_times,
    load_today_cache,
)

APP_NAME = "sholat-hud"
PID_FILE = Path.home() / ".cache" / "sholat-hud.pid"

DEFAULT_CONFIG = {
    "language": "en",
    "city": "",
    "country": "",
    "latitude": None,
    "longitude": None,
    "method": "auto",
    "notify": True,
    "notify_before_minutes": 5,
    "notify_sound": False,
    "anchor": "bottom-right",
    "margin_bottom": 42,
    "margin_right": 42,
    "margin_left": 42,
    "margin_top": 42,
    "width": 560,
    "opacity": 0.42,
    "locked": False,
}

C_LAV = (0.769, 0.710, 0.992)
C_MINT = (0.580, 0.886, 0.835)
C_PEACH = (0.961, 0.663, 0.498)
C_ROSE = (0.953, 0.545, 0.659)
C_TEXT = (0.960, 0.941, 1.000)
C_MUTED = (0.655, 0.635, 0.733)
C_TRACK = (0.192, 0.173, 0.275)


def round_rect(ctx, x, y, w, h, r):
    ctx.new_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def send_notify(title, body):
    if shutil.which("notify-send") is None:
        return
    try:
        subprocess.Popen(
            ["notify-send", "-a", "sholat-hud", title, body],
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

.sh-card {{
    background-color: rgba(22, 19, 34, {opacity:.2f});
    border: 1px solid rgba(196, 181, 253, 0.24);
    border-radius: 20px;
    padding: 0;
}}

.sh-header {{
    padding: 9px 16px 7px 16px;
    border-bottom: 1px solid rgba(196, 181, 253, 0.14);
}}

.sh-dot {{
    border-radius: 999px;
    min-width: 9px;
    min-height: 9px;
}}

.sh-dot-r {{ background-color: #f38ba8; }}
.sh-dot-y {{ background-color: #f5a97f; }}
.sh-dot-g {{ background-color: #94e2d5; }}

.sh-title {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #a7a2bb;
}}

.sh-badge {{
    font-family: "JetBrains Mono", monospace;
    font-size: 9px;
    font-weight: 700;
    color: #f5a97f;
    background-color: rgba(245, 169, 127, 0.14);
    border: 1px solid rgba(245, 169, 127, 0.34);
    border-radius: 999px;
    padding: 1px 8px;
    letter-spacing: 0.6px;
}}

.sh-lock-btn {{
    background: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 7px;
    min-width: 22px;
    min-height: 20px;
    padding: 2px;
    box-shadow: none;
}}

.sh-lock-btn:hover {{
    background-color: rgba(196, 181, 253, 0.14);
    border-color: rgba(196, 181, 253, 0.28);
}}
"""


def fmt_hms(seconds):
    s = max(0, int(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}"


def draw_crescent_star(ctx, cx, cy, r, col):
    """Crisp vector crescent moon + 4-point star (no font glyphs)."""
    ctx.save()
    glow = cairo.RadialGradient(cx, cy, 2, cx, cy, r * 2.2)
    glow.add_color_stop_rgba(0, *col, 0.24)
    glow.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(glow)
    ctx.arc(cx, cy, r * 2.2, 0, 2 * math.pi)
    ctx.fill()

    # Push group so cutout stays transparent over glass
    ctx.push_group()
    ctx.set_source_rgba(*col, 0.92)
    ctx.new_path()
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.new_path()
    ctx.arc(cx + r * 0.42, cy - r * 0.22, r * 0.84, 0, 2 * math.pi)
    ctx.fill()
    ctx.pop_group_to_source()
    ctx.paint()

    # Small 4-point star (cubic Bezier for PyCairo)
    sx, sy, sr = cx + r * 0.58, cy - r * 0.42, r * 0.36
    k = sr * 0.16
    ctx.set_source_rgba(*C_LAV, 0.95)
    ctx.new_path()
    ctx.move_to(sx, sy - sr)
    ctx.curve_to(sx + k, sy - k, sx + k, sy - k, sx + sr, sy)
    ctx.curve_to(sx + k, sy + k, sx + k, sy + k, sx, sy + sr)
    ctx.curve_to(sx - k, sy + k, sx - k, sy + k, sx - sr, sy)
    ctx.curve_to(sx - k, sy - k, sx - k, sy - k, sx, sy - sr)
    ctx.close_path()
    ctx.fill()
    ctx.restore()


def draw_sholat_body(ctx, w, h, data, status, tr, now_dt=None):
    """Reusable pure-PyCairo renderer (used by widget.py and demo GIF generator)."""
    if not data:
        msg = tr["offline"] if status == "error" else tr["loading"]
        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(11.5)
        ext = ctx.text_extents(msg)
        col = C_ROSE if status == "error" else C_MUTED
        ctx.set_source_rgba(*col, 0.95)
        ctx.move_to((w - ext.width) / 2.0, h / 2.0 + 4)
        ctx.show_text(msg)
        return

    timings = data["timings"]
    _prev_k, next_k, rem_s, prog, next_time = compute_next_prayer(timings, now=now_dt)
    next_name = tr["prayers"][next_k]
    next_idx = PRAYER_KEYS.index(next_k)

    # Subtle crescent ornament neatly above countdown
    draw_crescent_star(ctx, w - 38, 22, 10.5, C_PEACH)

    # Left hero: eyebrow + next prayer name + time + Hijri date
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(8.5)
    ctx.set_source_rgba(*C_LAV, 0.85)
    ctx.move_to(22, 26)
    ctx.show_text(tr["next_prayer"])

    ctx.set_font_size(24.0)
    ctx.set_source_rgba(*C_PEACH, 0.98)
    ctx.move_to(20, 56)
    ctx.show_text(next_name.upper())
    ne = ctx.text_extents(next_name.upper())
    ctx.set_font_size(16.0)
    ctx.set_source_rgba(*C_TEXT, 0.88)
    ctx.move_to(20 + ne.width + 14, 54)
    ctx.show_text(next_time)

    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(9.5)
    ctx.set_source_rgba(*C_MUTED, 0.92)
    hijri_txt = data["hijri"]
    if data.get("from_cache"):
        hijri_txt = f"{hijri_txt}  [{tr['cache_tag']}]"
    ctx.move_to(22, 76)
    ctx.show_text(hijri_txt)

    # Right hero: countdown + progress bar
    cd_txt = f"- {fmt_hms(rem_s)}"
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(22.0)
    ce = ctx.text_extents(cd_txt)
    ctx.set_source_rgba(*C_MINT, 0.98)
    ctx.move_to(w - 22 - ce.width, 62)
    ctx.show_text(cd_txt)

    bar_w = 196
    bar_x = w - 22 - bar_w
    bar_y = 72
    round_rect(ctx, bar_x, bar_y, bar_w, 5.5, 2.75)
    ctx.set_source_rgba(*C_TRACK, 0.90)
    ctx.fill()
    fill_w = max(6.0, bar_w * prog)
    round_rect(ctx, bar_x, bar_y, fill_w, 5.5, 2.75)
    grad = cairo.LinearGradient(bar_x, bar_y, bar_x + bar_w, bar_y)
    grad.add_color_stop_rgb(0.0, *C_LAV)
    grad.add_color_stop_rgb(1.0, *C_MINT)
    ctx.set_source(grad)
    ctx.fill()

    # Lower row: 5 prayer tiles
    pad_x = 18
    gap = 8
    tile_w = (w - pad_x * 2 - gap * 4) / 5.0
    tile_y = 96
    tile_h = 62

    for i, key in enumerate(PRAYER_KEYS):
        tx = pad_x + i * (tile_w + gap)
        is_next = (i == next_idx)
        is_past = (i < next_idx) and not (next_k == "Fajr" and (now_dt or datetime.now()).hour >= 18)
        round_rect(ctx, tx, tile_y, tile_w, tile_h, 12)
        if is_next:
            ctx.set_source_rgba(*C_LAV, 0.16)
            ctx.fill_preserve()
            ctx.set_source_rgba(*C_LAV, 0.72)
            ctx.set_line_width(1.2)
            ctx.stroke()
        else:
            ctx.set_source_rgba(*C_TRACK, 0.42 if is_past else 0.62)
            ctx.fill_preserve()
            ctx.set_source_rgba(*C_LAV, 0.10 if is_past else 0.20)
            ctx.set_line_width(1.0)
            ctx.stroke()

        alpha = 0.50 if is_past else 0.96
        pname = tr["prayers"][key]
        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if is_next else cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(9.5)
        pe = ctx.text_extents(pname)
        ctx.set_source_rgba(*(C_LAV if is_next else C_MUTED), 0.98 if is_next else alpha)
        ctx.move_to(tx + (tile_w - pe.width) / 2.0, tile_y + 23)
        ctx.show_text(pname)

        ptime = timings[key]
        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(13.0)
        te = ctx.text_extents(ptime)
        ctx.set_source_rgba(*C_TEXT, 1.0 if is_next else alpha)
        ctx.move_to(tx + (tile_w - te.width) / 2.0, tile_y + 45)
        ctx.show_text(ptime)

    # Subtle sunrise footer
    sr_txt = f"{tr['sunrise']} {timings['Sunrise']}"
    ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(8.6)
    se = ctx.text_extents(sr_txt)
    ctx.set_source_rgba(*C_MUTED, 0.78)
    ctx.move_to(w - 22 - se.width, h - 11)
    ctx.show_text(sr_txt)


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


class SholatHudWidget(Gtk.Window):
    def __init__(self, cfg, cfg_path, demo=False):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.demo = demo
        self.tr = SHOLAT_I18N.get(cfg["language"], SHOLAT_I18N["en"])
        self._dragging = False
        self._grab_x = 0.0
        self._grab_y = 0.0
        self._margin_left = int(cfg["margin_left"])
        self._margin_top = int(cfg["margin_top"])
        self._last_fetch_date = None
        self._notified_keys = set()

        if demo:
            self.data = {
                "city": "Jakarta",
                "method_label": "KEMENAG",
                "hijri": "23 Rajab 1448 H",
                "from_cache": False,
                "timings": {
                    "Fajr": "04:17",
                    "Sunrise": "05:42",
                    "Dhuhr": "11:56",
                    "Asr": "15:23",
                    "Maghrib": "18:10",
                    "Isha": "19:26",
                },
            }
            self.status = "ok"
        else:
            self.data = load_today_cache(
                city=cfg["city"],
                country=cfg["country"],
                method_cfg=cfg["method"],
                lat=cfg["latitude"],
                lon=cfg["longitude"],
            )
            self.status = "ok" if self.data else "loading"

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
        card.get_style_context().add_class("sh-card")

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
        hdr.get_style_context().add_class("sh-header")
        for cls in ("sh-dot-r", "sh-dot-y", "sh-dot-g"):
            dot = Gtk.Box()
            dot.get_style_context().add_class("sh-dot")
            dot.get_style_context().add_class(cls)
            dot.set_valign(Gtk.Align.CENTER)
            hdr.pack_start(dot, False, False, 0)

        self.title_lbl = Gtk.Label(label=self._format_title())
        self.title_lbl.get_style_context().add_class("sh-title")
        self.title_lbl.set_margin_start(8)
        hdr.pack_start(self.title_lbl, False, False, 0)

        self.badge = Gtk.Label(label=self.data["method_label"] if self.data else "AUTO")
        self.badge.get_style_context().add_class("sh-badge")

        self.lock_icon = LockIcon(locked=cfg["locked"], size=14)
        self.lock_btn = Gtk.Button()
        self.lock_btn.get_style_context().add_class("sh-lock-btn")
        self.lock_btn.set_focus_on_click(False)
        self.lock_btn.add(self.lock_icon)
        self.lock_btn.set_tooltip_text(self.tr["unlock_tip"] if cfg["locked"] else self.tr["lock_tip"])
        self.lock_btn.connect("clicked", self._on_toggle_lock)

        hdr.pack_end(self.badge, False, False, 0)
        hdr.pack_end(self.lock_btn, False, False, 2)
        hdr_ev.add(hdr)

        self.canvas = Gtk.DrawingArea()
        self.canvas.set_size_request(int(cfg["width"]), 186)
        self.canvas.connect("draw", self._on_draw)

        card.pack_start(hdr_ev, False, False, 0)
        card.pack_start(self.canvas, False, False, 0)
        self.add(card)

        if not demo:
            self._fetch_async()
        GLib.timeout_add(1000, self._on_tick)

    def _format_title(self):
        if self.data and self.data.get("city"):
            return f"{self.tr['title']} — {self.data['city']}"
        return f"{self.tr['title']} — {self.cfg['city'] or self.tr['auto_loc']}"

    def _fetch_async(self):
        self._last_fetch_date = date.today().isoformat()

        def worker():
            try:
                res = fetch_prayer_times(
                    city=self.cfg["city"],
                    country=self.cfg["country"],
                    method_cfg=self.cfg["method"],
                    lat=self.cfg["latitude"],
                    lon=self.cfg["longitude"],
                )
                GLib.idle_add(self._on_fetch_done, res, None)
            except (OSError, ValueError, KeyError) as exc:
                GLib.idle_add(self._on_fetch_done, None, str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_fetch_done(self, res, _err):
        if res:
            self.data = res
            self.status = "ok"
            self.title_lbl.set_text(self._format_title())
            self.badge.set_text(res["method_label"])
        elif not self.data:
            self.status = "error"
        self.canvas.queue_draw()
        return False

    def _check_notifications(self):
        if not self.data or not self.cfg.get("notify", True) or self.demo:
            return
        _prev_k, next_k, rem_s, _prog, next_time = compute_next_prayer(self.data["timings"])
        today = date.today().isoformat()
        before_m = int(self.cfg.get("notify_before_minutes", 5))
        pname = self.tr["prayers"][next_k]

        if before_m > 0 and (before_m * 60 - 2) <= rem_s <= (before_m * 60 + 2):
            key = (today, next_k, "before")
            if key not in self._notified_keys:
                self._notified_keys.add(key)
                send_notify("sholat-hud", self.tr["notify_before"].format(name=pname, mins=before_m, time=next_time))

        if rem_s <= 2.0:
            key = (today, next_k, "now")
            if key not in self._notified_keys:
                self._notified_keys.add(key)
                send_notify("sholat-hud", self.tr["notify_now"].format(name=pname, time=next_time))

    def _on_tick(self):
        if not self.demo and self._last_fetch_date != date.today().isoformat():
            self._fetch_async()
        self._check_notifications()
        self.canvas.queue_draw()
        return True

    def _on_draw(self, widget, ctx):
        now_dt = datetime(2027, 1, 1, 15, 55, 22) if self.demo else None
        draw_sholat_body(ctx, widget.get_allocated_width(), widget.get_allocated_height(), self.data, self.status, self.tr, now_dt=now_dt)
        return True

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
    parser = argparse.ArgumentParser(description="Sholat HUD Wayland widget")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample schedule")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    parser.add_argument("--city", help="Override city from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang
    if args.city:
        cfg["city"] = args.city

    replace_previous_instance()
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())

    win = SholatHudWidget(cfg, cfg_path, demo=args.demo)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
