#!/usr/bin/env python3
"""Velvet Bento — Cross-platform PySide6 edition (Windows 10/11 & Linux X11/GNOME)."""

import argparse
import calendar
import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

import psutil
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.config import load_config, save_config  # noqa: E402
from shared.i18n import VELVET_BENTO_I18N  # noqa: E402
from shared.sysinfo import (  # noqa: E402
    get_kernel,
    get_network_info,
    get_os_name,
    get_power_label,
    get_shell,
    get_user_host,
    get_wm_name,
)

APP_NAME = "velvet-bento"
DEFAULT_CONFIG = {
    "language": "en",
    "greeting_name": "",
    "x": 42,
    "y": 54,
    "width": 648,
    "opacity": 0.56,
    "weather_city": "",
    "clawd_fps_ms": 220,
    "show_weather": True,
    "show_calendar": True,
    "show_media": True,
    "show_clawd": True,
    "locked": False,
}


def _read_disk_info():
    root = "C:\\" if os.name == "nt" else "/"
    usage = shutil.disk_usage(root)
    return usage.used / usage.total, usage.free / (1024 ** 3)


def _read_battery_info():
    bat = psutil.sensors_battery()
    if bat is None:
        return None, None
    return max(0.0, min(1.0, bat.percent / 100.0)), bool(bat.power_plugged)


def _read_uptime():
    secs = max(0, int(time.time() - psutil.boot_time()))
    h, m = divmod(secs // 60, 60)
    d, h = divmod(h, 24)
    if d:
        return f"{d}d {h}h {m}m"
    return f"{h}h {m}m"


def _run_playerctl(args):
    if os.name == "nt" or shutil.which("playerctl") is None:
        return None
    try:
        res = subprocess.run(["playerctl", *args], capture_output=True, text=True, timeout=1.0, check=False)
        if res.returncode == 0:
            return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _fmt_sec(seconds):
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"


class VelvetBentoQtWidget(QWidget):
    weather_ready = Signal(dict)
    MODES = ["WALK", "THINK", "WAVE", "SLEEP"]
    SWATCHES = [
        QColor(49, 44, 70),
        QColor(196, 181, 253),
        QColor(245, 169, 127),
        QColor(148, 226, 213),
        QColor(249, 226, 175),
        QColor(243, 139, 168),
    ]

    def __init__(self, cfg, cfg_path, demo=False):
        super().__init__()
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.demo = demo
        self.tr = VELVET_BENTO_I18N.get(cfg["language"], VELVET_BENTO_I18N["en"])

        self.card_w = int(cfg.get("width", 648))
        self.opacity = max(0.08, min(1.0, float(cfg.get("opacity", 0.56))))
        self.locked = bool(cfg.get("locked", False))
        self.show_weather = bool(cfg.get("show_weather", True))
        self.show_calendar = bool(cfg.get("show_calendar", True))
        self.show_media = bool(cfg.get("show_media", True))
        self.show_clawd = bool(cfg.get("show_clawd", True))

        self.gap = 10
        self.hdr_h = 30
        self.hero_h = 108
        self.sys_h = 166
        self.media_h = 74
        self.clawd_h = 196

        total_h = self.hdr_h + 6 + self.hero_h + self.gap + self.sys_h
        if self.show_media:
            total_h += self.gap + self.media_h
        if self.show_clawd:
            total_h += self.gap + self.clawd_h

        self.card_h = total_h
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnBottomHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setFixedSize(self.card_w, self.card_h)
        self.move(int(cfg.get("x", 42)), int(cfg.get("y", 54)))

        self._dragging = False
        self._drag_offset = QPoint(0, 0)
        self.lock_rect = QRectF(self.card_w - 30, 5, 22, 20)
        self.clawd_rect = QRectF(0, 0, 0, 0)

        # Animation state
        self.tick = 0
        self.mode_idx = 0
        self.pos_x = 0.5
        self.vel_x = 0.025
        self.auto_ticks = 0

        # Telemetry state
        self.cpu = 0.14 if demo else 0.0
        self.ram = 0.42 if demo else 0.0
        self.disk = 0.51 if demo else 0.0
        self.disk_free_gb = 96.4 if demo else 0.0
        self.bat = 0.84 if demo else None
        self.bat_plugged = True if demo else False
        self.uptime_str = "3h 18m" if demo else "—"

        # Weather state
        self.weather = (
            {"temp": "28", "desc": "Partly Cloudy", "city": "Demo City", "hum": "68%", "feels": "30°"}
            if demo
            else None
        )
        self.weather_error = False
        self.weather_ready.connect(self._on_weather_ready)

        # Media state
        self.media_status = "Playing" if demo else ""
        self.media_title = "Ambient Dusk" if demo else ""
        self.media_artist = "Velvet Synth" if demo else ""
        self.media_pos = 72.0 if demo else 0.0
        self.media_len = 210.0 if demo else 0.0

        if demo:
            self.user_host = "user@desktop"
            self.os_name = "Windows 11 / Linux"
            self.wm_ver = "DWM / Wayland"
            self.kernel = "cross-platform"
            self.shell_name = "PowerShell / zsh"
            self.ssid = "HomeWiFi-5G"
            self.ip_addr = "192.168.1.42"
            self.power_label = self.tr["not_charging"]
        else:
            psutil.cpu_percent(interval=None)
            self.user_host = get_user_host()
            self.os_name = get_os_name()
            self.wm_ver = get_wm_name()
            self.kernel = get_kernel()
            self.shell_name = get_shell()
            self.ssid, self.ip_addr = get_network_info(self.tr["offline"])
            self.power_label = get_power_label(self.tr["not_charging"])
            self._refresh_metrics()
            if self.show_media and os.name != "nt":
                self._refresh_media()
            if self.show_weather:
                self._fetch_weather_async()

        # Timers
        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self.update)
        self._clock_timer.start(1000)

        if not demo:
            self._sys_timer = QTimer(self)
            self._sys_timer.timeout.connect(self._refresh_metrics)
            self._sys_timer.start(2500)

            self._net_timer = QTimer(self)
            self._net_timer.timeout.connect(self._refresh_net)
            self._net_timer.start(10_000)

            if self.show_media and os.name != "nt":
                self._media_timer = QTimer(self)
                self._media_timer.timeout.connect(self._refresh_media)
                self._media_timer.start(2000)

            if self.show_weather:
                self._weather_timer = QTimer(self)
                self._weather_timer.timeout.connect(self._fetch_weather_async)
                self._weather_timer.start(900_000)

        if self.show_clawd:
            self._anim_timer = QTimer(self)
            self._anim_timer.timeout.connect(self._on_tick)
            self._anim_timer.start(max(60, min(1000, int(cfg.get("clawd_fps_ms", 220)))))

    @property
    def mode(self):
        return self.MODES[self.mode_idx]

    def _on_weather_ready(self, data):
        if data:
            self.weather = data
            self.weather_error = False
        else:
            self.weather_error = True
        self.update()

    def _fetch_weather_async(self):
        city = str(self.cfg.get("weather_city", "")).strip()
        target = urllib.parse.quote(city) if city else ""
        url = f"https://wttr.in/{target}?format=j1"

        def worker():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "velvet-bento/1.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                cur = payload["current_condition"][0]
                area = payload["nearest_area"][0]["areaName"][0]["value"]
                desc = cur["weatherDesc"][0]["value"]
                self.weather_ready.emit({
                    "temp": str(cur["temp_C"]),
                    "desc": desc,
                    "city": city or area,
                    "hum": f"{cur['humidity']}%",
                    "feels": f"{cur['FeelsLikeC']}°",
                })
            except (OSError, ValueError, KeyError, IndexError):
                self.weather_ready.emit({})

        threading.Thread(target=worker, daemon=True).start()

    def _refresh_metrics(self):
        self.cpu = max(0.0, min(1.0, psutil.cpu_percent(interval=None) / 100.0))
        self.ram = max(0.0, min(1.0, psutil.virtual_memory().percent / 100.0))
        self.disk, self.disk_free_gb = _read_disk_info()
        self.bat, self.bat_plugged = _read_battery_info()
        self.uptime_str = _read_uptime()

    def _refresh_net(self):
        self.ssid, self.ip_addr = get_network_info(self.tr["offline"])
        if os.name == "nt" and self.bat is not None:
            pct = int(round(self.bat * 100))
            state = "AC" if self.bat_plugged else "BAT"
            self.power_label = f"{state} · {pct}%"
        else:
            self.power_label = get_power_label(self.tr["not_charging"])

    def _refresh_media(self):
        st = _run_playerctl(["status"])
        if not st or st == "Stopped":
            self.media_status = ""
            self.media_title = ""
            self.media_artist = ""
            self.media_pos = 0.0
            self.media_len = 0.0
            return
        self.media_status = st
        self.media_title = _run_playerctl(["metadata", "xesam:title"]) or ""
        self.media_artist = _run_playerctl(["metadata", "xesam:artist"]) or ""
        pos_s = _run_playerctl(["position"])
        len_s = _run_playerctl(["metadata", "mpris:length"])
        try:
            self.media_pos = float(pos_s) if pos_s else 0.0
        except ValueError:
            self.media_pos = 0.0
        try:
            self.media_len = float(len_s) / 1_000_000.0 if len_s else 0.0
        except ValueError:
            self.media_len = 0.0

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
        if self.show_clawd and self.clawd_rect.contains(pt):
            self.mode_idx = (self.mode_idx + 1) % len(self.MODES)
            self.auto_ticks = 0
            self.update()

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

    def _draw_card(self, p, rect, r=16.0):
        bg = QColor(22, 19, 34, int(self.opacity * 255))
        p.setPen(QPen(QColor(196, 181, 253, 52), 1.0))
        p.setBrush(bg)
        p.drawRoundedRect(rect, r, r)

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

    def _draw_header(self, p):
        rect = QRectF(0.5, 0.5, self.card_w - 1, self.hdr_h)
        p.setPen(QPen(QColor(196, 181, 253, 44), 1.0))
        p.setBrush(QColor(22, 19, 34, int(min(1.0, self.opacity + 0.14) * 255)))
        p.drawRoundedRect(rect, 11, 11)
        for i, c in enumerate((QColor(243, 139, 168), QColor(249, 226, 175), QColor(148, 226, 213))):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawEllipse(QPointF(14 + i * 13, self.hdr_h / 2 + 0.5), 3.6, 3.6)
        p.setFont(QFont("JetBrains Mono", 9))
        p.setPen(QColor(196, 181, 253, 210))
        p.drawText(QRectF(56, 0, 260, self.hdr_h), Qt.AlignmentFlag.AlignVCenter, self.tr["title"])
        self._draw_lock_icon(p)

    def _draw_hero(self, p, y):
        rect = QRectF(0.5, y, self.card_w - 1, self.hero_h)
        self._draw_card(p, rect)
        now = datetime.now()
        h = now.hour
        greet_key = "morning" if 5 <= h < 12 else ("afternoon" if 12 <= h < 15 else ("evening" if 15 <= h < 19 else "night"))
        greet = self.tr[greet_key]
        name = str(self.cfg.get("greeting_name", "")).strip()
        if name:
            greet = f"{greet}, {name}"

        p.setFont(QFont("JetBrains Mono", 9, QFont.Weight.DemiBold))
        p.setPen(QColor(196, 181, 253, 230))
        p.drawText(QRectF(20, y + 12, 340, 18), Qt.AlignmentFlag.AlignLeft, greet.upper())

        p.setFont(QFont("JetBrains Mono", 30, QFont.Weight.Bold))
        p.setPen(QColor(245, 240, 255))
        p.drawText(QRectF(18, y + 28, 300, 48), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, now.strftime("%H:%M:%S"))

        date_str = f"{self.tr['days'][now.weekday()]}, {now.day} {self.tr['months'][now.month]} {now.year}"
        p.setFont(QFont("JetBrains Mono", 9))
        p.setPen(QColor(196, 189, 214, 215))
        p.drawText(QRectF(20, y + 78, 340, 18), Qt.AlignmentFlag.AlignLeft, date_str)

        if self.show_weather:
            wx = QRectF(self.card_w - 236, y + 14, 218, self.hero_h - 28)
            p.setPen(QPen(QColor(196, 181, 253, 40), 1.0))
            p.setBrush(QColor(15, 13, 24, 110))
            p.drawRoundedRect(wx, 12, 12)
            if self.weather:
                p.setFont(QFont("JetBrains Mono", 22, QFont.Weight.Bold))
                p.setPen(QColor(245, 169, 127))
                p.drawText(QRectF(wx.left() + 14, wx.top() + 8, 96, 36), Qt.AlignmentFlag.AlignVCenter, f"{self.weather['temp']}°C")
                p.setFont(QFont("JetBrains Mono", 8))
                p.setPen(QColor(235, 230, 250))
                p.drawText(QRectF(wx.left() + 14, wx.top() + 44, wx.width() - 24, 16), Qt.AlignmentFlag.AlignLeft, f"{self.weather['city']} · {self.weather['desc'][:18]}")
                p.setPen(QColor(148, 226, 213))
                p.drawText(QRectF(wx.left() + 14, wx.top() + 60, wx.width() - 24, 14), Qt.AlignmentFlag.AlignLeft, f"{self.tr['humidity']} {self.weather['hum']} · {self.tr['feels_like']} {self.weather['feels']}")
            else:
                p.setFont(QFont("JetBrains Mono", 9))
                p.setPen(QColor(148, 143, 168))
                msg = self.tr["weather_offline"] if self.weather_error else self.tr["weather_loading"]
                p.drawText(wx, Qt.AlignmentFlag.AlignCenter, msg)

    def _draw_sys_and_cal(self, p, y):
        cal_w = 226 if self.show_calendar else 0
        sys_w = self.card_w - cal_w - (self.gap if self.show_calendar else 0) - 1
        srect = QRectF(0.5, y, sys_w, self.sys_h)
        self._draw_card(p, srect)

        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
        p.setPen(QColor(196, 181, 253, 220))
        p.drawText(QRectF(18, y + 12, 200, 16), Qt.AlignmentFlag.AlignLeft, self.tr["system_status"])
        p.setPen(QColor(148, 226, 213, 220))
        p.drawText(QRectF(sys_w - 150, y + 12, 132, 16), Qt.AlignmentFlag.AlignRight, f"{self.tr['uptime_prefix']} {self.uptime_str}")

        gauges = [
            ("CPU", self.cpu, QColor(196, 181, 253)),
            ("RAM", self.ram, QColor(148, 226, 213)),
            ("DISK", self.disk, QColor(245, 169, 127)),
            ("BAT", self.bat if self.bat is not None else 0.0, QColor(249, 226, 175)),
        ]
        step = (sys_w - 28) / 4.0
        for i, (label, val, col) in enumerate(gauges):
            cx = 14 + step * (i + 0.5)
            cy = y + 84
            rad = 33.0
            arc_r = QRectF(cx - rad, cy - rad, rad * 2, rad * 2)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(49, 44, 70, 200), 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(arc_r, 0, 360 * 16)
            if label == "BAT" and self.bat is None:
                text = "AC"
            else:
                text = f"{int(round(val * 100))}%"
                p.setPen(QPen(col, 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawArc(arc_r, 90 * 16, int(-val * 360 * 16))
            p.setFont(QFont("JetBrains Mono", 11, QFont.Weight.Bold))
            p.setPen(QColor(245, 240, 255))
            p.drawText(arc_r, Qt.AlignmentFlag.AlignCenter, text)
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.DemiBold))
            p.setPen(col)
            p.drawText(QRectF(cx - 38, cy + 40, 76, 16), Qt.AlignmentFlag.AlignCenter, label)

        p.setFont(QFont("JetBrains Mono", 8))
        p.setPen(QColor(175, 168, 196))
        p.drawText(QRectF(18, y + self.sys_h - 24, sys_w - 36, 16), Qt.AlignmentFlag.AlignLeft, f"{self.tr['disk_free']}: {self.disk_free_gb:.1f} GB")

        if self.show_calendar:
            crect = QRectF(sys_w + self.gap + 0.5, y, cal_w, self.sys_h)
            self._draw_card(p, crect)
            now = datetime.now()
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(245, 169, 127))
            p.drawText(QRectF(crect.left() + 14, y + 10, cal_w - 28, 16), Qt.AlignmentFlag.AlignCenter, f"{self.tr['months'][now.month]} {now.year}")
            cw = (cal_w - 24) / 7.0
            p.setFont(QFont("JetBrains Mono", 7))
            p.setPen(QColor(148, 143, 168))
            for d_i, dh in enumerate(self.tr["day_headers"]):
                p.drawText(QRectF(crect.left() + 12 + d_i * cw, y + 30, cw, 16), Qt.AlignmentFlag.AlignCenter, dh)
            weeks = calendar.monthcalendar(now.year, now.month)
            row_h = min(19.0, (self.sys_h - 54) / max(1, len(weeks)))
            for w_i, week in enumerate(weeks):
                for d_i, day in enumerate(week):
                    if day == 0:
                        continue
                    cell = QRectF(crect.left() + 12 + d_i * cw, y + 48 + w_i * row_h, cw, row_h)
                    if day == now.day:
                        p.setPen(Qt.PenStyle.NoPen)
                        p.setBrush(QColor(196, 181, 253, 215))
                        p.drawRoundedRect(cell.adjusted(3, 1, -3, -1), 5, 5)
                        p.setPen(QColor(19, 17, 28))
                        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
                    else:
                        p.setPen(QColor(225, 220, 240))
                        p.setFont(QFont("JetBrains Mono", 7))
                    p.drawText(cell, Qt.AlignmentFlag.AlignCenter, str(day))

    def _draw_media(self, p, y):
        rect = QRectF(0.5, y, self.card_w - 1, self.media_h)
        self._draw_card(p, rect)

        badge = QRectF(16, y + 15, 44, 44)
        p.setPen(QPen(QColor(196, 181, 253, 70), 1.0))
        p.setBrush(QColor(49, 44, 70, 175))
        p.drawRoundedRect(badge, 10, 10)
        # Vector eighth-note icon
        nc = QColor(196, 181, 253)
        p.setPen(QPen(nc, 1.8))
        p.setBrush(nc)
        p.drawEllipse(QPointF(badge.center().x() - 7, badge.center().y() + 6), 3.4, 2.5)
        p.drawEllipse(QPointF(badge.center().x() + 5, badge.center().y() + 4), 3.4, 2.5)
        p.drawLine(QPointF(badge.center().x() - 4, badge.center().y() + 5), QPointF(badge.center().x() - 4, badge.center().y() - 7))
        p.drawLine(QPointF(badge.center().x() + 8, badge.center().y() + 3), QPointF(badge.center().x() + 8, badge.center().y() - 9))
        p.drawLine(QPointF(badge.center().x() - 4, badge.center().y() - 7), QPointF(badge.center().x() + 8, badge.center().y() - 9))

        tx = 74
        tw = self.card_w - 94
        if self.media_title:
            eyebrow = self.tr["media_playing"] if self.media_status == "Playing" else self.tr["media_paused"]
            p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
            p.setPen(QColor(148, 226, 213))
            p.drawText(QRectF(tx, y + 12, tw, 14), Qt.AlignmentFlag.AlignLeft, eyebrow)
            p.setFont(QFont("JetBrains Mono", 10, QFont.Weight.Bold))
            p.setPen(QColor(245, 240, 255))
            p.drawText(QRectF(tx, y + 26, tw, 18), Qt.AlignmentFlag.AlignLeft, f"{self.media_title} — {self.media_artist}" if self.media_artist else self.media_title)
            bar = QRectF(tx, y + 51, tw - 84, 5)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(49, 44, 70, 210))
            p.drawRoundedRect(bar, 2.5, 2.5)
            ratio = (self.media_pos / self.media_len) if self.media_len > 0 else 0.0
            ratio = max(0.0, min(1.0, ratio))
            p.setBrush(QColor(196, 181, 253))
            p.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * ratio, bar.height()), 2.5, 2.5)
            p.setFont(QFont("JetBrains Mono", 7))
            p.setPen(QColor(175, 168, 196))
            p.drawText(QRectF(bar.right() + 8, y + 46, 76, 14), Qt.AlignmentFlag.AlignRight, f"{_fmt_sec(self.media_pos)}/{_fmt_sec(self.media_len)}")
        else:
            p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
            p.setPen(QColor(148, 143, 168))
            p.drawText(QRectF(tx, y + 16, tw, 14), Qt.AlignmentFlag.AlignLeft, self.tr["media_idle"])
            p.setFont(QFont("JetBrains Mono", 10, QFont.Weight.Bold))
            p.setPen(QColor(225, 220, 240))
            main_msg = self.tr["media_no_player"] if os.name == "nt" else self.tr["media_none"]
            hint_msg = self.tr["media_hint_win"] if os.name == "nt" else self.tr["media_hint_linux"]
            p.drawText(QRectF(tx, y + 30, tw, 18), Qt.AlignmentFlag.AlignLeft, main_msg)
            p.setFont(QFont("JetBrains Mono", 7))
            p.setPen(QColor(148, 143, 168))
            p.drawText(QRectF(tx, y + 49, tw, 14), Qt.AlignmentFlag.AlignLeft, hint_msg)

    def _draw_clawd(self, p, cx, floor_y):
        px, mode, t = 6.5, self.mode, self.tick
        bob = (-1 if t % 2 == 0 else 0) if mode == "WALK" else ((-2 if t % 4 in (1, 2) else 0) if mode == "WAVE" else ((-1 if t % 6 in (2, 3) else 0) if mode == "THINK" else (1 if t % 10 >= 5 else 0)))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(10, 8, 18, 140))
        p.drawEllipse(QPointF(cx, floor_y + 2), 30 if bob >= 0 else 25, 4.0)

        ox, oy = int(cx - 11 * px / 2), int(floor_y - 8 * px + bob * 3)
        body = QColor(224, 122, 95)
        hi = QColor(245, 169, 127)
        sh = QColor(190, 95, 76)
        eye = QColor(19, 17, 28)

        def dpx(gx, gy, col=body, rw=1, rh=1):
            p.fillRect(QRectF(ox + gx * px, oy + gy * px, rw * px, rh * px), col)

        dpx(1, 0, hi, 9, 1); dpx(1, 1, body, 9, 4); dpx(1, 5, sh, 9, 1)
        if mode == "WAVE":
            dpx(0, 1 if t % 4 in (1, 2) else 2, body, 1, 2)
            dpx(10, 2 if t % 4 in (1, 2) else 1, body, 1, 2)
        else:
            dpx(0, 2, body, 1, 2); dpx(10, 2, body, 1, 2)
        if mode == "WALK" and (t % 4 in (0, 1)):
            dpx(2, 6, sh, 1, 2); dpx(4, 6, sh, 1, 1); dpx(6, 6, sh, 1, 2); dpx(8, 6, sh, 1, 1)
        elif mode == "WALK":
            dpx(2, 6, sh, 1, 1); dpx(4, 6, sh, 1, 2); dpx(6, 6, sh, 1, 1); dpx(8, 6, sh, 1, 2)
        else:
            dpx(2, 6, sh, 1, 2); dpx(4, 6, sh, 1, 2); dpx(6, 6, sh, 1, 2); dpx(8, 6, sh, 1, 2)
        if mode == "SLEEP" or (t % 22 == 0):
            p.fillRect(QRectF(ox + 3 * px, oy + 2.6 * px, px, 2.2), eye)
            p.fillRect(QRectF(ox + 7 * px, oy + 2.6 * px, px, 2.2), eye)
        else:
            dpx(3, 2, eye, 1, 2); dpx(7, 2, eye, 1, 2)

        if mode == "THINK":
            word = self.tr["think_words"][(t // 16) % len(self.tr["think_words"])]
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            tw = p.fontMetrics().horizontalAdvance(word)
            sx = cx - (14 + tw) / 2
            p.setPen(QPen(QColor(196, 181, 253), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            ang = t * 0.52
            for k in range(6):
                ar = ang + k * (math.pi / 3.0)
                p.drawLine(QPointF(sx + 4 + math.cos(ar) * 1.2, oy - 16 + math.sin(ar) * 1.2), QPointF(sx + 4 + math.cos(ar) * 4.2, oy - 16 + math.sin(ar) * 4.2))
            p.drawText(QPointF(sx + 13, oy - 12), word)
        elif mode == "WAVE":
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(148, 226, 213))
            p.drawText(QPointF(ox + 11 * px + 4, oy + 8), "hi!")
        elif mode == "SLEEP":
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(196, 181, 253))
            p.drawText(QPointF(ox + 11 * px + 4, oy + 2 - (t % 6) * 2), "z  Z")

    def _draw_clawd_card(self, p, y):
        rect = QRectF(0.5, y, self.card_w - 1, self.clawd_h)
        self.clawd_rect = rect
        self._draw_card(p, rect)
        p.setFont(QFont("JetBrains Mono", 8))
        p.setPen(QColor(196, 181, 253, 215))
        p.drawText(QRectF(16, y + 8, 220, 16), Qt.AlignmentFlag.AlignLeft, self.tr["clawd_title"])
        p.setPen(QColor(148, 143, 168))
        p.drawText(QRectF(self.card_w - 150, y + 8, 134, 16), Qt.AlignmentFlag.AlignRight, self.tr["clawd_hint"])

        split_x = 224
        p.setPen(QPen(QColor(196, 181, 253, 32), 1.0))
        p.drawLine(QPointF(split_x, y + 32), QPointF(split_x, y + self.clawd_h - 14))

        cx = 24 + (split_x - 48) * self.pos_x
        self._draw_clawd(p, cx, y + self.clawd_h - 24)
        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
        p.setPen(QColor(245, 169, 127))
        p.drawText(QRectF(16, y + 32, 90, 14), Qt.AlignmentFlag.AlignLeft, f"● {self.mode}")

        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
        p.setPen(QColor(196, 181, 253))
        ix = split_x + 18
        p.drawText(QPointF(ix, y + 42), self.user_host)
        p.setPen(QPen(QColor(196, 181, 253, 60), 1.0))
        p.drawLine(QPointF(ix, y + 48), QPointF(self.card_w - 18, y + 48))

        rows = [
            ("OS", self.os_name),
            ("WM", self.wm_ver),
            ("Kernel", self.kernel),
            ("Shell", self.shell_name),
            ("WiFi", self.ssid),
            ("IP", self.ip_addr),
            ("Power", self.power_label),
        ]
        p.setFont(QFont("JetBrains Mono", 8))
        ry = y + 65
        for k, v in rows:
            p.setPen(QColor(148, 226, 213))
            p.drawText(QPointF(ix, ry), k)
            p.setPen(QColor(235, 230, 250))
            p.drawText(QPointF(ix + 64, ry), str(v)[:34])
            ry += 16

        for i, c in enumerate(self.SWATCHES):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(QRectF(ix + i * 24, y + self.clawd_h - 18, 18, 7), 3, 3)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._draw_header(p)
        y = self.hdr_h + 6
        self._draw_hero(p, y)
        y += self.hero_h + self.gap
        self._draw_sys_and_cal(p, y)
        y += self.sys_h
        if self.show_media:
            y += self.gap
            self._draw_media(p, y)
            y += self.media_h
        if self.show_clawd:
            y += self.gap
            self._draw_clawd_card(p, y)


def main():
    parser = argparse.ArgumentParser(description="Velvet Bento (PySide6 cross-platform)")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample values")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang

    app = QApplication(sys.argv)
    w = VelvetBentoQtWidget(cfg, cfg_path, demo=args.demo)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
