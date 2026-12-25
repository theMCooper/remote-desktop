import socket
from common.config import FORMAT
from common.network import recv_packet, send_packet
from pathlib import Path

TYPE_TEXT = "TEXT"
TYPE_IMAGE = "IMAGE"
TYPE_FILE = "FILE"
TYPE_ERROR = "ERROR"
TYPE_EVENT = "EVENT"


def send_message(sock: socket.socket, msg_type: str, data: bytes) -> None:
    """Envoie un message sous la forme : TYPE + retour à la ligne + données."""
    header = f"{msg_type}\n".encode(FORMAT)
    send_packet(sock, header + data)


def recv_message(sock: socket.socket) -> tuple[str, bytes]:
    """Reçoit un message et renvoie (type, données)."""
    raw = recv_packet(sock)
    header, data = raw.split(b"\n", 1)
    return header.decode(FORMAT), data


def read_file_bytes(chemin: str) -> bytes:
    """Vérifie que le chemin mène à un fichier et retourne son contenu en bytes."""
    fichier = Path(chemin)
    if not fichier.is_file():
        raise FileNotFoundError(f"Fichier introuvable ou invalide : {chemin}")

    return fichier.read_bytes()


def save_file_bytes(chemin_destination: str, data: bytes) -> None:
    """Écrit des données binaires dans un fichier."""
    destination = Path(chemin_destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
