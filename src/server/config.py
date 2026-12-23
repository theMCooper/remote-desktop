import logging
import socket
from common.config import DEFAULT_PORT, LOG_FILE, LOG_LEVEL
from common.logger import setup_logging


SERVER = socket.gethostbyname(socket.gethostname())
ADDR = (SERVER, DEFAULT_PORT)

# --- Affichage (Viewer) ---
WINDOW_TITLE = "Remote Desktop"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720

# --- Initialisation du logger Serveur ---
setup_logging("SERVER", log_file=LOG_FILE, level=LOG_LEVEL)
logger = logging.getLogger("server")
