import socket
import threading
from server.config import WINDOW_TITLE, logger, ADDR, SERVER, DEFAULT_PORT
from common.config import DISCONNECT_MESSAGE
from common.network import recv_packet


def main(argv: list[str] | None = None) -> None:
    """fonction main du programme"""
    logger.info(f"lancement du programme '{WINDOW_TITLE}'")
    logger.info("[starting] server is starting...")
    start_server()


def handle_agent(connection, address) -> None:
    logger.info(f"[NEW CONNECTION], {address} connected")
    connected = True
    while connected:
        msg = recv_packet(connection).decode("utf-8")
        if msg == DISCONNECT_MESSAGE:
            connected = False
        print(f"[{address}]{msg}")
    connection.close()


def start_server() -> None:
    """fonction qui lance le server"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(ADDR)
    server.listen()
    logger.info(f"[listening] le serveur ecoute en {SERVER}:{DEFAULT_PORT}")
    while True:
        connection, address = server.accept()
        thread = threading.Thread(target=handle_agent, args=(connection, address))
        thread.start()
        logger.info(f"[ACTIVE AGENT] {threading.activeCount() - 1}")
