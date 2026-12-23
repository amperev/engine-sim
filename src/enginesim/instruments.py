"""Read-only desktop instruments. Draw kinematics at a selected crank angle."""

import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

INK = "#e8edf3"
MUTED = "#a0acbd"
ORANGE = "#ffae4e"
BLUE = "#66dbd0"
GRID = "#30363c"
CENTER = Qt.AlignmentFlag.AlignCenter


def text(p, x, y, w, h, value, color=MUTED, size=12, bold=False, alignment=CENTER):
    font = p.font()
    font.setPixelSize(size)
    font.setBold(bold)
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(QRectF(x, y, w, h), alignment, value)


def line(p, x1, y1, x2, y2, color=GRID, width=1):
    p.setPen(QPen(QColor(color), width))
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def circle(p, x, y, r, fill, outline):
    p.setBrush(QColor(fill))
    p.setPen(QPen(QColor(outline), 1.2))
    p.drawEllipse(QPointF(x, y), r, r)


class Mark(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(36, 36)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for x, h in [(6, 13), (15, 24), (24, 18)]:
            line(p, x, 30, x + h * 0.28, 30 - h, ORANGE, 6)
        p.end()


class Mechanism(QWidget):
    """Orthographic cylinder sections. Cylinder and crank proportions share a scale."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(185)
        self.run = None
        self.angle = 0
        self.setAccessibleName("Pistons and crank throws, slow motion")

    def paintEvent(self, event):
        if self.run is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        e = self.run.engine
        w, h = self.width(), self.height()
        n = len(e.phases)
        # Sections are shown separately, so counterweights never obscure a neighbour.
        pitch = min((w - 12) / n, 178.0)
        radius = e.stroke / 2
        crown = e.bore * 0.19
        clearance = e.stroke / (e.compression - 1)
        length = clearance + crown + e.rod + radius
        scale = min(
            (h - 42) / (length + 1.35 * radius),
            pitch / max(1.32 * e.bore, 2.6 * radius),
        )
        top = 6 + (h - 42 - (length + 1.35 * radius) * scale) / 2
        cy = top + length * scale
        r = scale * radius
        b = scale * e.bore
        length_steps = len(self.run.angle) - 1
        line(p, 12, cy, w - 12, cy)
        for j, phase in enumerate(e.phases):
            x = w / 2 + pitch * (j - (n - 1) / 2)
            a = (self.angle - phase + 360) % 720 - 360
            theta = math.radians(a)
            idx = round((a + 360) * length_steps / 720) % length_steps
            pressure = self.run.pressure[idx]
            px = x + r * math.sin(theta)
            py = cy - r * math.cos(theta)
            pin = py - math.sqrt((scale * e.rod) ** 2 - (px - x) ** 2)
            face = pin - crown * scale
            hot = e.burn_start <= a < 180 - e.evo and e.heat > 0
            label = (
                "Intake"
                if a < -180
                else "Compression"
                if a < 0
                else "Expansion"
                if a < 180
                else "Exhaust"
            )
            color = ORANGE if hot else BLUE if a < -180 + e.ivc else "#afbbcc"
            # Flow direction is set by the computed mass flux, not the stroke label.
            gas = QColor(color)
            gas.setAlphaF(0.12 + 0.76 * math.sqrt(pressure / self.run.pressure.max()))
            gradient = QLinearGradient(x, top, x, face)
            gradient.setColorAt(0, gas)
            gas.setAlphaF(gas.alphaF() * 0.45)
            gradient.setColorAt(1, gas)
            p.fillRect(QRectF(x - b / 2, top, b, face - top), gradient)
            for sign in (-1, 1):
                side = x + sign * (b / 2 + 1)
                line(
                    p,
                    side,
                    top,
                    side,
                    top + scale * (e.stroke + clearance + 1.7 * crown),
                    "#657382",
                    2,
                )
            line(p, x - b / 2 - 2, top, x + b / 2 + 2, top, "#8a98a9", 3)
            inlet = self.run.data["intake_kg_s"][idx]
            outlet = self.run.data["exhaust_kg_s"][idx]
            if (inlet or outlet) and face - top > 13 and b > 15:
                dx = -0.24 * b if inlet else 0.24 * b
                inward = inlet > 0 or outlet < 0
                origin = top + 3 if inward else top + 11
                dest = top + 11 if inward else top + 3
                line(p, x + dx, origin, x + dx, dest, color, 1.7)
                for side in (-3, 3):
                    line(
                        p, x + dx, dest, x + dx + side, (origin + dest) / 2, color, 1.7
                    )
            circle(p, x, cy, r * 1.14, "#19222c", "#44515f")
            circle(p, x, cy, r * 0.86, "#1e2935", "#344150")
            line(p, x, cy, px, py, "#637388", max(2, 0.35 * r))
            circle(p, x, cy, r * 0.23, "#394755", "#9cacbf")
            line(p, px, py, x, pin, "#a3afbd", max(2, b * 0.12))
            line(p, px, py, x, pin, "#526274", max(1, b * 0.052))
            circle(p, px, py, b * 0.104, "#667787", "#c7d0db")
            circle(p, px, py, b * 0.053, "#1d2530", "#344352")
            metal = QLinearGradient(x - b / 2, face, x + b / 2, face)
            for at, c in [
                (0, "#627185"),
                (0.32, "#dbe3e7"),
                (0.78, "#a2afbc"),
                (1, "#566679"),
            ]:
                metal.setColorAt(at, QColor(c))
            p.fillRect(QRectF(x - b * 0.485, face, b * 0.97, b * 0.34), metal)
            for fraction in (0.04, 0.09):
                line(
                    p,
                    x - b * 0.485,
                    face + b * fraction,
                    x + b * 0.485,
                    face + b * fraction,
                    "#384556",
                    max(1, b * 0.024),
                )
            circle(p, x, pin, b * 0.061, "#445262", "#e0e8ef")
            tag = f"{j + 1:02d}   {label}" if pitch > 112 else str(j + 1)
            text(p, x - pitch / 2, h - 26, pitch, 20, tag, color, 12, True)
        p.end()


class Chart(QWidget):
    picked = Signal(float)
    modes = ("Pressure", "P–V loop", "Gas torque", "Exhaust")

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(166)
        self.mode = 0
        self.run = self.reference = None
        self.angle = 0.0
        self.setAccessibleName("Cycle plot")
        self.setCursor(Qt.CursorShape.CrossCursor)

    def mousePressEvent(self, event):
        if self.mode != 1:
            t = (event.position().x() - 60) / (self.width() - 84)
            self.picked.emit(max(-360, min(360, t * 720 - 360)))

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.mousePressEvent(event)

    def series(self, r):
        if self.mode == 1:
            return r.volume, r.pressure, "cm³", "bar abs"
        if self.mode == 2:
            return r.angle[:-1], r.gas_torque, "°", "N·m"
        if self.mode == 3:
            return r.angle[:-1], r.flow, "°", "kg/s"
        return r.angle, r.pressure, "°", "bar abs"

    def paintEvent(self, event):
        if self.run is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, top, w, h = 60, 23, self.width() - 91, self.height() - 58
        x, y, xunit, yunit = self.series(self.run)
        traces = [(x, y, ORANGE)]
        if self.reference is not None:
            a, b, *_ = self.series(self.reference)
            traces.insert(0, (a, b, BLUE))
        lo = min(0, min(y.min() for _, y, _ in traces))
        hi = max(1e-9, max(y.max() for _, y, _ in traces))
        xmin, xmax = (
            (0, max(x.max() for x, _, _ in traces)) if self.mode == 1 else (-360, 360)
        )

        def xp(v):
            return left + w * (v - xmin) / (xmax - xmin)

        def yp(v):
            return top + h - h * (v - lo) / (hi - lo)

        text(p, 0, -1, 56, 12, yunit, MUTED, 11, True)
        for v in np.linspace(lo, hi, 5):
            line(p, left, yp(v), left + w, yp(v))
            num = f"{v:.2f}" if max(abs(lo), hi) < 10 else f"{v:,.0f}"
            text(
                p,
                0,
                yp(v) - 9,
                left - 9,
                18,
                num,
                MUTED,
                11,
                False,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            )
        for v in np.linspace(xmin, xmax, 5):
            pos = xp(v)
            line(p, pos, top, pos, top + h, "#465368" if v == 0 else GRID)
            label = f"{v:,.0f}{'°' if self.mode != 1 else ''}"
            text(p, pos - 32, top + h + 5, 64, 18, label, MUTED, 11)
        if self.mode == 1:
            text(p, left + w * 0.6, top + h + 5, 48, 18, xunit)
        for a, b, color in traces:
            p.setPen(QPen(QColor(color), 1.8))
            p.drawPolyline(QPolygonF([QPointF(i, j) for i, j in zip(xp(a), yp(b))]))
        idx = min(
            len(y) - 1, round((self.angle + 360) * (len(self.run.angle) - 1) / 720)
        )
        xx, yy = xp(x[idx]), yp(y[idx])
        line(p, xx, top, xx, top + h, "#e0e8f2", 1)
        circle(p, xx, yy, 4, ORANGE, INK)
        label = f"{y[idx]:,.2f} {yunit}"
        text(
            p,
            min(left + w - 130, max(left, xx - 65)),
            0,
            130,
            20,
            label,
            INK,
            12,
            True,
        )
        p.end()
