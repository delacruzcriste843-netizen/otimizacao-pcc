from __future__ import annotations

import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Iterable

import psutil

from .config import is_windows


def format_bytes(value: int | float) -> str:
    value = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return "0 B"


def run_powershell(script: str, timeout: int = 12) -> str:
    if not is_windows():
        return ""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return (result.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def gpu_name() -> str:
    output = run_powershell("(Get-CimInstance Win32_VideoController | Select-Object -First 1 -ExpandProperty Name)")
    return output.splitlines()[0] if output else "Não disponível"


def windows_version() -> str:
    if not is_windows():
        return platform.platform()
    output = run_powershell("(Get-CimInstance Win32_OperatingSystem).Caption")
    return output or platform.platform()


def temperatures() -> dict[str, str]:
    """Uses exposed sensors only; no estimated values are ever returned."""
    try:
        values = psutil.sensors_temperatures(fahrenheit=False)
    except (AttributeError, OSError):
        values = {}
    if not values:
        return {"cpu": "Não disponível", "gpu": "Não disponível"}
    entries = [entry.current for group in values.values() for entry in group if entry.current]
    cpu = f"{max(entries):.0f} °C" if entries else "Não disponível"
    return {"cpu": cpu, "gpu": "Não disponível"}


def fast_overview() -> dict[str, str | float]:
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(os.environ.get("SystemDrive", "/"))
    boot = psutil.boot_time()
    uptime_s = int(time.time() - boot)
    days, rem = divmod(uptime_s, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    temps = temperatures()
    return {
        "cpu_percent": psutil.cpu_percent(interval=None),
        "cpu_count": psutil.cpu_count(logical=True) or 0,
        "ram_percent": memory.percent,
        "ram_used": format_bytes(memory.used),
        "ram_total": format_bytes(memory.total),
        "ram_available": format_bytes(memory.available),
        "disk_percent": disk.percent,
        "disk_free": format_bytes(disk.free),
        "disk_total": format_bytes(disk.total),
        "cpu_temp": temps["cpu"],
        "gpu_temp": temps["gpu"],
        "uptime": f"{days}d {hours}h {minutes}m",
    }


def static_system_details() -> dict[str, str]:
    """Potentially slower Windows queries, kept out of the frequent UI refresh."""
    return {"gpu": gpu_name(), "windows": windows_version()}


def overview(include_static: bool = True) -> dict[str, str | float]:
    data = fast_overview()
    if include_static:
        data.update(static_system_details())
    return data


def drives() -> list[dict[str, str | int | float]]:
    records: list[dict[str, str | int | float]] = []
    seen: set[str] = set()
    for part in psutil.disk_partitions(all=False):
        if not part.mountpoint or part.mountpoint in seen:
            continue
        if "cdrom" in part.opts.lower():
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        seen.add(part.mountpoint)
        letter = part.device[:1].upper() if len(part.device) >= 2 and part.device[1] == ":" else part.mountpoint
        records.append({
            "letter": letter,
            "mountpoint": part.mountpoint,
            "filesystem": part.fstype or "Não informado",
            "total": usage.total,
            "free": usage.free,
            "used_percent": usage.percent,
            "model": "Detectado pelo Windows",
            "type": "Verificar antes de otimizar",
        })
    return records


def top_processes(limit: int = 12) -> list[dict[str, str | int | float]]:
    processes: list[dict[str, str | int | float]] = []
    for proc in psutil.process_iter(["pid", "name", "username", "memory_percent"]):
        try:
            processes.append({
                "pid": proc.info["pid"],
                "name": proc.info["name"] or "Processo sem nome",
                "memory": float(proc.info["memory_percent"] or 0),
                "cpu": float(proc.cpu_percent(interval=None) or 0),
                "user": proc.info["username"] or "",
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return sorted(processes, key=lambda item: (float(item["cpu"]), float(item["memory"])), reverse=True)[:limit]


def _safe_size(path: Path, limit_files: int = 120_000) -> int:
    total = 0
    checked = 0
    if not path.exists() or path.is_symlink():
        return 0
    try:
        iterator: Iterable[Path] = path.rglob("*") if path.is_dir() else (path,)
        for child in iterator:
            if checked >= limit_files:
                break
            checked += 1
            try:
                if child.is_file() and not child.is_symlink():
                    total += child.stat().st_size
            except OSError:
                continue
    except OSError:
        return total
    return total


def cleanup_locations() -> dict[str, list[Path]]:
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    windows = Path(os.environ.get("WINDIR", "C:\\Windows"))
    return {
        "Temporários do usuário": [Path(tempfile.gettempdir())],
        "Temporários do Windows": [windows / "Temp"],
        "Cache de shaders": [local / "D3DSCache", local / "NVIDIA" / "DXCache", local / "NVIDIA" / "GLCache"],
        "Cache do FiveM": [local / "FiveM" / "FiveM.app" / "data" / "cache", local / "FiveM" / "FiveM.app" / "data" / "server-cache", local / "FiveM" / "FiveM.app" / "data" / "server-cache-priv"],
        "Logs locais antigos": [local / "CrashDumps"],
    }


def cleanup_estimates() -> dict[str, int]:
    return {label: sum(_safe_size(path) for path in paths) for label, paths in cleanup_locations().items()}


def startup_items() -> list[dict[str, str]]:
    if not is_windows():
        return []
    try:
        import winreg  # type: ignore
    except ImportError:
        return []
    sources = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "Usuário"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "Computador"),
    ]
    items: list[dict[str, str]] = []
    for hive, key_path, scope in sources:
        try:
            key = winreg.OpenKey(hive, key_path, 0, winreg.KEY_READ)
            index = 0
            while True:
                try:
                    name, command, _ = winreg.EnumValue(key, index)
                    items.append({"name": name, "command": str(command), "scope": scope, "key": key_path})
                    index += 1
                except OSError:
                    break
            winreg.CloseKey(key)
        except OSError:
            continue
    return items
