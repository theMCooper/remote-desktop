import logging

from common.config import LOG_FILE, LOG_LEVEL
from common.logger import setup_logging

# --- Capture vidéo ---
CAPTURE_FPS = 15
JPEG_QUALITY = 70
MAX_SCREEN_WIDTH = 1280

# --- Initialisation du logger Agent ---
setup_logging("AGENT", log_file=LOG_FILE, level=LOG_LEVEL)
logger = logging.getLogger("agent")
