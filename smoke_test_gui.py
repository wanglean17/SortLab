import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, ".")
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow

app = QApplication([])
w = MainWindow()
w.resize(1366, 768)
w.show()
t = w.visualization_tab
for i in range(t.algo_combo.count()):
    t.algo_combo.setCurrentIndex(i)
    t.type_combo.setCurrentIndex(i % t.type_combo.count())
    t._generate()
    n = 0
    while t._next_step():
        n += 1
    print(t.algorithm.id, "steps", n, t.pure_time_label.text(), t._stat_labels["comparisons"].text())
    assert t._finished

# все вкладки, обе темы
for dark in (False, True):
    if w._dark != dark:
        w.toggle_theme()
    for i in range(w.tabs.count()):
        w.tabs.setCurrentIndex(i)
        app.processEvents()
        assert not w.grab().isNull()
        print("tab", i, w.tabs.tabText(i), "dark" if dark else "light")
    sub = w.learning_tab.sub_tabs
    for i in range(sub.count()):
        sub.setCurrentIndex(i)
        app.processEvents()
        assert not w.grab().isNull()

# запуск фоновых расчётов
c = w.comparison_tab
c.size_spin.setValue(200)
c.start_comparison(); c._worker.wait(); app.processEvents()
assert c.table.rowCount() == 6
e = w.experiment_tab
e.repeats_spin.setValue(1)
e.start_experiment(); e._worker.wait(); app.processEvents()
assert e.table.rowCount() == 24
with tempfile.TemporaryDirectory() as d:
    assert c.export_csv(os.path.join(d, "a.csv")) and c.export_png(os.path.join(d, "a.png"))
    assert e.export_csv(os.path.join(d, "b.csv")) and e.export_png(os.path.join(d, "b.png"))
w.close()
print("OK")
