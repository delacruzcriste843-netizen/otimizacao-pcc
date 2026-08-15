from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from joaozinh_optimizer.ui import THEME


class UiImportTests(unittest.TestCase):
    def test_theme_has_neon_brand_and_focus_treatment(self) -> None:
        self.assertIn("#a647f5", THEME)
        self.assertIn("QLineEdit:focus", THEME)


if __name__ == "__main__":
    unittest.main()
