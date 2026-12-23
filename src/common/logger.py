import logging
import os
import socket
from pathlib import Path

from common.config import LOG_LEVEL


def setup_logging(
    role: str,
    instance_id: str | None = None,
    log_file: str = "logs/app.log",
    level: str = LOG_LEVEL,
) -> None:
    """Configure la journalisation vers le terminal et un fichier unique."""
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    tag = instance_id or f"{socket.gethostname()}:{os.getpid()}"
    log_format = f"%(asctime)s | [{role.upper():<6} | {tag}] | %(levelname)-8s | %(threadName)s | %(message)s"

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=log_format,
        handlers=[
            logging.FileHandler(log_path, mode="a", encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )
