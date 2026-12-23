from server.config import WINDOW_TITLE, logger


def main(argv: list[str] | None = None) -> None:
    """fonction main du programme"""
    logger.info(f"lancement du programme '{WINDOW_TITLE}'")
