from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DistributionTests(unittest.TestCase):
    def test_build_script_creates_a_complete_portable_folder(self) -> None:
        script = (ROOT / "build_exe.bat").read_text(encoding="utf-8")
        self.assertIn("--onedir", script)
        self.assertIn("xcopy", script)
        self.assertIn("JOAOZINH_OPTIMIZER_PORTATIL.zip", script)
        self.assertIn("-m PyInstaller", script)
        self.assertIn("ICON_OPTION", script)

    def test_release_instructions_protect_internal_runtime_files(self) -> None:
        instructions = (ROOT / "distribution_files" / "LEIA_ANTES.txt").read_text(encoding="utf-8")
        self.assertIn("Extraia o ZIP inteiro", instructions)
        self.assertIn("_internal", instructions)

    def test_github_workflow_builds_a_windows_portable_artifact(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "build-windows.yml").read_text(encoding="utf-8")
        self.assertIn("windows-latest", workflow)
        self.assertIn("python-version: \"3.12\"", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)
        self.assertIn("JOAOZINH_OPTIMIZER_PORTATIL.zip", workflow)
