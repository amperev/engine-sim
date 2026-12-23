import os
from dataclasses import replace

import numpy as np
import pytest

from enginesim.model import Engine, Run
from enginesim.study import Study


@pytest.mark.parametrize(
    "key,low,high",
    [
        ("rpm", 1200, 4800),
        ("stroke", 82, 90),
        ("burn_start", -30, 0),
        ("intake_bar", 0.9, 1.1),
    ],
)
def test_sweep_recomputes_each_point(tmp_path, key, low, high):
    e = Engine()
    study = Study(e, key, low, high, 3)
    assert study.engines[1] == e
    assert study.engines[-1] == replace(e, **{key: high})
    assert study.table[1, 1] == Run(e).power
    for engine, (x, power, torque, imep, peak, speed) in zip(
        study.engines, study.table, strict=True
    ):
        assert x == getattr(engine, key)
        assert power == pytest.approx(torque * engine.rpm * np.pi / 30000)
        assert 100 * engine.displacement * imep == pytest.approx(torque * 4 * np.pi)
        assert peak > 0
        assert speed == pytest.approx(engine.stroke * engine.rpm / 30000)
    path = tmp_path / "sweep.csv"
    study.csv(path)
    np.testing.assert_allclose(np.loadtxt(path, delimiter=",", skiprows=1), study.table)


@pytest.mark.parametrize(
    "args",
    [
        ("no", 1, 2, 3),
        ("rpm", 1000, 1000, 10),
        ("rpm", 1000, 5000, 70),
        ("stroke", 80, 300, 3),
    ],
)
def test_invalid_point_rejected(args):
    with pytest.raises(ValueError):
        Study(Engine(), *args)


def test_sweep_dialog():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QTimer

    from enginesim.desktop import QApplication, Workbench
    from enginesim.study_view import StudyDialog

    app = QApplication.instance() or QApplication([])
    w = Workbench()
    w.show()
    dialog = StudyDialog(w)
    dialog.show()
    dialog.start.click()
    app.processEvents()
    assert not dialog.grab().isNull()
    assert dialog.table.rowCount() == 13
    dialog.quantity.setCurrentIndex(3)
    dialog.curve.selected.emit(0)
    assert dialog.curve.index == 0 and dialog.curve.quantity == 3
    assert dialog.apply.isEnabled()
    dialog.low.setValue(6200)
    assert dialog.curve.study is None and not dialog.csv.isEnabled()
    dialog.start.click()
    assert not dialog.apply.isEnabled() and "increasing" in dialog.result.text()
    dialog.close()

    def apply_high():
        d = app.activeModalWidget()
        d.start.click()
        d.table.selectRow(12)
        d.apply.click()

    QTimer.singleShot(0, apply_high)
    w.sweep.click()
    assert w.run.engine.rpm == 6000
    w.undo.click()
    assert w.run.engine == Engine()
    w.close()
