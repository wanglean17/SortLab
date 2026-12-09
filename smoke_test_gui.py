import os, sys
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
t.type_combo.setCurrentIndex(0); t.size_spin.setValue(25); t._generate()
for _ in range(15): t._next_step()
os.makedirs("scratch", exist_ok=True)
w.grab().save(r"C:\Users\OPERATOR EGOR\.gemini\antigravity\brain\691629db-4cfd-489e-a91e-ee46f0f99eba\scratch\light.png")
w.toggle_theme()
w.grab().save(r"C:\Users\OPERATOR EGOR\.gemini\antigravity\brain\691629db-4cfd-489e-a91e-ee46f0f99eba\scratch\dark.png")
for i in range(w.tabs.count()):
    w.tabs.setCurrentIndex(i); w.grab()
print("OK")
