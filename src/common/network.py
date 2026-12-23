import socket
import struct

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
    """Envoie un paquet précédé de sa taille sur 4 octets."""
    header = struct.pack(HEADER_FORMAT, len(payload))
    sock.sendall(header + payload)


def recv_packet(sock: socket.socket) -> bytes:
    """Reçoit un paquet complet en lisant d'abord sa taille, puis son contenu."""
    header = recv_exact(sock, HEADER_SIZE)
    (payload_size,) = struct.unpack(HEADER_FORMAT, header)
    return recv_exact(sock, payload_size)
