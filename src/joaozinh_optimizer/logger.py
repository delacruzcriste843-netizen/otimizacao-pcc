from __future__ import annotations

import logging
from pathlib import Path

from .config import log_path


def get_logger() -> logging.Logger:
    logger = logging.getLogger("joaozinh_optimizer")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(log_path(), encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)
    return logger


def log_event(operation: str, message: str, level: str = "info") -> None:
    logger = get_logger()
    entry = f"{operation} | {message}"
    getattr(logger, level, logger.info)(entry)


def open_log_path() -> Path:
    path = log_path()
    path.touch(exist_ok=True)
    return path
