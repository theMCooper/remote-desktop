import logging

from common.config import LOG_FILE, LOG_LEVEL
from common.logger import setup_logging

# --- Affichage (Viewer) ---
WINDOW_TITLE = "Remote Desktop"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720

# --- Initialisation du logger Serveur ---
setup_logging("SERVER", log_file=LOG_FILE, level=LOG_LEVEL)
logger = logging.getLogger("server")
