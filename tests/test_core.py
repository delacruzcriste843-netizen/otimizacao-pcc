from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from joaozinh_optimizer.system_info import fast_overview, format_bytes
from joaozinh_optimizer.windows_actions import MOUSE_SPEED_MAX, MOUSE_SPEED_MIN, protected_process, validate_mouse_speed


class CoreSafetyTests(unittest.TestCase):
    def test_formats_human_readable_storage_values(self) -> None:
        self.assertEqual(format_bytes(0), "0 B")
        self.assertEqual(format_bytes(1024), "1.0 KB")
        self.assertEqual(format_bytes(1024 * 1024), "1.0 MB")

    def test_blocks_critical_windows_processes(self) -> None:
        self.assertTrue(protected_process("lsass.exe"))
        self.assertTrue(protected_process("System"))
        self.assertFalse(protected_process("notepad.exe"))

    def test_fast_overview_skips_slow_static_queries(self) -> None:
        snapshot = fast_overview()
        self.assertIn("cpu_percent", snapshot)
        self.assertIn("uptime", snapshot)
        self.assertNotIn("gpu", snapshot)
        self.assertNotIn("windows", snapshot)

    def test_mouse_speed_accepts_only_windows_supported_range(self) -> None:
        self.assertEqual(validate_mouse_speed(MOUSE_SPEED_MIN), MOUSE_SPEED_MIN)
        self.assertEqual(validate_mouse_speed(MOUSE_SPEED_MAX), MOUSE_SPEED_MAX)
        with self.assertRaises(ValueError):
            validate_mouse_speed(0)
        with self.assertRaises(ValueError):
            validate_mouse_speed(21)


if __name__ == "__main__":
    unittest.main()
