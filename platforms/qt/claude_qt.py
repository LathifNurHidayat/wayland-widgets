#!/usr/bin/env python3
"""Claude Terminal — Cross-platform PySide6 edition (Windows 10/11 & Linux X11/GNOME)."""

import argparse
import math
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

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
DEFAULT_CONFIG = {
    "language": "en",
    "x": 42,
    "y": 540,
    "width": 648,
    "opacity": 0.56,
    "fps_ms": 180,
    "show_sysinfo": True,
    "locked": False,
}


class ClaudeQtWidget(QWidget):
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
        self.tr = CLAUDE_I18N.get(cfg["language"], CLAUDE_I18N["en"])

        self.card_w = int(cfg["width"])
        self.card_h = 206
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
        self.move(int(cfg.get("x", 42)), int(cfg.get("y", 540)))

        self._dragging = False
        self._drag_offset = QPoint(0, 0)
        self.lock_rect = QRectF(self.card_w - 108, 7, 22, 20)

        self.tick = 0
        self.mode_idx = 0
        self.pos_x = 0.5
        self.vel_x = 0.025
        self.auto_ticks = 0

        if demo:
            self.user_host = "user@desktop"
            self.os_name = "Windows 11 / Linux"
            self.wm_ver = "DWM / Wayland"
            self.cli_ver = "2.1.353 (Claude Code)"
            self.kernel = "cross-platform"
            self.shell_name = "PowerShell / zsh"
            self.ssid = "HomeWiFi-5G"
            self.ip_addr = "192.168.1.42"
            self.power_label = self.tr["not_charging"]
        else:
            self.user_host = get_user_host()
            self.os_name = get_os_name()
            self.wm_ver = get_wm_name()
            self.cli_ver = get_claude_version(self.tr["cli_missing"])
            self.kernel = get_kernel()
            self.shell_name = get_shell()
            self.ssid, self.ip_addr = get_network_info(self.tr["offline"])
            self.power_label = get_power_label(self.tr["not_charging"])
            self._net_timer = QTimer(self)
            self._net_timer.timeout.connect(self._refresh_net)
            self._net_timer.start(10_000)

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_tick)
        self._anim_timer.start(max(60, min(1000, int(cfg.get("fps_ms", 180)))))

    @property
    def mode(self):
        return self.MODES[self.mode_idx]

    def _refresh_net(self):
        self.ssid, self.ip_addr = get_network_info(self.tr["offline"])
        self.power_label = get_power_label(self.tr["not_charging"])

    def _on_tick(self):
        self.tick += 1
        self.auto_ticks += 1
        if self.mode == "WALK":
            self.pos_x += self.vel_x
            if self.pos_x >= 0.88:
                self.pos_x = 0.88; self.vel_x = -abs(self.vel_x)
            elif self.pos_x <= 0.12:
                self.pos_x = 0.12; self.vel_x = abs(self.vel_x)
        if self.auto_ticks >= 88:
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
        col = QColor(196, 181, 253, 245) if self.locked else QColor(148, 143, 168, 200)
        p.setPen(QPen(col, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = r.center().x(), r.center().y()
        sh = QPainterPath()
        if self.locked:
            sh.arcMoveTo(QRectF(cx - 2.8, cy - 4.8, 5.6, 5.6), 180)
            sh.arcTo(QRectF(cx - 2.8, cy - 4.8, 5.6, 5.6), 180, -180)
            sh.lineTo(cx + 2.8, cy - 0.2)
            sh.moveTo(cx - 2.8, cy - 2.0); sh.lineTo(cx - 2.8, cy - 0.2)
        else:
            sh.arcMoveTo(QRectF(cx - 2.8, cy - 5.6, 5.6, 5.6), 180)
            sh.arcTo(QRectF(cx - 2.8, cy - 5.6, 5.6, 5.6), 180, -180)
            sh.moveTo(cx - 2.8, cy - 2.8); sh.lineTo(cx - 2.8, cy - 0.2)
        p.drawPath(sh)
        body = QRectF(cx - 4.2, cy - 0.6, 8.4, 5.8)
        if self.locked:
            p.setBrush(col); p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(body, 1.6, 1.6)

    def _draw_clawd(self, p, cx, floor_y):
        px, mode, t = 7, self.mode, self.tick
        bob = (-1 if t % 2 == 0 else 0) if mode == "WALK" else ((-2 if t % 4 in (1, 2) else 0) if mode == "WAVE" else ((-1 if t % 6 in (2, 3) else 0) if mode == "THINK" else (1 if t % 10 >= 5 else 0)))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(10, 8, 18, 140))
        sw = 34 if bob >= 0 else 28
        p.drawEllipse(QPointF(cx, floor_y + 2), sw, 4.5)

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

        blink = (mode != "SLEEP") and (t % 22 == 0)
        if mode == "SLEEP" or blink:
            p.fillRect(QRectF(ox + 3 * px, oy + 2.6 * px, px, 2.5), eye)
            p.fillRect(QRectF(ox + 7 * px, oy + 2.6 * px, px, 2.5), eye)
        else:
            dpx(3, 2, eye, 1, 2); dpx(7, 2, eye, 1, 2)

        if mode == "THINK":
            word = self.tr["think_words"][(t // 16) % len(self.tr["think_words"])]
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            tw = p.fontMetrics().horizontalAdvance(word)
            sx = cx - (14 + tw) / 2
            p.setPen(QPen(QColor(196, 181, 253), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            ang = t * 0.52
            for k in range(6):
                ar = ang + k * (math.pi / 3.0)
                p.drawLine(
                    QPointF(sx + 4 + math.cos(ar) * 1.4, oy - 20 + math.sin(ar) * 1.4),
                    QPointF(sx + 4 + math.cos(ar) * 5.0, oy - 20 + math.sin(ar) * 5.0),
                )
            p.setPen(QColor(196, 181, 253))
            p.drawText(QPointF(sx + 14, oy - 16), word)
        elif mode == "SLEEP":
            off = (t % 10) * 1.6
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(148, 143, 168, max(64, int(255 - (t % 10) * 20))))
            p.drawText(QPointF(cx + 22, oy - 8 - off), "z")
            p.setFont(QFont("JetBrains Mono", 10, QFont.Weight.Bold))
            p.setPen(QColor(196, 181, 253, max(52, int(230 - (t % 10) * 20))))
            p.drawText(QPointF(cx + 32, oy - 20 - off), "Z")
        elif mode == "WAVE":
            p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
            p.setPen(QColor(148, 226, 213))
            tw = p.fontMetrics().horizontalAdvance("hi!")
            p.drawText(QPointF(cx - tw / 2, oy - 14), "hi!")

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        w, h = self.card_w, self.card_h

        p.setBrush(QColor(22, 19, 34, int(255 * self.opacity)))
        p.setPen(QPen(QColor(196, 181, 253, 62), 1.2))
        p.drawRoundedRect(QRectF(0.6, 0.6, w - 1.2, h - 1.2), 20, 20)

        for i, dc in enumerate([(243, 139, 168), (245, 169, 127), (148, 226, 213)]):
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(*dc))
            p.drawEllipse(QPointF(22 + i * 15, 17), 4.5, 4.5)
        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.DemiBold))
        p.setPen(QColor(167, 162, 187))
        p.drawText(QPointF(72, 21), self.tr["title"])

        self._draw_lock_icon(p)

        badge = QRectF(w - 74, 8, 56, 18)
        p.setBrush(QColor(196, 181, 253, 36))
        p.setPen(QPen(QColor(196, 181, 253, 76), 1.0))
        p.drawRoundedRect(badge, 9, 9)
        p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
        p.setPen(QColor(196, 181, 253))
        p.drawText(badge, Qt.AlignmentFlag.AlignCenter, self.mode)

        p.setPen(QPen(QColor(196, 181, 253, 36), 1.0))
        p.drawLine(1, self.hdr_h, w - 1, self.hdr_h)

        floor_y = h - 42
        if self.show_sysinfo:
            st_l, st_r = 18, 198
            p.setPen(QPen(QColor(196, 181, 253, 56), 1.0))
            p.drawLine(st_l, floor_y + 4, st_r, floor_y + 4)
            cx = st_l + 38 + (st_r - st_l - 76) * self.pos_x
            self._draw_clawd(p, cx, floor_y)

            p.setPen(QPen(QColor(196, 181, 253, 36), 1.0))
            p.drawLine(st_r + 16, self.hdr_h + 14, st_r + 16, h - 38)

            rx = st_r + 34
            p.setFont(QFont("JetBrains Mono", 9, QFont.Weight.Bold))
            p.setPen(QColor(196, 181, 253))
            p.drawText(QPointF(rx, self.hdr_h + 25), self.user_host)
            uw = p.fontMetrics().horizontalAdvance(self.user_host)
            p.setPen(QPen(QColor(245, 169, 127, 140), 1.0))
            p.drawLine(int(rx), self.hdr_h + 30, int(rx + uw), self.hdr_h + 30)

            sx = w - 146
            p.setPen(Qt.PenStyle.NoPen)
            for i, col in enumerate(self.SWATCHES):
                p.setBrush(col)
                p.drawRoundedRect(QRectF(sx + i * 21, self.hdr_h + 16, 15, 9), 3, 3)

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
            y = self.hdr_h + 45
            for k, v in rows:
                p.setFont(QFont("JetBrains Mono", 7.6, QFont.Weight.Bold))
                p.setPen(QColor(148, 226, 213))
                p.drawText(QPointF(rx, y), k)
                p.setFont(QFont("JetBrains Mono", 7.6, QFont.Weight.Normal))
                p.setPen(QColor(236, 233, 248, 240))
                p.drawText(QPointF(rx + 56, y), v if len(v) <= 34 else v[:33] + "…")
                y += 13.5
        else:
            cx = 60 + (w - 120) * self.pos_x
            self._draw_clawd(p, cx, floor_y)

        p.setPen(QPen(QColor(196, 181, 253, 30), 1.0))
        p.drawLine(16, h - 28, w - 16, h - 28)
        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
        p.setPen(QColor(196, 181, 253))
        p.drawText(QPointF(18, h - 10), "> ")
        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Normal))
        p.setPen(QColor(236, 233, 248, 220))
        cmd = f"claude --{self.mode.lower()}"
        p.drawText(QPointF(32, h - 10), cmd)
        if (self.tick // 3) % 2 == 0:
            cw = p.fontMetrics().horizontalAdvance(cmd)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 169, 127, 242))
            p.drawRect(QRectF(36 + cw, h - 20, 6.5, 12))

        p.setFont(QFont("JetBrains Mono", 7.5))
        p.setPen(QColor(148, 143, 168, 185))
        hw = p.fontMetrics().horizontalAdvance(self.tr["hint"])
        p.drawText(QPointF(w - 18 - hw, h - 10), self.tr["hint"])


def main():
    parser = argparse.ArgumentParser(description="Claude Terminal (PySide6 cross-platform)")
    parser.add_argument("--demo", action="store_true", help="Show anonymized sample values")
    parser.add_argument("--lang", choices=["en", "id"], help="Override language from config.json")
    args = parser.parse_args()

    cfg, cfg_path = load_config(APP_NAME, DEFAULT_CONFIG)
    if args.lang:
        cfg["language"] = args.lang

    app = QApplication(sys.argv)
    win = ClaudeQtWidget(cfg, cfg_path, demo=args.demo)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
