from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication
from joaozinh_optimizer.ui import OptimizerWindow


app = QApplication([])
window = OptimizerWindow()
assert window.windowTitle() == "JOAOZINH OPTIMIZER"
assert window.stack.count() == 10
assert window.fivem_speed_slider.minimum() == 1
assert window.fivem_speed_slider.maximum() == 20
window.resize(1100, 720)
app.processEvents()
window.resize(1280, 800)
app.processEvents()
window.close()
app.quit()
print("Smoke test da janela concluído.")
