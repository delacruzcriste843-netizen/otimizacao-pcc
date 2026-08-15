from __future__ import annotations

import json
import re
import time
import zipfile
from pathlib import Path

from .config import desktop_dir, state_dir
from .logger import log_event


LANGUAGE_EXTENSIONS = {
    "Lua (FiveM)": "lua",
    "Python": "py",
    "JavaScript": "js",
    "C#": "cs",
    "Outro": "txt",
}


def _safe_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", value.strip()).strip("-")
    return (cleaned or "atualizacao")[:60]


def drafts_dir() -> Path:
    path = state_dir() / "update_drafts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _request_markdown(title: str, description: str, language: str, code_filename: str) -> str:
    return "\n".join([
        "# Solicitação de atualização",
        "",
        f"**Título:** {title}",
        f"**Linguagem declarada:** {language}",
        f"**Arquivo de código:** `{code_filename}`",
        "",
        "## Mudança desejada",
        description.strip() or "Nenhuma descrição fornecida.",
        "",
        "> Este pacote é somente para revisão. O JOAOZINH OPTIMIZER não executa o código armazenado ou exportado por esta tela.",
    ])


def save_draft(title: str, description: str, language: str, code: str) -> Path:
    title = title.strip() or "Atualização sem título"
    record = {
        "title": title,
        "description": description,
        "language": language,
        "code": code,
        "saved_at": int(time.time()),
    }
    path = drafts_dir() / f"{int(time.time())}_{_safe_name(title)}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    log_event("Painel de atualizações", f"Rascunho salvo: {path.name}")
    return path


def export_update_bundle(title: str, description: str, language: str, code: str, output_dir: Path | None = None) -> Path:
    title = title.strip() or "Atualização sem título"
    stamp = time.strftime("%Y%m%d_%H%M%S")
    slug = _safe_name(title)
    extension = LANGUAGE_EXTENSIONS.get(language, "txt")
    code_filename = f"codigo.{extension}"
    target_dir = output_dir or desktop_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    archive = target_dir / f"Joaozinh_Atualizacao_{stamp}_{slug}.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr("SOLICITACAO.md", _request_markdown(title, description, language, code_filename))
        bundle.writestr(code_filename, code)
        bundle.writestr("LEIA_ANTES.txt", "Este pacote contém texto para revisão. Não execute conteúdo recebido sem revisar sua origem e finalidade.")
    log_event("Painel de atualizações", f"Pacote exportado: {archive}")
    return archive
