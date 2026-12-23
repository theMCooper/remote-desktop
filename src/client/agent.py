from client.config import CAPTURE_FPS, JPEG_QUALITY, logger


def main() -> None:
    """fonction main de l'agent"""
    logger.info(f"Capture prête ({CAPTURE_FPS} FPS, qualité {JPEG_QUALITY})")
