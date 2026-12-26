import mss
import io
import cv2
from PIL import Image


def take_screenshot() -> bytes:
    """Prend une capture d'écran (écran principal) et la retourne en JPEG (bytes)."""
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        raw = sct.grab(monitor)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=75)
    return buffer.getvalue()


def webcam_snapshot() -> bytes:
    """Prend une photo avec la webcam par défaut et la retourne en JPEG (bytes)."""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Impossible d'ouvrir la webcam.")

    try:
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError("Impossible de capturer une image depuis la webcam.")

        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        if not ok:
            raise RuntimeError("Erreur lors de l'encodage JPEG.")
        return encoded.tobytes()
    finally:
        cap.release()
