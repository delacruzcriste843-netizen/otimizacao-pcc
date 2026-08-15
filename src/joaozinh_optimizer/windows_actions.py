from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path
from typing import Callable

import psutil

from .config import is_windows, startup_backup_path, state_path
from .logger import log_event
from .system_info import cleanup_locations, format_bytes, overview, run_powershell, top_processes

Progress = Callable[[int, str], None]
Message = Callable[[str], None]
SPI_GETMOUSESPEED = 0x0070
SPI_SETMOUSESPEED = 0x0071
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02
MOUSE_SPEED_MIN = 1
MOUSE_SPEED_MAX = 20


def _noop_progress(_: int, __: str) -> None:
    return None


def _noop_message(_: str) -> None:
    return None


def is_admin() -> bool:
    if not is_windows():
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def restart_as_admin() -> bool:
    if not is_windows():
        return False
    if getattr(os.sys, "frozen", False):
        executable = os.sys.executable
        params = " ".join(f'"{arg}"' for arg in os.sys.argv[1:])
    else:
        executable = os.sys.executable
        main_script = Path(__file__).resolve().parents[2] / "main.py"
        params = " ".join([f'"{main_script}"', *[f'"{arg}"' for arg in os.sys.argv[1:]]])
    result = ctypes.windll.shell32.ShellExecuteW(None, "runas", executable, params, None, 1)
    return result > 32


def run_command(command: list[str], operation: str, timeout: int = 900, on_message: Message = _noop_message) -> str:
    if not is_windows():
        raise RuntimeError("Esta operação é disponível apenas no Windows.")
    rendered = " ".join(command)
    log_event(operation, f"Comando iniciado: {rendered}")
    on_message(f"> {rendered}")
    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        output: list[str] = []
        start = time.monotonic()
        assert process.stdout is not None
        for line in process.stdout:
            cleaned = line.rstrip()
            if cleaned:
                output.append(cleaned)
                on_message(cleaned)
            if time.monotonic() - start > timeout:
                process.kill()
                raise TimeoutError(f"Tempo limite excedido em {operation}.")
        code = process.wait(timeout=10)
        result = "\n".join(output)
        if code != 0:
            log_event(operation, f"Falhou ({code}): {result[-900:]}", "error")
            raise RuntimeError(result or f"Comando terminou com código {code}.")
        log_event(operation, "Concluído com sucesso.")
        return result
    except Exception as exc:
        log_event(operation, f"Erro: {exc}", "error")
        raise


def _remove_contents(path: Path, on_message: Message) -> tuple[int, int]:
    freed = 0
    removed = 0
    if not path.exists() or path.is_symlink():
        return freed, removed
    try:
        children = list(path.iterdir()) if path.is_dir() else [path]
    except OSError:
        return freed, removed
    for child in children:
        try:
            if child.is_symlink():
                continue
            if child.is_dir():
                for nested in child.rglob("*"):
                    if nested.is_file() and not nested.is_symlink():
                        try:
                            freed += nested.stat().st_size
                        except OSError:
                            pass
                shutil.rmtree(child, ignore_errors=False)
            elif child.is_file():
                freed += child.stat().st_size
                child.unlink()
            removed += 1
        except (OSError, PermissionError) as exc:
            on_message(f"Ignorado: {child.name} ({exc})")
    return freed, removed


def clean_categories(categories: list[str], progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    allowed = cleanup_locations()
    selected = [category for category in categories if category in allowed]
    if not selected:
        raise ValueError("Selecione ao menos uma categoria segura para limpeza.")
    freed_total = 0
    removed_total = 0
    for index, category in enumerate(selected, start=1):
        progress(int((index - 1) / len(selected) * 100), f"Limpando: {category}")
        on_message(f"Limpando {category}...")
        for folder in allowed[category]:
            freed, removed = _remove_contents(folder, on_message)
            freed_total += freed
            removed_total += removed
    progress(100, "Limpeza concluída")
    result = f"Limpeza concluída: {format_bytes(freed_total)} liberados, {removed_total} itens removidos."
    log_event("Limpeza", result)
    on_message(result)
    return result


def flush_dns(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    progress(25, "Limpando cache DNS")
    result = run_command(["ipconfig", "/flushdns"], "Flush DNS", on_message=on_message)
    progress(100, "DNS atualizado")
    return result or "Cache DNS limpo."


def renew_ip(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    progress(10, "Liberando endereço IP")
    run_command(["ipconfig", "/release"], "Liberar IP", on_message=on_message)
    progress(55, "Renovando endereço IP")
    result = run_command(["ipconfig", "/renew"], "Renovar IP", on_message=on_message)
    progress(100, "IP renovado")
    return result or "Endereço IP renovado."


def ping_host(host: str, progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    host = host.strip()
    if not re.fullmatch(r"[A-Za-z0-9._:-]{1,255}", host):
        raise ValueError("Informe um host ou IP válido, sem espaços ou caracteres especiais.")
    progress(20, f"Testando {host}")
    result = run_command(["ping", "-n", "4", host], "Teste de ping", timeout=30, on_message=on_message)
    progress(100, "Teste concluído")
    return result


def dns_test(host: str = "www.microsoft.com") -> str:
    try:
        address = socket.gethostbyname(host)
        result = f"DNS respondeu: {host} → {address}"
        log_event("Teste DNS", result)
        return result
    except socket.gaierror as exc:
        raise RuntimeError(f"DNS não respondeu para {host}: {exc}") from exc


def check_connectivity() -> str:
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=4).close()
        return "Conectividade externa disponível."
    except OSError:
        return "Não foi possível confirmar conectividade externa."


def _load_state() -> dict:
    try:
        return json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _save_state(state: dict) -> None:
    state_path().write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def validate_mouse_speed(speed: int) -> int:
    if not isinstance(speed, int) or isinstance(speed, bool):
        raise ValueError("A sensibilidade deve ser um número inteiro.")
    if not MOUSE_SPEED_MIN <= speed <= MOUSE_SPEED_MAX:
        raise ValueError(f"A sensibilidade deve ficar entre {MOUSE_SPEED_MIN} e {MOUSE_SPEED_MAX}.")
    return speed


def get_windows_mouse_speed() -> int:
    """Reads the official Windows pointer speed setting (1–20)."""
    if not is_windows():
        raise RuntimeError("A leitura de sensibilidade é disponível apenas no Windows.")
    value = ctypes.c_int()
    success = ctypes.windll.user32.SystemParametersInfoW(SPI_GETMOUSESPEED, 0, ctypes.byref(value), 0)
    if not success:
        raise OSError("O Windows não retornou a sensibilidade atual do mouse.")
    return validate_mouse_speed(value.value)


def set_windows_mouse_speed(speed: int) -> None:
    """Applies the documented Windows pointer speed. No game files are modified."""
    speed = validate_mouse_speed(speed)
    if not is_windows():
        raise RuntimeError("O ajuste de sensibilidade é disponível apenas no Windows.")
    speed_value = ctypes.c_int(speed)
    success = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETMOUSESPEED,
        0,
        ctypes.byref(speed_value),
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
    )
    if not success:
        raise OSError("O Windows não aceitou a alteração de sensibilidade do mouse.")


def fivem_sensitivity_profile() -> dict[str, int | None]:
    state = _load_state()
    profile = state.get("fivem_mouse_profile", {})
    return {
        "saved_previous_speed": profile.get("previous_speed"),
        "applied_speed": profile.get("applied_speed"),
    }


def apply_fivem_mouse_sensitivity(speed: int, progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    """Saves current Windows sensitivity once, then applies a reversible FiveM session profile."""
    speed = validate_mouse_speed(speed)
    progress(20, "Lendo a sensibilidade atual do Windows")
    previous = get_windows_mouse_speed()
    state = _load_state()
    existing = state.get("fivem_mouse_profile", {})
    if existing.get("previous_speed") is None:
        existing["previous_speed"] = previous
    progress(55, f"Aplicando sensibilidade {speed}/20")
    set_windows_mouse_speed(speed)
    existing["applied_speed"] = speed
    state["fivem_mouse_profile"] = existing
    _save_state(state)
    progress(100, "Perfil FiveM aplicado")
    result = f"Perfil FiveM aplicado: sensibilidade do mouse em {speed}/20. O valor anterior ({existing['previous_speed']}/20) foi salvo para restauração."
    log_event("Sensibilidade FiveM", result)
    on_message(result)
    return result


def restore_fivem_mouse_sensitivity(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    state = _load_state()
    profile = state.get("fivem_mouse_profile", {})
    previous = profile.get("previous_speed")
    if previous is None:
        return "Nenhuma sensibilidade anterior salva pelo perfil FiveM foi encontrada."
    previous = validate_mouse_speed(previous)
    progress(40, f"Restaurando sensibilidade {previous}/20")
    set_windows_mouse_speed(previous)
    state.pop("fivem_mouse_profile", None)
    _save_state(state)
    progress(100, "Sensibilidade restaurada")
    result = f"Sensibilidade do mouse restaurada para {previous}/20."
    log_event("Sensibilidade FiveM", result)
    on_message(result)
    return result


def _active_power_scheme() -> str:
    output = run_command(["powercfg", "/getactivescheme"], "Consultar plano de energia")
    match = re.search(r"([0-9a-fA-F-]{36})", output)
    if not match:
        raise RuntimeError("Não foi possível identificar o plano de energia ativo.")
    return match.group(1)


def apply_gaming_mode(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    progress(15, "Registrando plano atual")
    current = _active_power_scheme()
    state = _load_state()
    state["previous_power_scheme"] = current
    _save_state(state)
    progress(45, "Aplicando plano Alto desempenho")
    run_command(["powercfg", "/setactive", "SCHEME_MIN"], "Aplicar Gaming Mode", on_message=on_message)
    progress(75, "Limpando cache DNS")
    flush_dns(lambda _: None, on_message)
    progress(100, "Gaming Mode aplicado")
    return "Gaming Mode aplicado: plano Alto desempenho e cache DNS atualizado. O plano anterior foi registrado para restauração."


def restore_settings(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    state = _load_state()
    scheme = state.get("previous_power_scheme")
    if not scheme:
        return "Nenhuma alteração reversível registrada pelo aplicativo foi encontrada."
    progress(40, "Restaurando plano de energia anterior")
    run_command(["powercfg", "/setactive", scheme], "Restaurar configurações", on_message=on_message)
    state.pop("previous_power_scheme", None)
    _save_state(state)
    progress(100, "Configurações restauradas")
    return "Plano de energia anterior restaurado."


def run_dism(mode: str, progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    options = {
        "check": ["DISM", "/Online", "/Cleanup-Image", "/CheckHealth"],
        "scan": ["DISM", "/Online", "/Cleanup-Image", "/ScanHealth"],
        "restore": ["DISM", "/Online", "/Cleanup-Image", "/RestoreHealth"],
    }
    if mode not in options:
        raise ValueError("Modo DISM inválido.")
    progress(5, "Executando DISM")
    result = run_command(options[mode], f"DISM {mode}", timeout=3600, on_message=on_message)
    progress(100, "DISM concluído")
    return result


def run_sfc(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    progress(5, "Executando SFC")
    result = run_command(["sfc", "/scannow"], "SFC", timeout=3600, on_message=on_message)
    progress(100, "SFC concluído")
    return result


def optimize_drive(letter: str, operation: str, progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    if not re.fullmatch(r"[A-Za-z]", letter):
        raise ValueError("Selecione uma unidade válida.")
    if operation not in {"trim", "defrag"}:
        raise ValueError("Operação de unidade inválida.")
    flag = "-ReTrim" if operation == "trim" else "-Defrag"
    script = f"Optimize-Volume -DriveLetter '{letter.upper()}' {flag} -Verbose"
    progress(8, f"Iniciando {operation.upper()} em {letter.upper()}:" )
    result = run_command(["powershell", "-NoProfile", "-Command", script], f"Otimizar unidade {letter}", timeout=3600, on_message=on_message)
    progress(100, "Otimização da unidade concluída")
    return result


def create_restore_point(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    progress(20, "Solicitando ponto de restauração")
    script = "Checkpoint-Computer -Description 'Joaozinh Optimizer - Antes de manutenção' -RestorePointType 'MODIFY_SETTINGS'"
    result = run_command(["powershell", "-NoProfile", "-Command", script], "Criar ponto de restauração", timeout=180, on_message=on_message)
    progress(100, "Ponto de restauração solicitado")
    return result or "Ponto de restauração criado."


def protected_process(name: str) -> bool:
    blocked = {"system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe", "dwm.exe"}
    return name.strip().lower() in blocked


def stop_selected_process(pid: int) -> str:
    proc = psutil.Process(pid)
    name = proc.name()
    if protected_process(name):
        raise PermissionError(f"{name} é um processo protegido e não pode ser encerrado por este aplicativo.")
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except psutil.TimeoutExpired:
        proc.kill()
    result = f"Processo encerrado: {name} (PID {pid})."
    log_event("Encerrar processo", result)
    return result


def _load_startup_backup() -> dict[str, str]:
    try:
        return json.loads(startup_backup_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _save_startup_backup(items: dict[str, str]) -> None:
    startup_backup_path().write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def disable_user_startup_item(name: str) -> str:
    """Only modifies HKCU Run. Machine-wide entries are intentionally read-only."""
    if not is_windows():
        raise RuntimeError("Esta operação é disponível apenas no Windows.")
    import winreg  # type: ignore

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        command, _ = winreg.QueryValueEx(key, name)
        backup = _load_startup_backup()
        backup[name] = str(command)
        _save_startup_backup(backup)
        winreg.DeleteValue(key, name)
    result = f"Inicialização desabilitada para {name}. Uma cópia foi registrada para restauração."
    log_event("Inicialização", result)
    return result


def restore_user_startup_item(name: str) -> str:
    if not is_windows():
        raise RuntimeError("Esta operação é disponível apenas no Windows.")
    import winreg  # type: ignore

    backup = _load_startup_backup()
    command = backup.get(name)
    if not command:
        raise RuntimeError("Não há cópia de restauração desse item criada pelo aplicativo.")
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, command)
    backup.pop(name, None)
    _save_startup_backup(backup)
    result = f"Inicialização restaurada para {name}."
    log_event("Inicialização", result)
    return result


def startup_backup_names() -> list[str]:
    return sorted(_load_startup_backup())


def diagnostic_report() -> Path:
    from .config import desktop_dir
    report = desktop_dir() / f"Joaozinh_Diagnostico_{time.strftime('%Y%m%d_%H%M%S')}.txt"
    info = overview()
    lines = ["JOAOZINH OPTIMIZER — RELATÓRIO DE DIAGNÓSTICO", "=" * 58, ""]
    for key, value in info.items():
        lines.append(f"{key}: {value}")
    lines.extend(["", "PROCESSOS COM MAIOR CONSUMO", "-" * 32])
    for proc in top_processes():
        lines.append(f"{proc['name']} | PID {proc['pid']} | CPU {proc['cpu']:.1f}% | RAM {proc['memory']:.1f}%")
    report.write_text("\n".join(lines), encoding="utf-8")
    log_event("Diagnóstico", f"Relatório criado: {report}")
    return report


def quick_optimize(progress: Progress = _noop_progress, on_message: Message = _noop_message) -> str:
    progress(5, "Iniciando plano seguro")
    on_message("Plano: temporários, caches de shader, logs locais, DNS e CheckHealth.")
    clean_categories(["Temporários do usuário", "Temporários do Windows", "Cache de shaders", "Logs locais antigos"], lambda p, text: progress(5 + int(p * 0.55), text), on_message)
    progress(65, "Limpando DNS")
    flush_dns(lambda _: None, on_message)
    progress(78, "Verificando integridade do Windows")
    run_dism("check", lambda _: None, on_message)
    progress(100, "Otimização rápida concluída")
    result = "Otimização rápida concluída. Consulte o log para ver cada ação executada."
    log_event("Otimização rápida", result)
    return result
