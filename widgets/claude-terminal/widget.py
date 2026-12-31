#!/usr/bin/env python3
"""Claude Terminal — Standalone animated Clawd mascot & sysinfo widget for Wayland."""

import argparse
import json
import math
import os
import signal
import sys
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
from shared.i18n import CLAUDE_I18N  # noqa: E402
from shared.sysinfo import (  # noqa: E402
    get_claude_version,
    get_kernel,
    get_network_info,
    get_os_name,
    get_power_label,
    get_shell,
    get_user_host,
    get_wm_name,
)

APP_NAME = "claude-terminal"
PID_FILE = Path.home() / ".cache" / "claude-terminal.pid"

DEFAULT_CONFIG = {
    "language": "en",
    "anchor": "bottom-left",
    "margin_top": 42,
    "margin_bottom": 42,
    "margin_left": 42,
    "margin_right": 42,
    "width": 648,
    "opacity": 0.42,
    "fps_ms": 220,
    "show_sysinfo": True,
    "locked": False,
}


def build_css(opacity):
    return f"""
window {{
    background-color: transparent;
}}

.cl-card {{
    background-color: rgba(22, 19, 34, {opacity:.2f});
    border: 1px solid rgba(196, 181, 253, 0.24);
    border-radius: 20px;
    padding: 0;
}}

.cl-header {{
    padding: 10px 18px 8px 18px;
    border-bottom: 1px solid rgba(196, 181, 253, 0.14);
}}

.cl-dot {{
    border-radius: 999px;
    min-width: 9px;
    min-height: 9px;
}}

.cl-dot-r {{ background-color: #f38ba8; }}
.cl-dot-y {{ background-color: #f5a97f; }}
.cl-dot-g {{ background-color: #94e2d5; }}

.cl-title {{
    font-family: "JetBrains Mono", monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #a7a2bb;
}}

.cl-badge {{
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

.cl-lock-btn {{
    background: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 7px;
    min-width: 22px;
    min-height: 20px;
    padding: 2px;
    box-shadow: none;
}}

.cl-lock-btn:hover {{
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


def round_rect_path(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


class LockIcon(Gtk.DrawingArea):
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


class ClawdCanvas(Gtk.DrawingArea):
    MODES = ["WALK", "THINK", "WAVE", "SLEEP"]
    SWATCHES = [
        (49, 44, 70),
        (196, 181, 253),
        (245, 169, 127),
        (148, 226, 213),
        (249, 226, 175),
        (243, 139, 168),
    ]

    def __init__(self, tr, fps_ms, show_sysinfo, demo, width_px, on_mode_change):
        super().__init__()
        self.set_size_request(width_px, 172)
        self.tr = tr
        self.show_sysinfo = show_sysinfo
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
            self.cli_ver = "2.1.353 (Claude Code)"
            self.kernel = "6.18.x-generic"
            self.shell_name = "zsh"
            self.ssid = "HomeWiFi-5G"
            self.ip_addr = "192.168.1.42"
            self.power_label = tr["not_charging"]
        else:
            self.user_host = get_user_host()
            self.os_name = get_os_name()
            self.wm_ver = get_wm_name()
            self.cli_ver = get_claude_version(tr["cli_missing"])
            self.kernel = get_kernel()
            self.shell_name = get_shell()
            self.ssid = tr["offline"]
            self.ip_addr = "—"
            self.power_label = "—"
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
        self.ssid, self.ip_addr = get_network_info(self.tr["offline"])
        self.power_label = get_power_label(self.tr["not_charging"])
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
        if self.show_sysinfo:
            self.queue_draw_area(0, 0, 212, h)
            self.queue_draw_area(0, max(0, h - 28), w, 28)
        else:
            self.queue_draw()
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

        def dpx(gx, gy, col=body, rw=1, rh=1):
            ctx.set_source_rgba(*col)
            ctx.rectangle(ox + gx * px, oy + gy * px, rw * px, rh * px)
            ctx.fill()

        dpx(1, 0, hi, 9, 1)
        dpx(1, 1, body, 9, 4)
        dpx(1, 5, sh, 9, 1)

        if mode == "WAVE":
            ly = 1 if (t % 4 in (1, 2)) else 2
            ry = 2 if (t % 4 in (1, 2)) else 1
            dpx(0, ly, body, 1, 2)
            dpx(10, ry, body, 1, 2)
        else:
            dpx(0, 2, body, 1, 2)
            dpx(10, 2, body, 1, 2)

        if mode == "WALK" and (t % 4 in (0, 1)):
            dpx(2, 6, sh, 1, 2); dpx(4, 6, sh, 1, 1)
            dpx(6, 6, sh, 1, 2); dpx(8, 6, sh, 1, 1)
        elif mode == "WALK":
            dpx(2, 6, sh, 1, 1); dpx(4, 6, sh, 1, 2)
            dpx(6, 6, sh, 1, 1); dpx(8, 6, sh, 1, 2)
        else:
            dpx(2, 6, sh, 1, 2); dpx(4, 6, sh, 1, 2)
            dpx(6, 6, sh, 1, 2); dpx(8, 6, sh, 1, 2)

        blink = (mode != "SLEEP") and (t % 22 == 0)
        if mode == "SLEEP" or blink:
            ctx.set_source_rgba(*eye)
            ctx.rectangle(ox + 3 * px, oy + 2.6 * px, px, 2.5)
            ctx.rectangle(ox + 7 * px, oy + 2.6 * px, px, 2.5)
            ctx.fill()
        else:
            dpx(3, 2, eye, 1, 2)
            dpx(7, 2, eye, 1, 2)

        ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        if mode == "THINK":
            word = self.tr["think_words"][(t // 16) % len(self.tr["think_words"])]
            ctx.set_font_size(10.5)
            ext = ctx.text_extents(word)
            sx = cx - (14 + ext.width) / 2
            angle = t * 0.52
            ctx.set_source_rgba(196 / 255, 181 / 255, 253 / 255, 0.98)
            ctx.set_line_width(1.6)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for k in range(6):
                a_r = angle + k * (math.pi / 3.0)
                ctx.new_path()
                ctx.move_to(sx + 4 + math.cos(a_r) * 1.4, oy - 20 + math.sin(a_r) * 1.4)
                ctx.line_to(sx + 4 + math.cos(a_r) * 5.0, oy - 20 + math.sin(a_r) * 5.0)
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
        floor_y = h - 42

        if self.show_sysinfo:
            stage_l, stage_r = 18, 198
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
            ctx.move_to(rx, 25)
            ctx.show_text(self.user_host)

            ext_u = ctx.text_extents(self.user_host)
            ctx.new_path()
            ctx.set_source_rgba(245 / 255, 169 / 255, 127 / 255, 0.55)
            ctx.set_line_width(1.0)
            ctx.move_to(rx, 30)
            ctx.line_to(rx + ext_u.width, 30)
            ctx.stroke()

            sx = w - 146
            for i, rgb in enumerate(self.SWATCHES):
                round_rect_path(ctx, sx + i * 21, 16, 15, 9, 3)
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
                ("Power", self.power_label),
            ]
            y = 45
            for key, val in rows:
                ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(9.5)
                ctx.set_source_rgba(148 / 255, 226 / 255, 213 / 255, 0.95)
                ctx.move_to(rx, y)
                ctx.show_text(f"{key:<7}")

                ctx.select_font_face("JetBrains Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                ctx.set_source_rgba(236 / 255, 233 / 255, 248 / 255, 0.94)
                ctx.move_to(rx + 56, y)
                ctx.show_text(val if len(val) <= 34 else val[:33] + "…")
                y += 13.5
        else:
            cx = 60 + (w - 120) * self.pos_x
            self._draw_clawd(ctx, cx, floor_y)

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
        ctx.set_source_rgba(236 / 255, 233 / 255, 248 / 255, 0.86)
        cmd = f"claude --{self.mode.lower()}"
        ctx.move_to(32, h - 10)
        ctx.show_text(cmd)

        if (self.tick // 3) % 2 == 0:
            ext_c = ctx.text_extents(cmd)
            ctx.set_source_rgba(245 / 255, 169 / 255, 127 / 255, 0.95)
            ctx.rectangle(36 + ext_c.x_advance, h - 20, 6.5, 12)
            ctx.fill()

        hint = self.tr["hint"]
        ctx.set_font_size(9.5)
        ext_h = ctx.text_extents(hint)
        ctx.set_source_rgba(148 / 255, 143 / 255, 168 / 255, 0.72)
        ctx.move_to(w - 18 - ext_h.width - ext_h.x_bearing, h - 10)
        ctx.show_text(hint)


class ClaudeTerminalWidget(Gtk.Window):
    def __init__(self, cfg, cfg_path, demo=False):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.tr = CLAUDE_I18N.get(cfg["language"], CLAUDE_I18N["en"])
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
        GtkLayerShell.set_namespace(self, "claude-terminal-widget")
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
        card.get_style_context().add_class("cl-card")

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
        hdr.get_style_context().add_class("cl-header")
        for cls in ("cl-dot-r", "cl-dot-y", "cl-dot-g"):
            dot = Gtk.Box()
            dot.get_style_context().add_class("cl-dot")
            dot.get_style_context().add_class(cls)
            dot.set_valign(Gtk.Align.CENTER)
            hdr.pack_start(dot, False, False, 0)

        title = Gtk.Label(label=self.tr["title"])
        title.get_style_context().add_class("cl-title")
        title.set_margin_start(8)
        hdr.pack_start(title, False, False, 0)

        self.badge = Gtk.Label(label="WALK")
        self.badge.get_style_context().add_class("cl-badge")

        self.lock_icon = LockIcon(locked=cfg["locked"], size=14)
        self.lock_btn = Gtk.Button()
        self.lock_btn.get_style_context().add_class("cl-lock-btn")
        self.lock_btn.set_focus_on_click(False)
        self.lock_btn.add(self.lock_icon)
        self.lock_btn.set_tooltip_text(self.tr["unlock_tip"] if cfg["locked"] else self.tr["lock_tip"])
        self.lock_btn.connect("clicked", self._on_toggle_lock)

        hdr.pack_end(self.badge, False, False, 0)
        hdr.pack_end(self.lock_btn, False, False, 2)
        hdr_ev.add(hdr)

        canvas = ClawdCanvas(
            tr=self.tr,
            fps_ms=cfg["fps_ms"],
            show_sysinfo=cfg["show_sysinfo"],
            demo=demo,
            width_px=int(cfg["width"]),
            on_mode_change=lambda m: self.badge.set_text(m),
        )
        card.pack_start(hdr_ev, False, False, 0)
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

    def _on_hdr_press(self, _widget, event):
        if event.button != 1 or self.cfg["locked"]:
            return False
        self._switch_to_top_left_anchor()
        self._dragging = True
        self._grab_x, self._grab_y = event.x, event.y
        gdk_win = self._hdr_ev.get_window()
        if gdk_win:
            gdk_win.set_cursor(Gdk.Cursor.new_from_name(self._hdr_ev.get_display(), "grabbing"))
        return True

    def _on_hdr_motion(self, _widget, event):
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

    def _on_hdr_release(self, _widget, _event):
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
    parser = argparse.ArgumentParser(description="Claude Terminal Wayland widget")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample values")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang
    if cfg["language"] not in CLAUDE_I18N:
        cfg["language"] = "en"
    cfg["opacity"] = max(0.05, min(1.0, float(cfg["opacity"])))
    cfg["fps_ms"] = max(80, min(1000, int(cfg["fps_ms"])))
    cfg["locked"] = bool(cfg.get("locked", False))

    replace_previous_instance()
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())
    win = ClaudeTerminalWidget(cfg, cfg_path, demo=args.demo)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
