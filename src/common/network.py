import os
import socket
import struct
import sys
from pathlib import Path
from cryptography.fernet import Fernet
from dotenv import load_dotenv

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    # Mode exécutable PyInstaller : lit le .env embarqué
    env_path = Path(sys._MEIPASS) / ".env"
    load_dotenv(dotenv_path=env_path)
else:
    # Mode normal (Poetry / Python)
    load_dotenv()

secret_key = os.getenv("RAT_SECRET_KEY")
if not secret_key:
    sys.exit("Erreur : la variable RAT_SECRET_KEY est manquante dans le fichier .env")

try:
    cipher = Fernet(secret_key.encode())
except ValueError:
    sys.exit("Erreur : la clé RAT_SECRET_KEY dans le fichier .env n'est pas une clé Fernet valide")

HEADER_FORMAT = "!I"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)


def recv_exact(sock: socket.socket, size: int) -> bytes:
    """Lit exactement `size` octets sur le socket, ou lève ConnectionError si coupé."""
    buffer = bytearray()
    while len(buffer) < size:
        chunk = sock.recv(size - len(buffer))
        if not chunk:
            raise ConnectionError("Connexion fermée par l'hôte distant")
        buffer.extend(chunk)
    return bytes(buffer)


def send_packet(sock: socket.socket, payload: bytes) -> None:
    """Chiffre un paquet et l'envoie précédé de sa taille sur 4 octets."""
    encrypted = cipher.encrypt(payload)
    header = struct.pack(HEADER_FORMAT, len(encrypted))
    sock.sendall(header + encrypted)


def recv_packet(sock: socket.socket) -> bytes:
    """Reçoit un paquet complet en lisant d'abord sa taille, puis le déchiffre."""
    header = recv_exact(sock, HEADER_SIZE)
    (payload_size,) = struct.unpack(HEADER_FORMAT, header)
    encrypted = recv_exact(sock, payload_size)
    return cipher.decrypt(encrypted)

