import socket
from common.config import FORMAT
from common.network import recv_packet, send_packet

TYPE_TEXT = "TEXT"
TYPE_IMAGE = "IMAGE"
TYPE_FILE = "FILE"


def send_message(sock: socket.socket, msg_type: str, data: bytes) -> None:
    """Envoie un message sous la forme : TYPE + retour à la ligne + données."""
    header = f"{msg_type}\n".encode(FORMAT)
    send_packet(sock, header + data)


def recv_message(sock: socket.socket) -> tuple[str, bytes]:
    """Reçoit un message et renvoie (type, données)."""
    raw = recv_packet(sock)
    header, data = raw.split(b"\n", 1)
    return header.decode(FORMAT), data
