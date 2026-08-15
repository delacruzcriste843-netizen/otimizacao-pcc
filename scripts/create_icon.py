from __future__ import annotations

from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "assets" / "joaozinh_icon.png"
target = ROOT / "assets" / "joaozinh_icon.ico"

if not source.exists():
    raise SystemExit(f"Ícone de origem não encontrado: {source}")

with Image.open(source).convert("RGBA") as image:
    image.save(target, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

print(f"Ícone criado: {target}")
