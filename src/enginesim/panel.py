"""Native workbench controls and engineering instruments."""

import math
from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .instruments import BLUE, INK, MUTED, ORANGE, circle, line, text

STYLE = """
QWidget {background:#181b1f; color:#e1e4e7; font-size:13px;}
QFrame#bar {background:#202429; border-bottom:1px solid #393e43;}
QFrame#rail {background:#111417; border-right:1px solid #353a40;}
QFrame#tools {background:#181b1f; border-right:1px solid #353a40;}
QFrame#bench {background:#191c20; border-left:1px solid #363a3f;}
QFrame#strip {background:#121518; border-top:1px solid #393d42;}
QFrame#plot {background:#15181b; border-top:1px solid #373c42;}
QFrame#footer {background:#24282c; border-top:1px solid #404449;}
QLabel,QCheckBox,QSlider,QStackedWidget,QScrollArea,QScrollArea>QWidget>QWidget {background:transparent;}
QLabel#title {font-size:17px; font-weight:700}
QLabel#section {font-size:11px; font-weight:600; letter-spacing:1.25px; color:#a4acb3;}
QLabel#big {font-family:"DejaVu Sans Mono",monospace; font-size:16px; color:#edf2f6}
QLabel#detail {color:#a6afb9; font-size:12px}
QLabel#good {color:#72d7ca; font-size:12px}
QLabel#warning {color:#ffb05a; font-size:12px}
QLabel#label {font-size:12px; color:#c3cbd1;}
QLabel#number {font-family:"DejaVu Sans Mono",monospace; font-size:12px; color:#e6e8eb;}
QLabel#caption {color:#b7bec6; font-size:11px;}
QPushButton, QLineEdit, QComboBox, QAbstractSpinBox {background:#272c31; border:1px solid #393f45; border-radius:2px; min-height:20px; padding:3px 7px;}
QAbstractSpinBox,QLineEdit {font-family:"DejaVu Sans Mono",monospace; font-size:12px; background:#101316; border:1px solid #30363b; color:#eef0f3;}
QAbstractSpinBox::up-arrow {image:url("@icons/up.svg"); width:9px; height:6px;}
QAbstractSpinBox::down-arrow {image:url("@icons/down.svg"); width:9px; height:6px;}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {background:#2e353b; width:14px; border:0;}
QAbstractSpinBox::up-button:hover,QAbstractSpinBox::down-button:hover {background:#555c62;}
QAbstractSpinBox:disabled {color:#78818b;}
QPushButton:hover,QComboBox:hover,QAbstractSpinBox:hover {background:#343a40;}
QPushButton:pressed {background:#111519}
QPushButton:focus,QComboBox:focus,QLineEdit:focus,QAbstractSpinBox:focus {border:1px solid #e8a24c}
QPushButton:disabled {color:#707980;}
QPushButton#primary {color:#191817; font-weight:600; background:#ffb04d; border:1px solid #ffb04d;}
QPushButton#primary:hover {background:#ffc673}
QPushButton#sub {background:transparent; border:1px solid transparent; border-radius:0px; color:#c4cbd0; font-size:12px;}
QPushButton#sub:hover {background:#363b40; color:white;}
QPushButton#sub:disabled {color:#666e75}
QPushButton#tool {min-height:45px; max-height:45px; border:0; padding:0; border-left:3px solid transparent; border-radius:0px; background:transparent; color:#aab4bd;}
QPushButton#tool:hover {background:#23282d;}
QPushButton#tool:checked {background:#2b2925; border-left:3px solid #ffb046;}
QPushButton#tab {background:transparent; font-size:12px; padding:4px 10px; color:#aeb6bf; border:0; border-bottom:2px solid transparent; border-radius:0px;}
QPushButton#tab:checked {color:#ffb04d;border-bottom:2px solid #ffb04d;}
QPushButton#tab:hover {background:#262b30;}
QPushButton#tool:focus,QPushButton#sub:focus,QPushButton#tab:focus {background:#373d43;}
QComboBox QAbstractItemView,QMenu {background:#202429; selection-background-color:#3e4950; padding:4px;}
QMenu::item {padding:6px 18px;}
QMenu::item:selected {background:#3e4950;}
QScrollBar:vertical {width:7px;background:#15181a;}
QScrollBar::handle:vertical {background:#464c51;min-height:32px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QSlider::groove:horizontal {background:#434950;height:3px;}
QSlider::sub-page:horizontal {background:#ffac45;}
QSlider::handle:horizontal {background:#ffba68; width:10px; margin:-5px 0; border-radius:1px;}
QCheckBox {spacing:7px;}
QCheckBox::indicator {width:11px;height:11px; border:1px solid #77828d;background:#16191e;}
QCheckBox::indicator:checked {background:#ffab46; border:2px solid #35393f;}
QCheckBox:focus {color:#ffbb61;}
QHeaderView::section {background:#262b30; padding:4px; border:0;}
QTableWidget {gridline-color:#363c42; selection-background-color:#334949; selection-color:#f7ffff;}
QToolTip {background:#293035; color:white; padding:5px; border:1px solid #59626a;}
"""

STYLE = STYLE.replace("@icons", Path(__file__).with_name("icons").as_posix())

PATHS = {
    "brand": "M2 5h20v3H2z M5 10v4l7 5 7-5v-4 M12 12v10 M7 3h10",
    "new": "M5 3h10l4 4v14H5z M14 3v5h5 M9 14h6 M12 11v6",
    "folder": "M2 8V5h7l2 2h10v3 M2 10h21l-3 10H4z",
    "save": "M3 3h15l3 3v15H3z M7 3v6h10V3 M7 21v-8h10v8",
    "undo": "M4 11l6-6 M4 11l6 6 M4 11h10q7 0 7 8",
    "redo": "M20 11l-6-6 M20 11l-6 6 M20 11H10q-7 0-7 8",
    "export": "M12 2v14 M6 10l6 6 6-6 M4 16v5h16v-5",
    "geometry": "M4 2h16v4H4z M4 8v4l5 2h6l5-2V8 M10 14l-2 5a3 3 0 1 0 6 0l-1-5 M11 10h2",
    "valves": "M6 2v12m-3 0h6l2 3H1z M18 2v16m-3 0h6l2 3H13z M3 5h6m-6 4h6m6-4h6m-6 4h6",
    "burn": "M12 2c2 6-5 6-4 12l-3-3c-4 15 17 15 15 2L16 6l-1 6c-2-2 1-6-3-10z",
    "air": "M2 7h12c7 0 4-7 1-4 M2 12h18c5 0 2-6 0-4 M2 17h12c7 0 4 7 1 4",
    "pipe": "M2 6h7c4 0 6 3 6 6s2 4 7 4v5c-10 0-12-4-12-8s-1-2-8-2z M3 4v9 M21 14v9",
    "sound": "M2 10v4m4-8v12m4-15v18m4-14v10m4-12v14m4-9v4",
    "reset": "M3 9a9 9 0 1 1 2 9 M3 3v6h6 M12 8v8 M8 12h8",
    "load": "M3 18a10 10 0 1 1 18 0z M12 15l5-7 M6 13h1 M12 6v1",
    "pin": "M8 3h8l-1 8 4 4H5l4-4z M12 15v7",
    "play": "M6 3l14 9-14 9z",
    "pause": "M8 4v16 M16 4v16",
    "graph": "M3 3v18h18 M6 15l4-6 4 3 6-8",
    "order": "M4 4h16v16H4z M8 4v16 M12 4v16 M16 4v16 M4 10h16",
}


def icon(name, color="#c5cdd2"):
    svg = f'<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    return QIcon(pix)


def label(value, style=""):
    widget = QLabel(value)
    widget.setObjectName(style)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    return widget


def button(value, slot, primary=False, symbol=None, hint="", style=""):
    item = QPushButton(value)
    item.setObjectName("primary" if primary else style)
    if symbol:
        item.setIcon(icon(symbol, "#211909" if primary else "#c7d0d8"))
        item.setIconSize(QSize(16, 16))
    if hint:
        item.setToolTip(hint)
        item.setAccessibleName(hint)
    item.clicked.connect(slot)
    return item


def row(*items):
    box = QHBoxLayout()
    box.setSpacing(7)
    for item in items:
        if item is None:
            box.addStretch()
        else:
            box.addWidget(item)
    return box


def panel(parent, name, vertical=True, pad=(0, 0, 0, 0), gap=0, stretch=0):
    frame = QFrame()
    frame.setObjectName(name)
    parent.addWidget(frame, stretch)
    layout = (QVBoxLayout if vertical else QHBoxLayout)(frame)
    layout.setContentsMargins(*pad)
    layout.setSpacing(gap)
    return layout


class Tachometer(QWidget):
    """An adaptive scale for the commanded speed. There is no modeled redline."""

    rpm = 0

    def __init__(self):
        super().__init__()
        self.setFixedHeight(148)
        self.setAccessibleName("Crankshaft speed")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x, y = self.width() / 2, 76
        scale = 8000 if self.rpm <= 8000 else 20000

        def point(f, r):
            t = math.radians(142 + 256 * f)
            return x + r * math.cos(t), y + r * math.sin(t)

        for i in range(201):
            f = i / 200
            line(
                p,
                *point(f, 64),
                *point(f, 68),
                ORANGE if f <= self.rpm / scale else "#393e44",
                2.5,
            )
        for i in range(41):
            f = i / 40
            line(
                p,
                *point(f, 53 if i % 5 == 0 else 58),
                *point(f, 62),
                INK if i % 5 == 0 else MUTED,
                1.3,
            )
            if i % 5 == 0:
                a, b = point(f, 43)
                text(p, a - 13, b - 8, 26, 16, f"{f * scale / 1000:g}", INK, 10)

        line(p, x, y, *point(self.rpm / scale, 55), ORANGE, 2.5)
        circle(p, x, y, 6, "#24282b", ORANGE)
        text(p, 0, y + 29, self.width(), 26, f"{self.rpm:,.0f}", INK, 20, True)
        text(p, 0, y + 54, self.width(), 15, "RPM   /   dial × 1000", MUTED, 10)
        p.end()


class Blueprint(QWidget):
    engine = None

    def __init__(self, head=False):
        super().__init__()
        self.head = head
        self.setFixedHeight(125)
        self.setAccessibleName("Head layout" if head else "Cylinder dimensions")

    def paintEvent(self, event):
        e = self.engine
        if e is None:
            return
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#121518"))
        w = self.width()
        x = w / 2
        for u in range(0, w, 12):
            for v in range(0, 125, 12):
                line(p, u, v, u + 1, v, "#30363b")
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.head:
            circle(p, x, 62, 54, "#1c2226", MUTED)
            if e.head:
                for port, color in (("intake", BLUE), ("exhaust", ORANGE)):
                    for a, b in e.head.centers(port, e.bore):
                        u = x + 108 * a / e.bore
                        v = 62 + 108 * b / e.bore
                        r = 54 * getattr(e.head, port + "_diameter") / e.bore
                        circle(p, u, v, r, "#22292e", color)
                        circle(p, u, v, min(3, r / 2), "#172126", color)
                text(p, 0, 51, x - 54, 20, "IN", BLUE, 11, True)
                text(p, x + 54, 51, x - 54, 20, "EX", ORANGE, 11, True)
            else:
                text(p, 0, 52, w, 20, "Manual CdA", MUTED, 12)
        else:
            scale = min(110 / e.bore, 74 / e.stroke)
            b = e.bore * scale
            x -= 12
            left, r = x - b / 2, x + b / 2
            top, bot = 32, 32 + scale * e.stroke
            line(p, x, 23, x, bot + 14, "#56616a")
            for u in [left, r]:
                line(p, u, top - 3, u, bot + 10, INK, 2)
                line(p, u, 17, u, top - 5, MUTED)
                line(p, u - 3, 24, u + 3, 18, BLUE)
            line(p, left, 21, r, 21, BLUE)
            text(p, x - 55, 1, 110, 18, f"Ø {e.bore:g}", BLUE, 11)
            for v in [top, bot]:
                line(p, left, v, r + 16, v, MUTED)
                line(p, r + 8, v + 3, r + 14, v - 3, BLUE)
            line(p, r + 11, top, r + 11, bot, BLUE)
            p.save()
            p.translate(r + 23, (top + bot) / 2)
            p.rotate(-90)
            text(p, -28, -9, 56, 18, f"{e.stroke:g}", BLUE, 11)
            p.restore()
            h = min(17, scale * e.stroke * 0.6)
            y = top + (bot - top - h) * 0.62
            p.fillRect(QRectF(left + 1, y, max(0, b - 2), h), QColor("#697885"))
            for v in [0, 3, 6]:
                if v < h:
                    line(p, left + 1, y + v, r - 1, y + v, INK if v == 0 else "#21262a")
            if h > 9:
                circle(p, x, y + h * 0.71, 3, "#121518", INK)
            text(p, w - 34, 105, 30, 18, "mm", MUTED, 10)
        p.end()


class CylinderPressures(QWidget):
    """Reference pressure sampled at each slot's local crank angle."""

    run = None
    angle = 0

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(0)
        self.setMaximumHeight(132)
        self.setAccessibleName("Cylinder pressure by slot")

    def paintEvent(self, event):
        if self.run is None or self.height() < 72:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        text(
            p,
            0,
            0,
            w,
            17,
            "CYLINDER PRESSURE",
            MUTED,
            11,
            True,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )
        phases = self.run.engine.phases
        pitch = w / len(phases)
        scale = h - 44
        peak = self.run.pressure.max()
        for i, phase in enumerate(phases):
            x = (i + 0.5) * pitch
            angle = (self.angle - phase + 360) % 720
            n = len(self.run.pressure) - 1
            idx = angle * n / 720
            k = int(idx)
            value = self.run.pressure[k] + (idx - k) * (
                self.run.pressure[k + 1] - self.run.pressure[k]
            )
            width = min(26, pitch * 0.72)
            height = max(1, scale * value / peak)
            p.fillRect(QRectF(x - width / 2, 24, width, scale), QColor("#282e34"))
            p.fillRect(
                QRectF(x - width / 2, 24 + scale - height, width, height),
                QColor(ORANGE if angle >= 360 and angle < 540 else BLUE),
            )
            if pitch >= 12:
                text(p, x - pitch / 2, h - 18, pitch, 17, str(i + 1), MUTED, 10)
        p.end()
