from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from joaozinh_optimizer.update_requests import export_update_bundle


class UpdateRequestTests(unittest.TestCase):
    def test_exports_text_without_executing_it(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            archive = export_update_bundle(
                "Teste de rede",
                "Adicionar um botão de diagnóstico.",
                "Lua (FiveM)",
                "print('este texto não deve ser executado')",
                Path(folder),
            )
            self.assertTrue(archive.exists())
            with zipfile.ZipFile(archive) as bundle:
                self.assertIn("SOLICITACAO.md", bundle.namelist())
                self.assertIn("codigo.lua", bundle.namelist())
                self.assertIn("não executa", bundle.read("SOLICITACAO.md").decode("utf-8"))
