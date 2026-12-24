from pathlib import Path

# --- Réseau ---
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 5000
SOCKET_TIMEOUT = 10.0
FORMAT = "utf-8"
DISCONNECT_MESSAGE = "!DISCONNECT"
# --- Logs ---
LOG_LEVEL = "INFO"
BASE_DIR = Path(__file__).resolve().parents[2]
LOG_FILE = BASE_DIR / "logs" / "app.log"
