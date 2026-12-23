import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from enginesim.desktop import LoadTest, Workbench
from enginesim.model import PRESETS, Engine


def test_controls_and_load_dialog():
    app = QApplication.instance() or QApplication([])
    w = Workbench()
    w.show()
    app.processEvents()
    assert w.run.engine == Engine()
    assert w.viewport is not None
    view = w.viewport
    assert w.scene.currentWidget() is view
    first = view.grab().toImage()
    assert first.pixelColor(first.width() // 2, first.height() // 2).alpha() == 255
    view.orbit(0.35, -0.15)
    assert view.grab().toImage() != first
    w.home.click()
    assert view.grab().toImage() == first
    w.liners.click()
    assert view.grab().toImage() != first
    w.toggle_plot()
    assert w.graph.isHidden()
    w.toggle_plot()
    w.view.setCurrentIndex(0)
    assert w.scene.currentWidget() is w.mech
    w.view.setCurrentIndex(1)
    w.pin.click()
    w.speed.setValue(2400)
    w.solve()
    assert w.run.engine.rpm == 2400 and w.chart.reference.engine.rpm == 3000
    assert w.chart.reference.torque != w.run.torque
    w.count.setValue(3)
    w.solve()
    assert w.run.engine.phases == (0, 240, 480)
    w.phases.setText("0,0")
    w.solve()
    assert not w.export_wav.isEnabled()
    assert "Enter 3" in w.status.text()
    w.select(3)
    assert w.run.engine == list(PRESETS.values())[3] and w.listen.isEnabled()
    w.motion.click()
    w.advance()
    assert w.chart.angle == 20
    w.seek(-130)
    assert not w.clock.isActive() and w.mech.angle == -130
    for mode in range(4):
        w.mode.setCurrentIndex(mode)
        app.processEvents()
        assert w.chart.mode == mode and not w.grab().isNull()
    w.select(0)
    dialog = LoadTest(w)
    dialog.start.click()
    assert dialog.wav.isEnabled()
    assert dialog.table.item(4, 1).text() != dialog.table.item(0, 1).text()
    dialog.rows[0].setValue(1.2)
    assert not dialog.wav.isEnabled()
    dialog.close()
    w.close()


def test_editor_history_and_model_integration():
    from enginesim.catalog import CATALOG
    from enginesim.head import Head

    app = QApplication.instance() or QApplication([])
    w = Workbench()
    w.show()
    app.processEvents()
    for n, example in enumerate(CATALOG.values(), len(PRESETS)):
        w.select(n)
        assert w.run.engine == example.engine
    w.select(0)
    w.target.setValue(2.45)
    w.apply_target()
    target = w.run.engine
    assert abs(target.displacement - 2.45) < 1e-13
    assert target.stroke == 86
    w.toolbox.button(2).click()
    w.use_head.click()
    w.solve()
    assert w.run.engine.head == Head() and not w.fields["inlet_area"].isEnabled()
    assert w.plan.engine == w.viewport.run.engine == w.run.engine
    assert w.pages.currentIndex() == 2
    w.valves["intake_diameter"].setValue(100)
    w.solve()
    assert not w.export_csv.isEnabled()
    w.undo.click()
    assert w.run.engine.head == Head() and w.export_csv.isEnabled()
    w.undo.click()
    assert w.run.engine == target
    w.redo.click()
    assert w.run.engine.head == Head()
    w.undo.click()
    w.order.setText("1, 2, 4, 3")
    w.apply_order()
    assert w.run.engine.phases == (0, 180, 540, 360)
    assert not w.redo.isEnabled()
    w.order.setText("1, 1, 3, 4")
    w.apply_order()
    assert "once" in w.status.text()
    assert w.run.engine.phases == (0, 180, 540, 360)
    for i in range(6):
        w.toolbox.button(i).click()
        app.processEvents()
        assert not w.pages.grab().isNull()
    w.close()
