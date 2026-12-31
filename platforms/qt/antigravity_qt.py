#!/usr/bin/env python3
"""Antigravity Terminal — Cross-platform PySide6 edition (Windows 10/11 & Linux X11/GNOME)."""

import argparse
import math
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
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
from shared.i18n import ANTIGRAVITY_I18N  # noqa: E402
from shared.sysinfo import (  # noqa: E402
    get_agy_version,
    get_kernel,
    get_network_info,
    get_os_name,
    get_shell,
    get_user_host,
    get_wm_name,
)

APP_NAME = "antigravity-terminal"
DEFAULT_CONFIG = {
    "language": "en",
    "x": 42,
    "y": 760,
    "width": 656,
    "opacity": 0.56,
    "fps_ms": 60,
    "show_sysinfo": True,
    "locked": False,
}


def make_arch_path(wb=54.0, hb=56.0):
    p = QPainterPath()
    p.moveTo(-wb * 0.50, hb * 0.44)
    p.cubicTo(-wb * 0.44, -hb * 0.12, -wb * 0.28, -hb * 0.52, 0.0, -hb * 0.52)
    p.cubicTo(wb * 0.28, -hb * 0.52, wb * 0.44, -hb * 0.12, wb * 0.50, hb * 0.44)
    p.cubicTo(wb * 0.51, hb * 0.54, wb * 0.34, hb * 0.54, wb * 0.26, hb * 0.43)
    p.cubicTo(wb * 0.16, hb * 0.16, -wb * 0.16, hb * 0.16, -wb * 0.26, hb * 0.43)
    p.cubicTo(-wb * 0.34, hb * 0.54, -wb * 0.51, hb * 0.54, -wb * 0.50, hb * 0.44)
    p.closeSubpath()
    return p


def draw_star4(painter, cx, cy, r_outer, angle_rad, color):
    painter.save()
    painter.translate(cx, cy)
    painter.rotate(math.degrees(angle_rad))
    r_inner = r_outer * 0.28
    path = QPainterPath()
    for i in range(8):
        rad = r_outer if i % 2 == 0 else r_inner
        a = i * (math.pi / 4.0)
        pt = QPointF(math.cos(a) * rad, math.sin(a) * rad)
        path.moveTo(pt) if i == 0 else path.lineTo(pt)
    path.closeSubpath()
    painter.fillPath(path, color)
    painter.restore()


class AntigravityQtWidget(QWidget):
    MODES = ["FLOAT", "THINK", "BOOST", "DRIFT"]
    SWATCHES = [
        QColor(49, 44, 70),
        QColor(56, 189, 248),
        QColor(96, 165, 250),
        QColor(129, 140, 248),
        QColor(196, 181, 253),
        QColor(245, 169, 127),
    ]

    def __init__(self, cfg, cfg_path, demo=False):
        super().__init__()
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.demo = demo
        self.tr = ANTIGRAVITY_I18N.get(cfg["language"], ANTIGRAVITY_I18N["en"])

        self.card_w = int(cfg["width"])
        self.card_h = 204
        self.hdr_h = 34
        self.opacity = max(0.08, min(1.0, float(cfg["opacity"])))
        self.locked = bool(cfg.get("locked", False))
        self.show_sysinfo = bool(cfg.get("show_sysinfo", True))

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnBottomHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setFixedSize(self.card_w, self.card_h)
        self.move(int(cfg.get("x", 42)), int(cfg.get("y", 760)))

        self._dragging = False
        self._drag_offset = QPoint(0, 0)
        self.lock_rect = QRectF(self.card_w - 108, 7, 22, 20)

        self.t = 0.0
        self.tick = 0
        self.mode_idx = 0
        self.auto_ticks = 0

        if demo:
            self.user_host = "user@desktop"
            self.os_name = "Windows 11 / Linux"
            self.wm_ver = "DWM / Wayland"
            self.cli_ver = "agy 1.6.6"
            self.kernel = "cross-platform"
            self.shell_name = "PowerShell / zsh"
            self.ssid = "HomeWiFi-5G"
            self.ip_addr = "192.168.1.42"
        else:
            self.user_host = get_user_host()
            self.os_name = get_os_name()
            self.wm_ver = get_wm_name()
            self.cli_ver = get_agy_version(self.tr["cli_missing"])
            self.kernel = get_kernel()
            self.shell_name = get_shell()
            self.ssid, self.ip_addr = get_network_info(self.tr["offline"])
            self._net_timer = QTimer(self)
            self._net_timer.timeout.connect(self._refresh_net)
            self._net_timer.start(10_000)

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_tick)
        self._anim_timer.start(max(30, min(300, int(cfg.get("fps_ms", 60)))))

    @property
    def mode(self):
        return self.MODES[self.mode_idx]

    def _refresh_net(self):
        self.ssid, self.ip_addr = get_network_info(self.tr["offline"])

    def _on_tick(self):
        self.tick += 1
        self.t += 0.09
        self.auto_ticks += 1
        if self.auto_ticks >= 220:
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
        # Body click cycles animation pose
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

    def _draw_lock_icon(self, p):
        r = self.lock_rect
        col = QColor(56, 189, 248, 245) if self.locked else QColor(148, 163, 204, 200)
        p.setPen(QPen(col, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = r.center().x(), r.center().y()
        shackle = QPainterPath()
        if self.locked:
            shackle.arcMoveTo(QRectF(cx - 2.8, cy - 4.8, 5.6, 5.6), 180)
            shackle.arcTo(QRectF(cx - 2.8, cy - 4.8, 5.6, 5.6), 180, -180)
            shackle.lineTo(cx + 2.8, cy - 0.2)
            shackle.moveTo(cx - 2.8, cy - 2.0)
            shackle.lineTo(cx - 2.8, cy - 0.2)
        else:
            shackle.arcMoveTo(QRectF(cx - 2.8, cy - 5.6, 5.6, 5.6), 180)
            shackle.arcTo(QRectF(cx - 2.8, cy - 5.6, 5.6, 5.6), 180, -180)
            shackle.moveTo(cx - 2.8, cy - 2.8)
            shackle.lineTo(cx - 2.8, cy - 0.2)
        p.drawPath(shackle)
        body = QRectF(cx - 4.2, cy - 0.6, 8.4, 5.8)
        if self.locked:
            p.setBrush(col)
            p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(body, 1.6, 1.6)

    def _draw_character(self, p, base_cx, floor_y):
        mode, t = self.mode, self.t
        if mode == "FLOAT":
            dx, dy = math.sin(t * 0.65) * 18.0, math.sin(t * 1.30) * 7.0 - 16.0
            tilt, sy = math.degrees(math.sin(t * 0.65) * 0.08), 1.0 + math.sin(t * 1.30) * 0.025
        elif mode == "THINK":
            dx, dy = math.sin(t * 0.50) * 5.0, math.sin(t * 1.60) * 4.5 - 20.0
            tilt, sy = math.degrees(math.sin(t * 0.80) * 0.11), 1.0
        elif mode == "BOOST":
            wv = abs(math.sin(t * 1.75))
            dx, dy = math.sin(t * 0.90) * 4.0, -14.0 - wv * 24.0
            tilt, sy = math.degrees(math.sin(t * 0.90) * 0.05), 1.0 + wv * 0.08
        else:
            dx, dy = math.sin(t * 0.35) * 4.0, math.sin(t * 0.70) * 3.5 - 9.0
            tilt, sy = math.degrees(-0.10 + math.sin(t * 0.35) * 0.04), 0.97

        cx, cy = base_cx + dx, floor_y - 26.0 + dy
        hn = max(0.25, min(1.0, 1.0 + dy / 56.0))

        # Floor glow
        p.save()
        p.translate(cx, floor_y + 1)
        p.scale(34.0 * (0.65 + 0.35 * hn), 6.2)
        rg = QRadialGradient(0, 0, 1.0)
        if mode == "BOOST":
            rg.setColorAt(0.0, QColor(56, 189, 248, 155))
            rg.setColorAt(0.55, QColor(196, 181, 253, 64))
        else:
            rg.setColorAt(0.0, QColor(96, 165, 250, int(110 * hn)))
            rg.setColorAt(0.6, QColor(129, 140, 248, int(36 * hn)))
        rg.setColorAt(1.0, QColor(19, 17, 28, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rg)
        p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
        p.restore()

        # BOOST ripples
        if mode == "BOOST":
            for ri in range(2):
                pr = (t * 1.1 + ri * 0.5) % 1.0
                p.save()
                p.translate(cx, cy + 28 + pr * 28)
                p.scale(14 + pr * 20, 4.2)
                p.setPen(QPen(QColor(56, 189, 248, int((1.0 - pr) * 190)), 1.4 / 4.2))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
                p.restore()

        # Floating sparkles
        spark_cols = [(56, 189, 248), (196, 181, 253), (245, 169, 127)]
        for si in range(3):
            pr = (t * 0.22 + si * 0.33) % 1.0
            sx = base_cx + math.sin(t * 0.5 + si * 2.1) * 52.0
            sy_p = floor_y - 12 - pr * 96.0
            sa = int(math.sin(pr * math.pi) * (195 if mode != "DRIFT" else 115))
            r_c, g_c, b_c = spark_cols[si]
            draw_star4(p, sx, sy_p, 4.2 if si == 0 else 3.0, t * 0.6 + si, QColor(r_c, g_c, b_c, sa))

        orbs = [(0.0, QColor(56, 189, 248)), (2.09, QColor(196, 181, 253)), (4.18, QColor(245, 169, 127))]
        if mode == "THINK":
            for ph, c in orbs:
                ang = t * 1.45 + ph
                if math.sin(ang) < 0:
                    c_back = QColor(c.red(), c.green(), c.blue(), 170)
                    p.setPen(Qt.PenStyle.NoPen); p.setBrush(c_back)
                    p.drawEllipse(QPointF(cx + math.cos(ang) * 44, cy + math.sin(ang) * 14), 4.5, 4.5)

        # Halo behind body
        halo = QRadialGradient(cx, cy - 2, 44)
        halo.setColorAt(0.0, QColor(96, 165, 250, 62))
        halo.setColorAt(1.0, QColor(19, 17, 28, 0))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(halo)
        p.drawEllipse(QPointF(cx, cy - 2), 44, 44)

        # Body
        p.save()
        p.translate(cx, cy)
        p.rotate(tilt)
        p.scale(1.0 / math.sqrt(sy), sy)
        grad = QLinearGradient(-26, -28, 28, 26)
        grad.setColorAt(0.0, QColor(56, 189, 248))
        grad.setColorAt(0.42, QColor(96, 165, 250))
        grad.setColorAt(0.75, QColor(129, 140, 248))
        grad.setColorAt(1.0, QColor(196, 181, 253))
        arch = make_arch_path(54.0, 56.0)
        p.setBrush(grad)
        p.setPen(QPen(QColor(236, 246, 255, 118), 1.2))
        p.drawPath(arch)

        elx = math.sin(t * 0.65) * 2.2 if mode == "FLOAT" else (2.0 if mode == "THINK" else 0.0)
        ey = -6.0
        blink = mode in ("FLOAT", "THINK") and (self.tick % 56 in (0, 1))
        if mode == "DRIFT" or blink:
            p.setPen(QPen(QColor(19, 17, 28, 230), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for ex in (-8.5, 8.5):
                ep = QPainterPath()
                ep.moveTo(ex - 4, ey); ep.cubicTo(ex - 2, ey + 2.5, ex + 2, ey + 2.5, ex + 4, ey)
                p.drawPath(ep)
        elif mode == "BOOST":
            p.setPen(QPen(QColor(19, 17, 28, 235), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for ex in (-8.5, 8.5):
                ep = QPainterPath()
                ep.moveTo(ex - 4, ey + 2); ep.cubicTo(ex - 2, ey - 3.5, ex + 2, ey - 3.5, ex + 4, ey + 2)
                p.drawPath(ep)
        else:
            for ex in (-8.5 + elx, 8.5 + elx):
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(19, 17, 28, 242))
                p.drawEllipse(QPointF(ex, ey), 3.6, 5.2)
                p.setBrush(QColor(240, 250, 255, 245))
                p.drawEllipse(QPointF(ex - 1.1, ey - 1.9), 1.4, 1.4)

        if mode in ("FLOAT", "BOOST"):
            p.setPen(QPen(QColor(19, 17, 28, 170), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.BrushStyle.NoBrush)
            sm = QPainterPath()
            sm.moveTo(-3.2 + elx * 0.6, ey + 7.5)
            sm.cubicTo(-1.2 + elx * 0.6, ey + 9.8, 1.2 + elx * 0.6, ey + 9.8, 3.2 + elx * 0.6, ey + 7.5)
            p.drawPath(sm)
        p.restore()

        if mode == "THINK":
            for ph, c in orbs:
                ang = t * 1.45 + ph
                if math.sin(ang) >= 0:
                    ox, oy = cx + math.cos(ang) * 44, cy + math.sin(ang) * 14
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(c.red(), c.green(), c.blue(), 58))
                    p.drawEllipse(QPointF(ox, oy), 7.5, 7.5)
                    p.setBrush(c)
                    p.drawEllipse(QPointF(ox, oy), 4.6, 4.6)
            word = self.tr["think_words"][(self.tick // 44) % len(self.tr["think_words"])]
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(196, 181, 253, 250))
            tw = p.fontMetrics().horizontalAdvance(word)
            lx = base_cx - (14 + tw) / 2
            draw_star4(p, lx + 4, cy - 42, 4.8, t * 0.9, QColor(56, 189, 248, 250))
            p.drawText(QPointF(lx + 14, cy - 38), word)
        elif mode == "BOOST":
            word = self.tr["boost_word"]
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(56, 189, 248, 250))
            tw = p.fontMetrics().horizontalAdvance(word)
            p.drawText(QPointF(cx - tw / 2, cy - 38), word)
        elif mode == "DRIFT":
            off = (self.tick % 28) * 0.75
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(148, 163, 204, max(60, int(240 - (self.tick % 28) * 6))))
            p.drawText(QPointF(cx + 22, cy - 18 - off), "z")
            p.setFont(QFont("JetBrains Mono", 10, QFont.Weight.Bold))
            p.setPen(QColor(196, 181, 253, max(50, int(230 - (self.tick % 28) * 6))))
            p.drawText(QPointF(cx + 31, cy - 30 - off), "Z")

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        w, h = self.card_w, self.card_h

        # Glass card background
        card_rect = QRectF(0.6, 0.6, w - 1.2, h - 1.2)
        p.setBrush(QColor(22, 19, 34, int(255 * self.opacity)))
        p.setPen(QPen(QColor(96, 165, 250, 74), 1.2))
        p.drawRoundedRect(card_rect, 20, 20)

        # Header dots & title
        for i, dc in enumerate([(56, 189, 248), (129, 140, 248), (196, 181, 253)]):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(*dc))
            p.drawEllipse(QPointF(22 + i * 15, 17), 4.5, 4.5)
        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.DemiBold))
        p.setPen(QColor(167, 180, 208))
        p.drawText(QPointF(72, 21), self.tr["title"])

        # Lock button icon
        self._draw_lock_icon(p)

        # Mode badge
        badge = QRectF(w - 74, 8, 56, 18)
        p.setBrush(QColor(56, 189, 248, 36))
        p.setPen(QPen(QColor(56, 189, 248, 92), 1.0))
        p.drawRoundedRect(badge, 9, 9)
        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
        p.setPen(QColor(56, 189, 248))
        p.drawText(badge, Qt.AlignmentFlag.AlignCenter, self.mode)

        # Header divider
        p.setPen(QPen(QColor(129, 140, 248, 42), 1.0))
        p.drawLine(1, self.hdr_h, w - 1, self.hdr_h)

        floor_y = h - 42
        if self.show_sysinfo:
            stage_l, stage_r = 18, 198
            p.setPen(QPen(QColor(96, 165, 250, 42), 1.0))
            p.drawLine(stage_l, floor_y + 4, stage_r, floor_y + 4)
            self._draw_character(p, (stage_l + stage_r) / 2.0, floor_y)

            p.setPen(QPen(QColor(129, 140, 248, 42), 1.0))
            p.drawLine(stage_r + 16, self.hdr_h + 14, stage_r + 16, h - 38)

            rx = stage_r + 34
            p.setFont(QFont("JetBrains Mono", 9, QFont.Weight.Bold))
            p.setPen(QColor(56, 189, 248))
            p.drawText(QPointF(rx, self.hdr_h + 28), self.user_host)
            uw = p.fontMetrics().horizontalAdvance(self.user_host)
            p.setPen(QPen(QColor(196, 181, 253, 140), 1.0))
            p.drawLine(int(rx), self.hdr_h + 33, int(rx + uw), self.hdr_h + 33)

            sx = w - 146
            p.setPen(Qt.PenStyle.NoPen)
            for i, col in enumerate(self.SWATCHES):
                p.setBrush(col)
                p.drawRoundedRect(QRectF(sx + i * 21, self.hdr_h + 18, 15, 9), 3, 3)

            rows = [
                ("OS", self.os_name),
                ("WM", self.wm_ver),
                ("CLI", self.cli_ver),
                ("Kernel", self.kernel),
                ("Shell", self.shell_name),
                ("WiFi", self.ssid),
                ("IP", self.ip_addr),
            ]
            y = self.hdr_h + 49
            for k, v in rows:
                p.setFont(QFont("JetBrains Mono", 7.8, QFont.Weight.Bold))
                p.setPen(QColor(129, 140, 248))
                p.drawText(QPointF(rx, y), k)
                p.setFont(QFont("JetBrains Mono", 7.8, QFont.Weight.Normal))
                p.setPen(QColor(236, 233, 248, 240))
                p.drawText(QPointF(rx + 56, y), v if len(v) <= 34 else v[:33] + "…")
                y += 14.5
        else:
            self._draw_character(p, w / 2.0, floor_y)

        # Prompt line
        p.setPen(QPen(QColor(129, 140, 248, 36), 1.0))
        p.drawLine(16, h - 28, w - 16, h - 28)
        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
        p.setPen(QColor(56, 189, 248))
        p.drawText(QPointF(18, h - 10), "> ")
        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Normal))
        p.setPen(QColor(236, 233, 248, 220))
        cmd = f"agy --{self.mode.lower()}"
        p.drawText(QPointF(32, h - 10), cmd)
        if (self.tick // 8) % 2 == 0:
            cw = p.fontMetrics().horizontalAdvance(cmd)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(196, 181, 253, 242))
            p.drawRect(QRectF(36 + cw, h - 20, 6.5, 12))

        p.setFont(QFont("JetBrains Mono", 7.5))
        p.setPen(QColor(148, 163, 204, 185))
        hw = p.fontMetrics().horizontalAdvance(self.tr["hint"])
        p.drawText(QPointF(w - 18 - hw, h - 10), self.tr["hint"])


def main():
    parser = argparse.ArgumentParser(description="Antigravity Terminal (PySide6 cross-platform)")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample values")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang

    app = QApplication(sys.argv)
    win = AntigravityQtWidget(cfg, cfg_path, demo=args.demo)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
