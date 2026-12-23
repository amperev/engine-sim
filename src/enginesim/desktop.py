"""Qt workbench for a steady operating point."""

import sys
from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QSize, Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .acoustics import RATE, wav_bytes
from .catalog import CATALOG
from .design import even_phases, resize, sequence
from .head import Head
from .instruments import Chart, Mechanism
from .model import FIELDS, PRESETS, Engine, Run
from .panel import (
    STYLE,
    Blueprint,
    CylinderPressures,
    Tachometer,
    button,
    icon,
    label,
    panel,
    row,
)


class Workbench(QWidget):
    def __init__(self, engine=None):
        super().__init__()
        self.setWindowTitle("Engine Lab  /  Four-stroke workbench")
        area = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1470, area.width() - 20), min(960, area.height() - 45))
        self.setStyleSheet(STYLE)
        self.loading = False
        self.run = None
        self.sink = None
        self.fields = {}
        self.debounce = QTimer(self, singleShot=True, interval=140)
        self.debounce.timeout.connect(self.solve)
        self.clock = QTimer(self, interval=40)
        self.clock.timeout.connect(self.advance)
        self.history = []
        self.index = -1
        self.examples = {**PRESETS, **{v.name: v.engine for v in CATALOG.values()}}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        bar = panel(layout, "bar", False, (13, 7, 10, 7), 4)
        logo = label("")
        logo.setPixmap(icon("brand", "#ffb04d").pixmap(25, 25))
        bar.addWidget(logo)
        bar.addWidget(label("Engine Lab", "title"))
        bar.addSpacing(18)
        self.save_build = button(
            "Save", lambda: self.save("json"), symbol="save", style="sub"
        )
        self.save_build.setShortcut("Ctrl+S")
        self.undo = button(
            "", lambda: self.step(-1), symbol="undo", hint="Undo   Ctrl+Z", style="sub"
        )
        self.redo = button(
            "",
            lambda: self.step(1),
            symbol="redo",
            hint="Redo   Ctrl+Shift+Z",
            style="sub",
        )
        self.undo.setShortcut("Ctrl+Z")
        self.redo.setShortcut("Ctrl+Shift+Z")
        for item in (
            button(
                "New",
                lambda: self.load(Engine(phases=(0,))),
                symbol="new",
                hint="Start a single-cylinder engine",
                style="sub",
            ),
            button("Open", self.open, symbol="folder", style="sub"),
            self.save_build,
            self.undo,
            self.redo,
        ):
            bar.addWidget(item)
        bar.addStretch()
        self.preset = QComboBox()
        self.preset.setAccessibleName("Example engine")
        self.preset.addItems([*self.examples, "Custom build"])
        self.preset.setMinimumWidth(205)
        self.preset.activated.connect(self.select)
        for i, example in enumerate(CATALOG.values(), len(PRESETS)):
            self.preset.setItemData(
                i, example.variant + " • unboosted example", Qt.ItemDataRole.ToolTipRole
            )
        bar.addWidget(self.preset)
        bar.addStretch()
        self.sweep = button(
            "Sweep",
            self.study,
            symbol="graph",
            hint="Run a parameter sweep",
            style="sub",
        )
        bar.addWidget(self.sweep)
        self.export_csv = button(
            "CSV", lambda: self.save("csv"), symbol="export", style="sub"
        )
        self.export_wav = button(
            "WAV", lambda: self.save("wav"), symbol="export", style="sub"
        )
        self.listen = button("Listen   4 s", lambda: self.play(), True, "sound")
        self.listen.setFixedWidth(118)
        for item in (self.export_csv, self.export_wav, self.listen):
            bar.addWidget(item)
        body = QHBoxLayout()
        body.setSpacing(0)
        layout.addLayout(body, 1)
        self.sidebar(body)
        right = QVBoxLayout()
        right.setSpacing(0)
        body.addLayout(right, 1)
        center = QHBoxLayout()
        center.setSpacing(0)
        right.addLayout(center, 8)
        view = QVBoxLayout()
        view.setSpacing(0)
        center.addLayout(view, 1)
        self.inspect(view)
        self.instruments(panel(center, "bench", True, (13, 11, 13, 10), 7))
        plotbox = panel(right, "plot", True, (9, 2, 9, 0), 3, 3)
        self.graph = plotbox.parentWidget()
        self.plots(plotbox)
        self.status = label("", "good")
        self.status.setWordWrap(True)
        self.status.setMinimumWidth(275)
        footer = panel(layout, "footer", False, (14, 5, 14, 5), 10)
        footer.addWidget(self.status, 1)
        footer.addWidget(
            label(
                "4-stroke    /    Fixed speed    /    Indicated before friction",
                "detail",
            )
        )
        self.load(engine or Engine())
        self.preset.setFocus()

    def instruments(self, box):
        box.parentWidget().setFixedWidth(200)
        box.addWidget(label("SHAFT SPEED", "section"))
        self.gauge = Tachometer()
        box.addWidget(self.gauge)
        self.speed = self.field("rpm", FIELDS["Operating point"]["rpm"])
        self.speed_bar = QSlider(Qt.Orientation.Horizontal)
        self.speed_bar.setRange(100, 18000)
        self.speed_bar.setAccessibleName("Engine speed in rpm")
        self.speed_bar.valueChanged.connect(self.speed.setValue)
        self.speed.valueChanged.connect(self.speed_to_slider)
        self.speed.setFixedWidth(100)
        box.addLayout(row(self.speed_bar, self.speed))
        box.addSpacing(11)
        box.addWidget(label("CYCLE RESULTS", "section"))
        self.values = []
        for name in ("Volume", "Power", "Torque", "Peak p", "IMEP"):
            value = label("", "big")
            self.values.append(value)
            box.addLayout(row(label(name, "label"), None, value))
        self.bars = CylinderPressures()
        self.bars.setToolTip(
            "Pressure relative to the cycle peak. Orange marks expansion."
        )
        box.addWidget(self.bars, 1)
        self.load_test = button("Shaft load test", self.shaft, symbol="load")
        box.addWidget(self.load_test)

    def sidebar(self, body):
        tools = panel(body, "rail", True, (0, 4, 0, 0), 2)
        tools.parentWidget().setFixedWidth(49)
        self.pages = QStackedWidget()
        box = panel(body, "tools", True, (0, 0, 0, 0), 0)
        box.parentWidget().setFixedWidth(277)
        box.addWidget(self.pages)
        self.toolbox = QButtonGroup(self)
        self.toolbox.idClicked.connect(self.pages.setCurrentIndex)
        for i, (symbol, name) in enumerate(
            [
                ("geometry", "Cylinder block"),
                ("order", "Firing order"),
                ("valves", "Cylinder head"),
                ("burn", "Combustion"),
                ("air", "Gas exchange"),
                ("pipe", "Exhaust pipe"),
            ]
        ):
            tool = button("", lambda: None, symbol=symbol, hint=name, style="tool")
            tool.setIconSize(QSize(23, 23))
            tool.setFixedHeight(49)
            tool.setCheckable(True)
            tool.setChecked(i == 0)
            self.toolbox.addButton(tool, i)
            tools.addWidget(tool)
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.Shape.NoFrame)
            page = QWidget()
            area.setWidget(page)
            self.pages.addWidget(area)
            stack = QVBoxLayout(page)
            stack.setContentsMargins(14, 14, 14, 10)
            stack.setSpacing(8)
            stack.addWidget(label(name, "title"))
            stack.addSpacing(4)
            if i == 0:
                self.block_page(stack)
            elif i == 1:
                self.order_page(stack)
            elif i == 2:
                self.head_page(stack)
            else:
                self.cycle_page(stack, i)
            stack.addStretch()
        tools.addStretch()

    def note(self, box, value):
        info = label(value, "detail")
        info.setWordWrap(True)
        box.addWidget(info)

    def controls(self, stack, group):
        for key, spec in FIELDS[group].items():
            if key != "rpm":
                stack.addLayout(
                    row(label(spec[0], "label"), None, self.field(key, spec))
                )

    def block_page(self, stack):
        self.drawing = Blueprint()
        stack.addWidget(self.drawing)
        self.summary = label("", "good")
        stack.addWidget(self.summary)
        stack.addSpacing(6)
        stack.addWidget(label("GEOMETRY", "section"))
        self.count = QSpinBox()
        self.count.setRange(1, 32)
        self.count.setFixedWidth(126)
        self.count.setAccessibleName("Cylinder count")
        self.count.valueChanged.connect(self.distribute)
        stack.addLayout(row(label("Cylinders", "label"), None, self.count))
        self.controls(stack, "Geometry")
        stack.addSpacing(10)
        stack.addWidget(label("TARGET DISPLACEMENT", "section"))
        self.target = QDoubleSpinBox()
        self.target.setDecimals(4)
        self.target.setRange(0.0001, 130000)
        self.target.setSingleStep(0.1)
        self.target.setSuffix(" L")
        self.target.setAccessibleName("Target displacement")
        self.target.setValue(2)
        self.dimension = QComboBox()
        self.dimension.addItems(["Bore", "Stroke"])
        self.dimension.setAccessibleName("Dimension to solve for")
        stack.addLayout(row(self.target, self.dimension))
        stack.addWidget(button("Solve dimension", self.apply_target))
        self.note(stack, "Holds the other dimension and cylinder count fixed.")

    def apply_target(self):
        try:
            e = resize(
                self.settings(),
                self.target.value(),
                self.dimension.currentText().lower(),
            )
        except ValueError as exc:
            self.message(str(exc), True)
            return
        self.load(e)

    def order_page(self, stack):
        self.order = QLineEdit()
        self.order.setAccessibleName("Firing sequence by slot")
        stack.addWidget(label("SLOT SEQUENCE", "section"))
        stack.addWidget(self.order)
        stack.addWidget(button("Apply even intervals", self.apply_order))
        self.note(
            stack,
            "Enter each slot once, separated by commas. Slots alternate banks and can differ from factory numbering.",
        )
        stack.addSpacing(18)
        self.phases = QLineEdit()
        self.phases.textChanged.connect(self.change)
        self.phases.setAccessibleName("Firing TDC phases in degrees, comma separated")
        stack.addWidget(label("INDIVIDUAL OFFSETS", "section"))
        stack.addWidget(self.phases)
        self.note(
            stack,
            "Set any firing pattern here. Enter the firing TDC of each slot in degrees from 0 up to 720, excluding 720. Changing cylinder count resets the offsets.",
        )

    def apply_order(self):
        try:
            order = tuple(int(v) for v in self.order.text().split(","))
            if len(order) != self.count.value():
                raise ValueError
            phases = even_phases(order)
        except ValueError:
            self.message(
                f"Enter each slot from 1 to {self.count.value()} once, separated by commas.",
                True,
            )
            return
        self.phases.setText(", ".join(map(str, phases)))
        self.solve()

    def head_page(self, stack):
        self.use_head = QCheckBox("Calculate area from valves")
        self.use_head.toggled.connect(self.head_enabled)
        stack.addWidget(self.use_head)
        self.plan = Blueprint(True)
        stack.addWidget(self.plan)
        self.valves = {}
        for port in ("intake", "exhaust"):
            stack.addWidget(label(port.upper(), "section"))
            for key, title, lo, hi, step in (
                ("count", "Valves", 1, 2, 1),
                ("diameter", "Diameter", 1, 1200, 1),
                ("lift", "Max lift", 0.001, 1200, 0.25),
                ("cd", "Discharge Cd", 0.001, 1, 0.01),
            ):
                spin = QSpinBox() if key == "count" else QDoubleSpinBox()
                if key != "count":
                    spin.setDecimals(3)
                    spin.setSingleStep(step)
                    if key != "cd":
                        spin.setSuffix(" mm")
                spin.setRange(lo, hi)
                spin.setFixedWidth(126)
                spin.setKeyboardTracking(False)
                spin.setAccessibleName(port + " " + title)
                spin.valueChanged.connect(self.change)
                self.valves[port + "_" + key] = spin
                stack.addLayout(row(label(title, "label"), None, spin))
        self.area_info = label("", "good")
        self.area_info.setWordWrap(True)
        stack.addWidget(self.area_info)
        self.note(
            stack,
            "Checks disc spacing in plan view. Piston clearance and spring dynamics are unverified.",
        )

    def head_enabled(self, active):
        for spin in self.valves.values():
            spin.setEnabled(active)
        for key in ("inlet_area", "outlet_area"):
            self.fields[key].setEnabled(not active)
        self.change()

    def cycle_page(self, stack, i):
        group = ("Operating point", "Gas exchange", "Acoustics")[i - 3]
        self.controls(stack, group)
        if i == 3:
            self.wall = QCheckBox("Hohenberg wall heat transfer")
            self.wall.toggled.connect(self.change)
            stack.addWidget(self.wall)
            note = "Heat per kilogram of retained fresh air. Set zero for a motored run. Burn angles reference firing top dead center."
        elif i == 4:
            note = "CdA is peak effective area. Enabling valve geometry overrides both manual areas. Intake timing is after bottom dead center, exhaust before it."
        else:
            note = "One straight open pipe driven by exhaust mass flow. Geometry changes sound only. Set gas temperature in Gas exchange. Playback is peak normalized."
        self.note(stack, note)

    def step(self, direction):
        if direction < 0 and (
            self.debounce.isActive() or not self.save_build.isEnabled()
        ):
            self.load(self.history[self.index])
            return
        new = self.index + direction
        if 0 <= new < len(self.history):
            self.index = new
            self.load(self.history[new])

    def field(self, key, spec):
        name, units, low, high, step = spec
        spin = QDoubleSpinBox()
        spin.setDecimals(
            0
            if key == "rpm"
            else 2
            if step < 1 or key in ("bore", "stroke", "rod")
            else 1
        )
        spin.setRange(low, high)
        spin.setProperty("precision", spin.decimals())
        spin.setSingleStep(step)
        spin.setSuffix(" " + units)
        spin.setAccessibleName(name)
        spin.setKeyboardTracking(False)
        spin.setFixedWidth(126)
        spin.valueChanged.connect(self.change)
        self.fields[key] = spin
        return spin

    def speed_to_slider(self, rpm):
        self.speed_bar.blockSignals(True)
        self.speed_bar.setValue(round(rpm))
        self.speed_bar.blockSignals(False)

    def inspect(self, box):
        self.cursor = QSlider(Qt.Orientation.Horizontal)
        self.cursor.setRange(-1440, 1440)
        self.cursor.setAccessibleName("Cycle position in quarter degrees")
        self.cursor.valueChanged.connect(self.update_angle)
        self.cursor.sliderPressed.connect(self.pause)
        self.cursor.sliderReleased.connect(self.update_angle)
        self.motion = button("Slow motion", self.toggle, symbol="play", style="sub")
        self.motion.setFixedWidth(132)
        self.angle_label = label("", "warning")
        self.angle_label.setMinimumWidth(74)
        self.mech = Mechanism()
        self.scene = QStackedWidget()
        self.scene.addWidget(self.mech)
        self.chamber = label("", "detail")
        self.view = QComboBox()
        self.view.addItem("Sections")
        self.view.setAccessibleName("Assembly view")
        self.liners = QCheckBox("Liners + valves")
        self.liners.setChecked(True)
        self.home = button(
            "", self.reset_view, symbol="reset", hint="Reset camera", style="sub"
        )
        self.graph_toggle = button(
            "", self.toggle_plot, symbol="graph", hint="Show or hide plot", style="sub"
        )
        self.viewport = None
        self.liners.setToolTip("Schematic port opening • teal intake, orange exhaust")
        try:
            from .view3d import Viewport

            self.viewport = Viewport()
        except (ImportError, RuntimeError, OSError, ValueError) as exc:
            print(f"3D unavailable: {exc}", file=sys.stderr)
            self.view.setItemText(0, "Sections · 3D unavailable")
            self.view.setToolTip(str(exc))
        if self.viewport is not None:
            self.scene.addWidget(self.viewport)
            self.view.addItem("3D assembly")
            self.view.setCurrentIndex(1)
            self.viewport.setToolTip(
                "Drag to orbit  ·  Right drag to pan  ·  Scroll to zoom  ·  Double click to reset"
            )
            self.liners.toggled.connect(self.liner_visibility)
        self.view.currentIndexChanged.connect(self.select_view)
        self.select_view(self.view.currentIndex())
        toolbar = panel(box, "bar", False, (9, 5, 6, 5), 5)
        toolbar.addLayout(
            row(self.view, self.liners, self.home, None, self.graph_toggle)
        )
        box.addWidget(self.scene, 1)
        timeline = panel(box, "strip", False, (5, 5, 12, 5))
        timeline.addLayout(row(self.motion, self.cursor, self.angle_label))

    def select_view(self, index):
        self.scene.setCurrentIndex(index)
        self.liners.setVisible(index == 1)
        self.home.setVisible(index == 1)

    def toggle_plot(self):
        hidden = self.graph.isHidden()
        self.graph.setVisible(hidden)
        self.graph_toggle.setToolTip("Hide plot" if hidden else "Show plot")

    def reset_view(self):
        if self.viewport:
            self.viewport.reset()

    def liner_visibility(self, enabled):
        self.viewport.sleeves = enabled
        self.viewport.update()

    def plots(self, box):
        self.chart = Chart()
        self.chart.picked.connect(self.seek)
        self.mode = QComboBox()
        self.mode.addItems(self.chart.modes)
        self.mode.setAccessibleName("Plot quantity")
        self.mode.currentIndexChanged.connect(self.switch_plot)
        self.pin = button("Pin run", self.compare, symbol="pin", style="sub")
        self.comparison = label("", "detail")
        self.comparison.setWordWrap(True)
        self.tabs = QButtonGroup(self)
        buttons = QHBoxLayout()
        buttons.setSpacing(0)
        for i, name in enumerate(self.chart.modes):
            tab = button(
                name,
                lambda checked, index=i: self.mode.setCurrentIndex(index),
                style="tab",
            )
            tab.setCheckable(True)
            self.tabs.addButton(tab, i)
            buttons.addWidget(tab)
        buttons.addStretch()
        buttons.addWidget(self.chamber)
        buttons.addSpacing(9)
        buttons.addWidget(self.pin)
        box.addLayout(buttons)
        box.addWidget(self.comparison)
        box.addWidget(self.chart, 1)
        self.switch_plot(0)

    def switch_plot(self, index):
        self.chart.mode = index
        self.tabs.button(index).setChecked(True)
        self.chart.update()

    def select(self, index):
        if 0 <= index < len(self.examples):
            self.load(list(self.examples.values())[index])
        elif self.run:
            self.load(self.run.engine)

    def distribute(self, n):
        if not self.loading:
            self.phases.setText(
                ", ".join(map(str, even_phases(tuple(range(1, n + 1)))))
            )

    def load(self, e):
        self.loading = True
        self.preset.setCurrentText(
            next((k for k, v in self.examples.items() if v == e), "Custom build")
        )
        for key, spin in self.fields.items():
            value = getattr(e, key)
            digits = -Decimal(str(value)).as_tuple().exponent
            spin.setDecimals(max(spin.property("precision"), min(10, digits)))
            spin.setValue(value)
            spin.setProperty("loaded", (spin.value(), value))
        self.count.setValue(len(e.phases))
        self.phases.setText(", ".join(map(str, e.phases)))
        self.wall.setChecked(e.heat_transfer)
        head = e.head or Head()
        for key, item in self.valves.items():
            value = getattr(head, key)
            if isinstance(item, QDoubleSpinBox):
                item.setDecimals(
                    max(3, min(12, -Decimal(str(value)).as_tuple().exponent))
                )
                item.setMinimum(
                    min(0.001, value) if key.endswith(("_lift", "_cd")) else 1
                )
            item.setValue(value)
            item.setProperty("loaded", (item.value(), value))
        self.use_head.setChecked(e.head is not None)
        self.head_enabled(e.head is not None)
        self.loading = False
        self.solve()
        self.seek(14)

    def settings(self):
        # Qt rounds its display. Preserve exact loaded dimensions until edited.
        def reading(item):
            displayed, original = item.property("loaded")
            return original if displayed == item.value() else item.value()

        values = {key: reading(item) for key, item in self.fields.items()}
        phases = tuple(float(x) for x in self.phases.text().split(","))
        if len(phases) != self.count.value():
            raise ValueError(f"Enter {self.count.value()} phases, separated by commas")
        head = (
            Head(**{k: reading(v) for k, v in self.valves.items()})
            if self.use_head.isChecked()
            else None
        )
        return Engine(
            **values, phases=phases, heat_transfer=self.wall.isChecked(), head=head
        )

    def change(self):
        if self.loading:
            return
        self.preset.setCurrentText("Custom build")
        self.undo.setEnabled(bool(self.history))
        self.redo.setEnabled(False)
        self.stop()
        self.actions(False)
        self.debounce.start()

    def actions(self, enabled):
        for item in (
            self.save_build,
            self.sweep,
            self.export_csv,
            self.export_wav,
            self.listen,
            self.pin,
            self.load_test,
        ):
            item.setEnabled(enabled)

    def message(self, msg, error=False):
        self.status.setStyleSheet("color: #ffab72" if error else "color:#55d4d3")
        self.status.setText(msg)

    def solve(self):
        self.stop()
        self.debounce.stop()
        try:
            r = Run(self.settings())
        except (ValueError, RuntimeError) as exc:
            self.actions(False)
            self.undo.setEnabled(bool(self.history))
            self.redo.setEnabled(False)
            self.message(
                f"Showing last valid run  ·  {exc}" if self.run else str(exc), True
            )
            return
        self.run = self.mech.run = self.chart.run = r
        self.actions(True)
        e = r.engine
        if not self.history or self.history[self.index] != e:
            self.history = self.history[: self.index + 1]
            self.history.append(e)
            self.history = self.history[-100:]
            self.index = len(self.history) - 1
        self.undo.setEnabled(self.index > 0)
        self.redo.setEnabled(self.index + 1 < len(self.history))
        self.order.setText(", ".join(map(str, sequence(e))))
        self.preset.setCurrentText(
            next((k for k, v in self.examples.items() if v == e), "Custom build")
        )
        self.area_info.setText(
            f"Peak CdA in / ex   {e.port_area('intake'):.1f} / {e.port_area('exhaust'):.1f} mm²"
        )
        self.summary.setText(
            f"{e.displacement * 1000:,.1f} cm³    /    Rod ratio  {e.rod / e.stroke:.3f}"
        )
        self.gauge.rpm = e.rpm
        self.drawing.engine = self.plan.engine = e
        for widget in (self.gauge, self.drawing, self.plan):
            widget.update()
        for widget, value in zip(
            self.values,
            (
                f"{r.engine.displacement:,.2f} L",
                f"{r.power:,.1f} kW",
                f"{r.torque:,.1f} N·m",
                f"{r.pressure.max():.1f} bar",
                f"{r.imep:.2f} bar",
            ),
        ):
            widget.setText(value)

        self.message(
            f"●   Converged in {r.cycles} cycles    /    0.25° step    /    {len(r.engine.phases)} cyl"
            + (
                "    /    Example geometry, unboosted"
                if any(e == a.engine for a in CATALOG.values())
                else ""
            )
        )
        self.update_angle()
        self.delta()

    def compare(self):
        self.chart.reference = None if self.chart.reference else self.run
        self.delta()
        self.chart.update()

    def delta(self):
        ref = self.chart.reference
        self.pin.setText("Unpin" if ref else "Pin run")
        self.comparison.setVisible(ref is not None)
        self.comparison.setStyleSheet("color:#55d4d3" if ref else "")
        self.comparison.setText(
            f"Reference  ·  {ref.engine.rpm:g} rpm  /  {ref.power:.1f} kW          "
            f"Change   {self.run.power - ref.power:+.2f} kW   {self.run.torque - ref.torque:+.2f} N·m"
            if ref
            else "Pin to overlay a reference trace."
        )

    def update_angle(self):
        a = self.cursor.value() / 4
        self.mech.angle = self.chart.angle = a
        self.bars.run = self.run
        self.bars.angle = a
        self.bars.update()
        self.angle_label.setText(f"{a:+.2f}°")
        if self.run:
            i = self.cursor.value() + 1440
            self.chamber.setText(
                f"Ref   {self.run.pressure[i]:.2f} bar abs   ·   {self.run.data['temperature_k'][i]:.0f} K"
            )
        if self.viewport:
            self.viewport.run = self.run
            self.viewport.angle = a
            self.viewport.moving = self.clock.isActive() or self.cursor.isSliderDown()
            self.viewport.update()
        self.mech.update()
        self.chart.update()

    def seek(self, angle):
        self.pause()
        self.cursor.setValue(round(angle * 4))

    def pause(self):
        self.motion.setText("Slow motion")
        self.motion.setIcon(icon("play"))
        self.clock.stop()
        self.update_angle()

    def toggle(self):
        if self.clock.isActive():
            self.pause()
        else:
            self.clock.start()
            self.motion.setText("Pause")
            self.motion.setIcon(icon("pause"))

    def advance(self):
        self.cursor.setValue((self.cursor.value() + 1440 + 24) % 2880 - 1440)

    def stop(self):
        if self.sink:
            self.sink.stop()
            self.sink.deleteLater()
            self.sink = None
        self.listen.setText("Listen   4 s")

    def study(self):
        from .study_view import StudyDialog

        self.pause()
        self.stop()
        dialog = StudyDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load(dialog.curve.study.engines[dialog.curve.index])
        dialog.deleteLater()

    def shaft(self):
        self.pause()
        self.stop()
        dialog = LoadTest(self)
        dialog.exec()
        self.stop()
        dialog.deleteLater()

    def play(self, source=None):
        if self.sink:
            self.stop()
            return
        from PySide6.QtMultimedia import QAudio, QAudioFormat, QAudioSink, QMediaDevices

        device = QMediaDevices.defaultAudioOutput()
        fmt = QAudioFormat()
        fmt.setChannelCount(1)
        fmt.setSampleRate(RATE)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        if not device.isNull() and not device.isFormatSupported(fmt):
            fmt.setChannelCount(2)
        if device.isNull() or not device.isFormatSupported(fmt):
            self.message(
                "No compatible audio output. Export WAV to listen on another device.",
                True,
            )
            return
        self.sink = QAudioSink(device, fmt, self)
        self.sink.setVolume(0.24)
        self.buffer = QBuffer(self.sink)
        samples = (source or self.run.audio)()
        pcm = (samples * 32767).round().astype("int16")
        self.buffer.setData(pcm.repeat(fmt.channelCount()).tobytes())
        self.buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        self.sink.stateChanged.connect(self.audio_state)
        self.listen.setText("■   Stop")
        self.sink.start(self.buffer)
        if self.sink and self.sink.error() != QAudio.Error.NoError:
            self.stop()
            self.message("Audio output error. Export WAV to listen.", True)

    def audio_state(self, state):
        from PySide6.QtMultimedia import QAudio

        if state == QAudio.State.IdleState and self.sender() == self.sink:
            self.stop()

    def closeEvent(self, event):
        self.stop()
        self.pause()
        super().closeEvent(event)

    def open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open engine", "", "Engine (*.json)"
        )
        if path:
            try:
                self.load(Engine.load(path))
            except (TypeError, ValueError, OSError) as exc:
                QMessageBox.warning(self, "Could not load engine", str(exc))

    def save(self, kind):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save", f"engine.{kind}", f"{kind.upper()} (*.{kind})"
        )
        if path:
            try:
                if kind == "json":
                    self.run.engine.save(path)
                elif kind == "csv":
                    self.run.csv(path)
                else:
                    Path(path).write_bytes(wav_bytes(self.run.audio()))
                self.message("Saved " + Path(path).name)
            except OSError as exc:
                QMessageBox.warning(self, "Could not save file", str(exc))


class LoadTest(QDialog):
    """Shaft outputs are separate from steady-state cycle exports."""

    def __init__(self, workbench):
        super().__init__(workbench)
        self.setWindowTitle("Shaft load test")
        self.setMinimumWidth(485)
        self.workbench = workbench
        self.e = workbench.run.engine
        box = QVBoxLayout(self)
        box.setContentsMargins(20, 18, 20, 18)
        box.setSpacing(14)
        box.addWidget(label("Shaft load test", "title"))
        box.addWidget(
            label(
                f"Start  ·  {self.e.rpm:g} rpm     /     {workbench.run.torque:,.1f} N·m indicated",
                "good",
            )
        )
        note = label(
            "Illustrative loads. Enter total rotating inertia and resistance. Propeller torque scales with speed squared. The test ends after four seconds or at the speed map boundary.",
            "detail",
        )
        note.setWordWrap(True)
        box.addWidget(note)
        self.rows = []
        form = QFormLayout()
        box.addLayout(form)
        for name, unit, value in (
            ("Inertia", "kg·m²", 0.7),
            ("Constant load", "N·m", 85),
            ("Propeller at start", "N·m", 12),
        ):
            spin = QDoubleSpinBox()
            spin.setRange(0.001 if not self.rows else 0, 1e7)
            spin.setDecimals(3)
            spin.setValue(value)
            spin.setSuffix(" " + unit)
            spin.valueChanged.connect(self.reset)
            spin.setAccessibleName(name)
            self.rows.append(spin)
            form.addRow(name, spin)
        self.start = button("Run test", self.simulate, True)
        self.csv = button("Export CSV", lambda: self.save("csv"))
        self.wav = button("WAV", lambda: self.save("wav"))
        self.listen = button("Listen", self.play)
        box.addLayout(row(self.start, None, self.csv, self.wav, self.listen))
        self.result = label("", "warning")
        self.result.setWordWrap(True)
        self.result.setMinimumHeight(38)
        box.addWidget(self.result)
        self.table = QTableWidget(5, 4)
        self.table.setHorizontalHeaderLabels(
            ["Time (s)", "rpm", "Gas (N·m)", "Load (N·m)"]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setFixedHeight(185)
        box.addWidget(self.table)
        self.reset()

    def reset(self):
        self.workbench.stop()
        self.result.setText("Run the test to solve the speed history.")
        self.table.clearContents()
        for b in (self.csv, self.wav, self.listen):
            b.setEnabled(False)

    def simulate(self):
        from .shaft import Shaft

        self.reset()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.test = Shaft(self.e, *(w.value() for w in self.rows))
        except (ValueError, RuntimeError) as exc:
            self.result.setText(str(exc))
            return
        finally:
            QApplication.restoreOverrideCursor()
        s = self.test
        end = "Map boundary" if s.limited else "Complete"
        self.result.setText(
            f"{end}  ·  {s.time[-1]:.3f} s   /   {s.rpm[-1]:,.1f} rpm\nKinetic energy change   {(s.energy[-1] - s.energy[0]) / 1000:+,.2f} kJ"
        )
        for i in range(5):
            index = round(i * (len(s.time) - 1) / 4)
            for j, values in enumerate((s.time, s.rpm, s.torque, s.load)):
                self.table.setItem(i, j, QTableWidgetItem(f"{values[index]:,.3f}"))
        for b in (self.csv, self.wav, self.listen):
            b.setEnabled(True)

    def play(self):
        self.workbench.play(self.test.audio)
        if self.workbench.sink is None:
            self.result.setText(self.workbench.status.text())

    def save(self, kind):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export load test", f"shaft.{kind}", f"{kind.upper()} (*.{kind})"
        )
        if path:
            try:
                if kind == "wav":
                    Path(path).write_bytes(wav_bytes(self.test.audio()))
                else:
                    self.test.csv(path)
            except OSError as exc:
                QMessageBox.warning(self, "Could not export", str(exc))


def launch(engine):
    app = QApplication([sys.argv[0]])
    app.setStyle("Fusion")
    app.setFont(QFont("DejaVu Sans", 10))
    window = Workbench(engine)
    window.show()
    return app.exec()
