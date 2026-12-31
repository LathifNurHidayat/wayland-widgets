#!/usr/bin/env python3
"""Pomo Desk — Cross-platform PySide6 edition (Windows 10/11 & Linux X11/GNOME)."""

import argparse
import math
import os
import shutil
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QFont, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QApplication, QWidget

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.config import load_config, save_config  # noqa: E402
from shared.i18n import POMO_I18N  # noqa: E402

APP_NAME = "pomo-desk"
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
    "x": 86,
    "y": 72,
    "width": 520,
    "opacity": 0.56,
    "fps_ms": 240,
    "locked": False,
    "sessions_date": "",
    "sessions_today": 0,
    "total_sessions": 0,
}

C_LAV = QColor(196, 181, 253)
C_MINT = QColor(148, 226, 213)
C_PEACH = QColor(245, 169, 127)
C_AMBER = QColor(249, 226, 175)
C_TEXT = QColor(245, 240, 255)
C_MUTED = QColor(167, 162, 187)
C_TRACK = QColor(49, 44, 70)
C_POT = QColor(200, 113, 87)
C_POT_HI = QColor(235, 149, 115)
C_POT_SH = QColor(142, 76, 59)
C_SOIL = QColor(53, 40, 52)
C_STEM = QColor(96, 190, 158)
C_LEAF = QColor(148, 226, 213)
C_LEAF_DK = QColor(77, 160, 142)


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


def send_notify_linux(title, body):
    if os.name == "nt" or shutil.which("notify-send") is None:
        return
    try:
        subprocess.Popen(
            ["notify-send", "-a", "pomo-desk", title, body],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        pass


class PomoDeskQtWidget(QWidget):
    def __init__(self, cfg, cfg_path, demo=False):
        super().__init__()
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.demo = demo
        self.tr = POMO_I18N.get(cfg["language"], POMO_I18N["en"])

        self.card_w = int(cfg.get("width", 520))
        self.hdr_h = 34
        self.body_h = 176
        self.card_h = self.hdr_h + self.body_h
        self.opacity = max(0.08, min(1.0, float(cfg.get("opacity", 0.56))))
        self.locked = bool(cfg.get("locked", False))

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnBottomHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setFixedSize(self.card_w, self.card_h)
        self.move(int(cfg.get("x", 86)), int(cfg.get("y", 72)))

        self._dragging = False
        self._drag_offset = QPoint(0, 0)
        self.lock_rect = QRectF(self.card_w - 118, 7, 22, 20)
        self.play_rect = QRectF()
        self.reset_rect = QRectF()
        self.skip_rect = QRectF()

        self.tick = 0
        self._last_mono = time.monotonic()
        self._roll_daily_counter()

        if demo:
            self.phase = "focus"
            self.running = True
            self.duration = 25 * 60.0
            self.remaining = 18 * 60.0 + 42.0
            self.cycle_done = 2
            self.sessions_today = 2
        else:
            self.phase = "focus"
            self.running = False
            self.duration = self._phase_duration("focus")
            self.remaining = self.duration
            self.cycle_done = 0
            self.sessions_today = int(cfg.get("sessions_today", 0))

        self.cycles_total = max(1, int(cfg.get("cycles_before_long", 4)))
        self.daily_goal = max(1, int(cfg.get("daily_goal", 8)))

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(max(80, min(1000, int(cfg.get("fps_ms", 240)))))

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

    def _complete_phase(self):
        self._roll_daily_counter()
        if self.phase == "focus":
            self.sessions_today += 1
            self.cycle_done += 1
            if not self.demo:
                self.cfg["sessions_today"] = self.sessions_today
                self.cfg["total_sessions"] = int(self.cfg.get("total_sessions", 0)) + 1
                save_config(self.cfg_path, self.cfg)
                if self.cfg.get("notify", True):
                    send_notify_linux("pomo-desk", self.tr["notify_focus_done"])
                if self.cfg.get("notify_sound", False):
                    QApplication.beep()
            nxt = "long" if (self.cycle_done % self.cycles_total == 0) else "short"
            auto = bool(self.cfg.get("auto_start_break", False))
        else:
            if self.phase == "long":
                self.cycle_done = 0
            if not self.demo:
                if self.cfg.get("notify", True):
                    send_notify_linux("pomo-desk", self.tr["notify_break_done"])
                if self.cfg.get("notify_sound", False):
                    QApplication.beep()
            nxt = "focus"
            auto = bool(self.cfg.get("auto_start_focus", False))

        self.phase = nxt
        self.duration = self._phase_duration(nxt)
        self.remaining = self.duration
        self.running = auto
        self._last_mono = time.monotonic()

    def _on_tick(self):
        self.tick += 1
        now = time.monotonic()
        dt = max(0.0, now - self._last_mono)
        self._last_mono = now
        if self.running:
            self.remaining -= dt
            if self.remaining <= 0.0:
                self._complete_phase()
        self.update()

    def _save_state(self):
        pos = self.pos()
        self.cfg["x"] = int(pos.x())
        self.cfg["y"] = int(pos.y())
        self.cfg["locked"] = self.locked
        save_config(self.cfg_path, self.cfg)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pt = event.position()
        if self.lock_rect.contains(pt):
            self.locked = not self.locked
            self._save_state()
            self.update()
            return
        if pt.y() <= self.hdr_h:
            if not self.locked:
                self._dragging = True
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))
            return
        if self.play_rect.contains(pt):
            self.running = not self.running
            self._last_mono = time.monotonic()
            self.update()
        elif self.reset_rect.contains(pt):
            self.running = False
            self.remaining = self.duration
            self.update()
        elif self.skip_rect.contains(pt):
            self._complete_phase()
            self.update()

    def mouseMoveEvent(self, event):
        pt = event.position()
        if self._dragging:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            return
        if self.lock_rect.contains(pt) or self.play_rect.contains(pt) or self.reset_rect.contains(pt) or self.skip_rect.contains(pt):
            self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        elif pt.y() <= self.hdr_h and not self.locked:
            self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
        else:
            self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))

    def mouseReleaseEvent(self, _event):
        if self._dragging:
            self._dragging = False
            self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
            self._save_state()

    def _draw_lock_icon(self, p):
        r = self.lock_rect
        col = QColor(196, 181, 253, 245) if self.locked else QColor(148, 143, 168, 210)
        p.setPen(QPen(col, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = r.center().x(), r.center().y()
        sh = QPainterPath()
        if self.locked:
            sh.arcMoveTo(QRectF(cx - 2.8, cy - 4.8, 5.6, 5.6), 180)
            sh.arcTo(QRectF(cx - 2.8, cy - 4.8, 5.6, 5.6), 180, -180)
            sh.lineTo(cx + 2.8, cy - 0.2)
            sh.moveTo(cx - 2.8, cy - 2.0)
            sh.lineTo(cx - 2.8, cy - 0.2)
        else:
            sh.arcMoveTo(QRectF(cx - 2.8, cy - 5.6, 5.6, 5.6), 180)
            sh.arcTo(QRectF(cx - 2.8, cy - 5.6, 5.6, 5.6), 180, -180)
            sh.moveTo(cx - 2.8, cy - 2.8)
            sh.lineTo(cx - 2.8, cy - 0.2)
        p.drawPath(sh)
        body = QRectF(cx - 4.2, cy - 0.6, 8.4, 5.8)
        if self.locked:
            p.setBrush(col)
            p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(body, 1.6, 1.6)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        progress = max(0.0, min(1.0, 1.0 - (max(0.0, self.remaining) / max(1.0, self.duration))))
        stage = stage_from_progress(self.phase, progress)
        accent = C_LAV if self.phase == "focus" else (C_MINT if self.phase == "short" else C_PEACH)
        phase_lbl = self.tr["phase_focus"] if self.phase == "focus" else (self.tr["phase_short"] if self.phase == "short" else self.tr["phase_long"])

        # Card background
        p.setPen(QPen(QColor(196, 181, 253, 62), 1.0))
        p.setBrush(QColor(22, 19, 34, int(self.opacity * 255)))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.card_w - 1, self.card_h - 1), 20, 20)

        # Header divider & dots
        p.setPen(QPen(QColor(196, 181, 253, 36), 1.0))
        p.drawLine(QPointF(1, self.hdr_h), QPointF(self.card_w - 1, self.hdr_h))
        for i, c in enumerate((QColor(243, 139, 168), QColor(245, 169, 127), QColor(148, 226, 213))):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawEllipse(QPointF(18 + i * 14, self.hdr_h / 2), 4.0, 4.0)

        p.setFont(QFont("JetBrains Mono", 9, QFont.Weight.DemiBold))
        p.setPen(C_MUTED)
        p.drawText(QRectF(62, 0, 220, self.hdr_h), Qt.AlignmentFlag.AlignVCenter, self.tr["title"])

        # Phase pill badge
        b_rect = QRectF(self.card_w - 92, 8, 76, 18)
        bg_c = QColor(accent.red(), accent.green(), accent.blue(), 38)
        bd_c = QColor(accent.red(), accent.green(), accent.blue(), 86)
        p.setPen(QPen(bd_c, 1.0))
        p.setBrush(bg_c)
        p.drawRoundedRect(b_rect, 9, 9)
        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
        p.setPen(accent)
        p.drawText(b_rect, Qt.AlignmentFlag.AlignCenter, phase_lbl[:11])
        self._draw_lock_icon(p)

        # Split line
        split_x = 184
        y0 = self.hdr_h
        p.setPen(QPen(QColor(196, 181, 253, 34), 1.0))
        p.drawLine(QPointF(split_x, y0 + 14), QPointF(split_x, self.card_h - 14))

        # Left panel: pixel-art growing plant
        pcx = split_x / 2.0
        floor_y = self.card_h - 24
        px = 5
        sway = int(round(math.sin(self.tick * 0.42) * 1.0)) if (self.running or self.phase != "focus") else 0

        halo_c = C_AMBER if stage == 4 else accent
        halo = QRadialGradient(QPointF(pcx, floor_y - 54), 58)
        halo.setColorAt(0.0, QColor(halo_c.red(), halo_c.green(), halo_c.blue(), 52 if (self.running or stage == 4) else 26))
        halo.setColorAt(1.0, QColor(halo_c.red(), halo_c.green(), halo_c.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QPointF(pcx, floor_y - 54), 58, 58)

        p.setBrush(QColor(10, 8, 18, 128))
        p.drawEllipse(QPointF(pcx, floor_y + 2), 34, 4.5)

        def pix(gx, gy, col, rw=1, rh=1, dx=0):
            p.fillRect(QRectF(round(pcx + gx * px + dx), round(floor_y + gy * px), rw * px, rh * px), col)

        pix(-6, -6, C_POT_HI, 12, 1); pix(-6, -5, C_POT, 12, 1)
        pix(-5, -4, C_POT, 10, 3); pix(-4, -1, C_POT_SH, 8, 1)
        pix(-5, -5, C_POT_HI, 1, 1); pix(-4, -4, C_POT_HI, 1, 2)
        pix(4, -4, C_POT_SH, 1, 3); pix(-5, -7, C_SOIL, 10, 1)

        if stage == 0:
            pix(-1, -8, C_AMBER, 2, 1); pix(0, -9, C_PEACH, 1, 1)
        elif stage == 1:
            pix(0, -9, C_STEM, 1, 2)
            pix(-2, -10, C_LEAF, 2, 1, dx=sway); pix(1, -10, C_LEAF, 2, 1, dx=sway)
            pix(-3, -11, C_LEAF_DK, 1, 1, dx=sway)
        elif stage == 2:
            pix(0, -12, C_STEM, 1, 5)
            pix(-3, -10, C_LEAF_DK, 3, 1, dx=sway); pix(-4, -11, C_LEAF, 2, 1, dx=sway)
            pix(1, -11, C_LEAF_DK, 3, 1, dx=sway); pix(2, -12, C_LEAF, 2, 1, dx=sway)
            pix(-2, -13, C_LEAF, 2, 1, dx=sway); pix(1, -14, C_LEAF, 2, 1, dx=sway)
        elif stage == 3:
            pix(0, -14, C_STEM, 1, 7)
            pix(-3, -10, C_LEAF_DK, 3, 1, dx=sway); pix(-4, -11, C_LEAF, 2, 1, dx=sway)
            pix(1, -11, C_LEAF_DK, 3, 1, dx=sway); pix(2, -12, C_LEAF, 2, 1, dx=sway)
            pix(-2, -13, C_LEAF, 2, 1, dx=sway); pix(1, -14, C_LEAF, 2, 1, dx=sway)
            pix(-1, -16, C_LAV, 3, 2, dx=sway); pix(0, -17, C_PEACH, 1, 1, dx=sway)
        else:
            pix(0, -15, C_STEM, 1, 8)
            pix(-3, -10, C_LEAF_DK, 3, 1, dx=sway); pix(-4, -11, C_LEAF, 2, 1, dx=sway)
            pix(1, -11, C_LEAF_DK, 3, 1, dx=sway); pix(2, -12, C_LEAF, 2, 1, dx=sway)
            pix(-3, -13, C_LEAF, 2, 1, dx=sway); pix(2, -14, C_LEAF, 2, 1, dx=sway)
            pix(-1, -19, C_LAV, 3, 1, dx=sway); pix(-3, -18, C_LAV, 2, 2, dx=sway)
            pix(2, -18, C_LAV, 2, 2, dx=sway); pix(-1, -16, C_LAV, 3, 1, dx=sway)
            pix(-1, -18, C_PEACH, 3, 2, dx=sway); pix(0, -17, C_AMBER, 1, 1, dx=sway)
            sp = self.tick % 8
            pix(-5, -20 - (sp % 3), C_AMBER, 1, 1)
            pix(5, -19 - ((sp + 1) % 3), C_MINT, 1, 1)
            pix(0, -22 - ((sp + 2) % 2), C_PEACH, 1, 1)

        if not self.running and progress > 0.001 and self.phase == "focus":
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(C_LAV)
            p.drawText(QPointF(pcx + 30, floor_y - 78 - (self.tick % 4) * 1.5), "z Z")

        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
        p.setPen(accent)
        p.drawText(QRectF(0, self.card_h - 20, split_x, 16), Qt.AlignmentFlag.AlignCenter, self.tr["stages"][stage].upper())

        # Right panel: ring timer
        rx = split_x + 24
        rcx = rx + 58
        rcy = y0 + self.body_h / 2.0 - 2
        rad = 48.0
        arc_r = QRectF(rcx - rad, rcy - rad, rad * 2, rad * 2)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(49, 44, 70, 215), 7.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(arc_r, 0, 360 * 16)
        if progress > 0.002:
            p.setPen(QPen(accent, 7.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(arc_r, 90 * 16, int(-progress * 360 * 16))

        mins, secs = divmod(int(math.ceil(max(0.0, self.remaining))), 60)
        p.setFont(QFont("JetBrains Mono", 18, QFont.Weight.Bold))
        p.setPen(C_TEXT)
        p.drawText(QRectF(rcx - rad, rcy - 18, rad * 2, 30), Qt.AlignmentFlag.AlignCenter, f"{mins:02d}:{secs:02d}")
        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
        p.setPen(accent)
        p.drawText(QRectF(rcx - rad, rcy + 11, rad * 2, 16), Qt.AlignmentFlag.AlignCenter, phase_lbl[:11])

        # Stats & controls column
        bx = rcx + rad + 26
        bw = self.card_w - bx - 20
        cycle_done = self.cycle_done % self.cycles_total
        for i in range(self.cycles_total):
            dx = bx + i * 16 + 5
            if i < cycle_done:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(C_LAV)
                p.drawEllipse(QPointF(dx, y0 + 42), 4.2, 4.2)
            else:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(C_MUTED, 1.3))
                p.drawEllipse(QPointF(dx, y0 + 42), 3.8, 3.8)

        p.setFont(QFont("JetBrains Mono", 9))
        p.setPen(C_MUTED)
        p.drawText(QRectF(bx, y0 + 56, 72, 18), Qt.AlignmentFlag.AlignVCenter, f"{self.tr['sessions']}:")
        p.setFont(QFont("JetBrains Mono", 9, QFont.Weight.Bold))
        p.setPen(C_MINT)
        p.drawText(QRectF(bx + 66, y0 + 56, bw - 66, 18), Qt.AlignmentFlag.AlignVCenter, f"{self.sessions_today} / {self.daily_goal}")

        self.play_rect = QRectF(bx, y0 + 90, bw, 32)
        self.reset_rect = QRectF(bx, y0 + 130, (bw - 8) / 2.0, 28)
        self.skip_rect = QRectF(bx + (bw - 8) / 2.0 + 8, y0 + 130, (bw - 8) / 2.0, 28)

        p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 184), 1.1))
        p.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 56 if self.running else 76))
        p.drawRoundedRect(self.play_rect, 9, 9)
        lbl = self.tr["btn_pause"] if self.running else self.tr["btn_start"]
        p.setFont(QFont("JetBrains Mono", 9, QFont.Weight.Bold))
        p.setPen(C_TEXT)
        p.drawText(self.play_rect, Qt.AlignmentFlag.AlignCenter, lbl)

        for rect, kind in ((self.reset_rect, "reset"), (self.skip_rect, "skip")):
            p.setPen(QPen(QColor(196, 181, 253, 72), 1.0))
            p.setBrush(QColor(49, 44, 70, 165))
            p.drawRoundedRect(rect, 8, 8)
            mx, my = rect.center().x(), rect.center().y()
            if kind == "reset":
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(C_TEXT, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawArc(QRectF(mx - 5, my - 5, 10, 10), 40 * 16, 260 * 16)
            else:
                tri = QPainterPath()
                tri.moveTo(mx - 5.5, my - 4.5)
                tri.lineTo(mx + 1.0, my)
                tri.lineTo(mx - 5.5, my + 4.5)
                tri.closeSubpath()
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(C_TEXT)
                p.drawPath(tri)
                p.fillRect(QRectF(mx + 2.8, my - 4.5, 2.2, 9.0), C_TEXT)


def main():
    parser = argparse.ArgumentParser(description="Pomo Desk (PySide6 cross-platform)")
    parser.add_argument("--demo", action="store_true", help="Show demo state for previews")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang

    app = QApplication(sys.argv)
    w = PomoDeskQtWidget(cfg, cfg_path, demo=args.demo)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
