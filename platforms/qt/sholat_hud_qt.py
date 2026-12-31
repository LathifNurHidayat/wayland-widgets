#!/usr/bin/env python3
"""Sholat HUD — Cross-platform PySide6 edition (Windows 10/11 & Linux X11/GNOME)."""

import argparse
import os
import shutil
import subprocess
import sys
import threading
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication, QWidget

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
    "x": 86,
    "y": 420,
    "width": 560,
    "opacity": 0.56,
    "locked": False,
}

C_LAV = QColor(196, 181, 253)
C_MINT = QColor(148, 226, 213)
C_PEACH = QColor(245, 169, 127)
C_ROSE = QColor(243, 139, 168)
C_TEXT = QColor(245, 240, 255)
C_MUTED = QColor(167, 162, 187)
C_TRACK = QColor(49, 44, 70)


def fmt_hms(seconds):
    s = max(0, int(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}"


def send_notify_linux(title, body):
    if os.name == "nt" or shutil.which("notify-send") is None:
        return
    try:
        subprocess.Popen(
            ["notify-send", "-a", "sholat-hud", title, body],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        pass


class SholatHudQtWidget(QWidget):
    schedule_ready = Signal(dict)

    def __init__(self, cfg, cfg_path, demo=False):
        super().__init__()
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.demo = demo
        self.tr = SHOLAT_I18N.get(cfg["language"], SHOLAT_I18N["en"])

        self.card_w = int(cfg.get("width", 560))
        self.hdr_h = 34
        self.body_h = 186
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
        self.move(int(cfg.get("x", 86)), int(cfg.get("y", 420)))

        self._dragging = False
        self._drag_offset = QPoint(0, 0)
        self.lock_rect = QRectF(self.card_w - 116, 7, 22, 20)
        self._last_fetch_date = None
        self._notified_keys = set()
        self.schedule_ready.connect(self._on_schedule_ready)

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
            self._fetch_async()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(1000)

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
                self.schedule_ready.emit(res)
            except (OSError, ValueError, KeyError):
                self.schedule_ready.emit({})

        threading.Thread(target=worker, daemon=True).start()

    def _on_schedule_ready(self, data):
        if data:
            self.data = data
            self.status = "ok"
        elif not self.data:
            self.status = "error"
        self.update()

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
                send_notify_linux("sholat-hud", self.tr["notify_before"].format(name=pname, mins=before_m, time=next_time))
                if self.cfg.get("notify_sound", False):
                    QApplication.beep()

        if rem_s <= 2.0:
            key = (today, next_k, "now")
            if key not in self._notified_keys:
                self._notified_keys.add(key)
                send_notify_linux("sholat-hud", self.tr["notify_now"].format(name=pname, time=next_time))
                if self.cfg.get("notify_sound", False):
                    QApplication.beep()

    def _on_tick(self):
        if not self.demo and self._last_fetch_date != date.today().isoformat():
            self._fetch_async()
        self._check_notifications()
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
        if pt.y() <= self.hdr_h and not self.locked:
            self._dragging = True
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))

    def mouseMoveEvent(self, event):
        pt = event.position()
        if self._dragging:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            return
        if self.lock_rect.contains(pt):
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

    def _draw_crescent_star(self, p, cx, cy, r):
        glow = QRadialGradient(QPointF(cx, cy), r * 2.2)
        glow.setColorAt(0.0, QColor(245, 169, 127, 62))
        glow.setColorAt(1.0, QColor(245, 169, 127, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy), r * 2.2, r * 2.2)

        moon = QPainterPath()
        moon.addEllipse(QPointF(cx, cy), r, r)
        cut = QPainterPath()
        cut.addEllipse(QPointF(cx + r * 0.42, cy - r * 0.22), r * 0.84, r * 0.84)
        crescent = moon.subtracted(cut)
        p.setBrush(QColor(245, 169, 127, 235))
        p.drawPath(crescent)

        sx, sy, sr = cx + r * 0.58, cy - r * 0.42, r * 0.34
        star = QPainterPath()
        star.moveTo(sx, sy - sr)
        star.quadTo(sx + sr * 0.18, sy - sr * 0.18, sx + sr, sy)
        star.quadTo(sx + sr * 0.18, sy + sr * 0.18, sx, sy + sr)
        star.quadTo(sx - sr * 0.18, sy + sr * 0.18, sx - sr, sy)
        star.quadTo(sx - sr * 0.18, sy - sr * 0.18, sx, sy - sr)
        p.setBrush(C_LAV)
        p.drawPath(star)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        p.setPen(QPen(QColor(196, 181, 253, 62), 1.0))
        p.setBrush(QColor(22, 19, 34, int(self.opacity * 255)))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.card_w - 1, self.card_h - 1), 20, 20)

        p.setPen(QPen(QColor(196, 181, 253, 36), 1.0))
        p.drawLine(QPointF(1, self.hdr_h), QPointF(self.card_w - 1, self.hdr_h))
        for i, c in enumerate((C_ROSE, C_PEACH, C_MINT)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawEllipse(QPointF(18 + i * 14, self.hdr_h / 2), 4.0, 4.0)

        city_txt = self.data["city"] if (self.data and self.data.get("city")) else (self.cfg["city"] or self.tr["auto_loc"])
        p.setFont(QFont("JetBrains Mono", 9, QFont.Weight.DemiBold))
        p.setPen(C_MUTED)
        p.drawText(QRectF(62, 0, 280, self.hdr_h), Qt.AlignmentFlag.AlignVCenter, f"{self.tr['title']} — {city_txt}")

        b_rect = QRectF(self.card_w - 86, 8, 70, 18)
        p.setPen(QPen(QColor(245, 169, 127, 88), 1.0))
        p.setBrush(QColor(245, 169, 127, 36))
        p.drawRoundedRect(b_rect, 9, 9)
        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
        p.setPen(C_PEACH)
        p.drawText(b_rect, Qt.AlignmentFlag.AlignCenter, self.data["method_label"] if self.data else "AUTO")
        self._draw_lock_icon(p)

        y0 = self.hdr_h
        if not self.data:
            msg = self.tr["offline"] if self.status == "error" else self.tr["loading"]
            p.setFont(QFont("JetBrains Mono", 10))
            p.setPen(C_ROSE if self.status == "error" else C_MUTED)
            p.drawText(QRectF(0, y0, self.card_w, self.body_h), Qt.AlignmentFlag.AlignCenter, msg)
            return

        timings = self.data["timings"]
        now_dt = datetime(2027, 1, 1, 15, 55, 22) if self.demo else None
        _prev_k, next_k, rem_s, prog, next_time = compute_next_prayer(timings, now=now_dt)
        next_name = self.tr["prayers"][next_k]
        next_idx = PRAYER_KEYS.index(next_k)

        self._draw_crescent_star(p, self.card_w - 38, y0 + 22, 10.5)

        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
        p.setPen(C_LAV)
        p.drawText(QPointF(22, y0 + 26), self.tr["next_prayer"])

        p.setFont(QFont("JetBrains Mono", 19, QFont.Weight.Bold))
        p.setPen(C_PEACH)
        p.drawText(QPointF(20, y0 + 56), next_name.upper())
        nw = p.fontMetrics().horizontalAdvance(next_name.upper())
        p.setFont(QFont("JetBrains Mono", 13, QFont.Weight.Bold))
        p.setPen(C_TEXT)
        p.drawText(QPointF(20 + nw + 14, y0 + 54), next_time)

        hijri_txt = self.data["hijri"]
        if self.data.get("from_cache"):
            hijri_txt = f"{hijri_txt}  [{self.tr['cache_tag']}]"
        p.setFont(QFont("JetBrains Mono", 8))
        p.setPen(C_MUTED)
        p.drawText(QPointF(22, y0 + 76), hijri_txt)

        p.setFont(QFont("JetBrains Mono", 18, QFont.Weight.Bold))
        p.setPen(C_MINT)
        p.drawText(QRectF(self.card_w - 230, y0 + 37, 208, 30), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"- {fmt_hms(rem_s)}")

        bar = QRectF(self.card_w - 218, y0 + 72, 196, 5.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(C_TRACK)
        p.drawRoundedRect(bar, 2.75, 2.75)
        grad = QLinearGradient(bar.left(), bar.top(), bar.right(), bar.top())
        grad.setColorAt(0.0, C_LAV)
        grad.setColorAt(1.0, C_MINT)
        p.setBrush(grad)
        p.drawRoundedRect(QRectF(bar.left(), bar.top(), max(6.0, bar.width() * prog), bar.height()), 2.75, 2.75)

        pad_x, gap, tile_y, tile_h = 18, 8, y0 + 96, 62
        tile_w = (self.card_w - pad_x * 2 - gap * 4) / 5.0
        for i, key in enumerate(PRAYER_KEYS):
            trect = QRectF(pad_x + i * (tile_w + gap), tile_y, tile_w, tile_h)
            is_next = (i == next_idx)
            is_past = (i < next_idx) and not (next_k == "Fajr" and (now_dt or datetime.now()).hour >= 18)
            if is_next:
                p.setPen(QPen(QColor(196, 181, 253, 184), 1.2))
                p.setBrush(QColor(196, 181, 253, 42))
            else:
                p.setPen(QPen(QColor(196, 181, 253, 26 if is_past else 52), 1.0))
                p.setBrush(QColor(49, 44, 70, 108 if is_past else 158))
            p.drawRoundedRect(trect, 12, 12)

            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold if is_next else QFont.Weight.Normal))
            col_n = C_LAV if is_next else QColor(167, 162, 187, 128 if is_past else 245)
            p.setPen(col_n)
            p.drawText(QRectF(trect.left(), trect.top() + 8, trect.width(), 18), Qt.AlignmentFlag.AlignCenter, self.tr["prayers"][key])

            p.setFont(QFont("JetBrains Mono", 11, QFont.Weight.Bold))
            col_t = C_TEXT if is_next else QColor(245, 240, 255, 128 if is_past else 245)
            p.setPen(col_t)
            p.drawText(QRectF(trect.left(), trect.top() + 28, trect.width(), 24), Qt.AlignmentFlag.AlignCenter, timings[key])

        p.setFont(QFont("JetBrains Mono", 8))
        p.setPen(QColor(167, 162, 187, 198))
        p.drawText(QRectF(22, self.card_h - 22, self.card_w - 44, 16), Qt.AlignmentFlag.AlignRight, f"{self.tr['sunrise']} {timings['Sunrise']}")


def main():
    parser = argparse.ArgumentParser(description="Sholat HUD (PySide6 cross-platform)")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample schedule")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    parser.add_argument("--city", help="Override city from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang
    if args.city:
        cfg["city"] = args.city

    app = QApplication(sys.argv)
    w = SholatHudQtWidget(cfg, cfg_path, demo=args.demo)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
