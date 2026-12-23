"""Sweep design inputs and apply a selected operating point to the workbench."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QHeaderView,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .instruments import BLUE, INK, ORANGE, circle, line, text
from .panel import button, label, row
from .study import METRICS, PARAMETERS, Study


class Curve(QWidget):
    selected = Signal(int)
    study = None
    quantity = 0
    index = -1

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(162)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setAccessibleName("Sampled results for selected quantity")

    def mousePressEvent(self, event):
        if self.study is None:
            return
        last = len(self.study.table) - 1
        self.selected.emit(
            max(
                0,
                min(
                    last,
                    round((event.position().x() - 70) * last / (self.width() - 105)),
                ),
            )
        )

    def paintEvent(self, event):
        if self.study is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x = self.study.table[:, 0]
        y = self.study.table[:, self.quantity + 1]
        lo, hi = y.min(), y.max()
        pad = max(0.08 * (hi - lo), abs(hi) * 0.001, 0.0001)
        lo -= pad
        hi += pad
        w, h = self.width() - 105, self.height() - 46

        def xp(i):
            return 70 + w * i / (len(x) - 1)

        def yp(v):
            return 16 + h * (hi - v) / (hi - lo)

        for i in range(5):
            v = lo + i * (hi - lo) / 4
            line(p, 70, yp(v), 70 + w, yp(v))
            text(p, 0, yp(v) - 10, 65, 20, f"{v:.5g}", size=11)
        intervals = min(7, len(x) - 1)
        tick_rows = {round(i * (len(x) - 1) / intervals) for i in range(intervals + 1)}
        for i in range(len(x)):
            if i:
                line(p, xp(i - 1), yp(y[i - 1]), xp(i), yp(y[i]), BLUE, 1.8)
            if i in tick_rows:
                text(p, xp(i) - 34, h + 20, 68, 20, f"{x[i]:.5g}", size=11)
        for i, v in enumerate(y):
            if i == self.index:
                line(p, xp(i), 16, xp(i), 16 + h, ORANGE)
            circle(
                p,
                xp(i),
                yp(v),
                4 if i == self.index else 3,
                ORANGE if i == self.index else "#171a1d",
                INK if i == self.index else BLUE,
            )
        p.end()


class StudyDialog(QDialog):
    def __init__(self, workbench):
        super().__init__(workbench)
        self.setWindowTitle("Engine Lab    /    Parameter sweep")
        self.engine = workbench.run.engine
        self.resize(806, 622)
        box = QVBoxLayout(self)
        box.setContentsMargins(17, 15, 17, 15)
        box.setSpacing(10)
        self.key = QComboBox()
        for key, spec in PARAMETERS.items():
            self.key.addItem(spec[0], key)
        self.low = QDoubleSpinBox()
        self.high = QDoubleSpinBox()
        self.count = QSpinBox()
        self.count.setRange(2, 41)
        self.count.setValue(13)
        self.start = button("Run sweep", self.simulate, True)
        self.start.setDefault(True)
        box.addLayout(
            row(
                self.key,
                label("From", "label"),
                self.low,
                label("to", "label"),
                self.high,
                label("Points", "label"),
                self.count,
                None,
                self.start,
            )
        )
        self.quantity = QComboBox()
        self.quantity.addItems(METRICS)
        self.quantity.currentIndexChanged.connect(self.update_metric)
        self.result = label("", "good")
        self.result.setWordWrap(True)
        result_row = row(self.quantity, self.result)
        result_row.setStretch(1, 1)
        box.addLayout(result_row)
        self.curve = Curve()
        box.addWidget(self.curve, 1)
        self.table = QTableWidget(0, len(METRICS) + 1)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.currentCellChanged.connect(self.highlight)
        self.curve.selected.connect(self.table.selectRow)
        box.addWidget(self.table, 1)
        note = label(
            "Each row is a steady calculation. Only the selected input varies. Power and torque are indicated before friction.",
            "detail",
        )
        note.setWordWrap(True)
        box.addWidget(note)
        self.csv = button("Export CSV", self.export, symbol="export")
        self.apply = button("Use selected point", self.accept, True)
        box.addLayout(row(self.csv, None, button("Close", self.reject), self.apply))
        for edit, name in zip(
            (self.low, self.high, self.count), ("From", "To", "Points"), strict=True
        ):
            edit.setAccessibleName(name)
            edit.valueChanged.connect(self.reset)
        self.key.currentIndexChanged.connect(self.select_input)
        self.select_input()

    def select_input(self):
        key = self.key.currentData()
        name, unit, low, high, step = PARAMETERS[key]
        self.table.setHorizontalHeaderLabels([f"{name} · {unit}", *METRICS])
        v = getattr(self.engine, key)
        span = max(3 * step, 0.15 * abs(v))
        limits = (0.5 * v, 2 * v) if key == "rpm" else (v - span, v + span)
        for edit, value in zip((self.low, self.high), limits, strict=True):
            edit.setDecimals(0 if key == "rpm" else 2)
            edit.setRange(low, high)
            edit.setSingleStep(step)
            edit.setSuffix(" " + unit)
            edit.setValue(value)
        self.reset()

    def reset(self):
        self.apply.setEnabled(False)
        self.csv.setEnabled(False)
        self.curve.study = None
        self.curve.index = -1
        self.curve.update()
        self.table.setRowCount(0)
        self.result.setText(
            "Run a sweep, then choose a point on the plot or in the table."
        )
        self.result.setStyleSheet("")

    def update_metric(self, index):
        self.curve.quantity = index
        self.curve.update()

    def simulate(self):
        self.reset()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            study = Study(
                self.engine,
                self.key.currentData(),
                self.low.value(),
                self.high.value(),
                self.count.value(),
            )
        except ValueError as exc:
            self.result.setStyleSheet("color:#ffae4e")
            self.result.setText(str(exc))
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.curve.study = study
        self.table.setRowCount(len(study.table))
        for i, values in enumerate(study.table):
            for j, x in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(f"{x:.6g}"))
        self.csv.setEnabled(True)
        nearest = abs(study.table[:, 0] - getattr(self.engine, study.key)).argmin()
        self.table.selectRow(int(nearest))

    def highlight(self, index):
        self.curve.index = index
        self.curve.update()
        self.apply.setEnabled(index >= 0)
        if index >= 0:
            point = self.curve.study.table[index]
            unit = PARAMETERS[self.curve.study.key][1]
            self.result.setText(
                f"{point[0]:.6g} {unit}     /     {point[1]:.2f} kW     /     {point[2]:.2f} N·m     /     {point[4]:.2f} bar abs"
            )

    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save sweep", "sweep.csv", "CSV (*.csv)"
        )
        if path:
            try:
                self.curve.study.csv(path)
            except OSError as exc:
                self.result.setText(str(exc))
