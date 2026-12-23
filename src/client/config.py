import logging

from common.config import LOG_FILE, LOG_LEVEL, DEFAULT_PORT
from common.logger import setup_logging

# --- Capture vidéo ---
CAPTURE_FPS = 15
JPEG_QUALITY = 70
MAX_SCREEN_WIDTH = 1280
SERVER = "192.168.1.132"
ADDR = (SERVER, DEFAULT_PORT)
# --- Initialisation du logger Agent ---
setup_logging("AGENT", log_file=LOG_FILE, level=LOG_LEVEL)
logger = logging.getLogger("agent")
