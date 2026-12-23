import socket
import time
from client.config import ADDR, logger
from common.network import send_packet


def main() -> None:
    """fonction main de l'agent"""
    logger.info("lancement de l'agent")
    logger.info("connect to server")
    connect_agent()


def connect_agent():
    agent = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    agent.connect(ADDR)
    logger.info("agent connecté au server")
    while True:
        send_packet(agent, "packet".encode("utf8"))
        time.sleep(1)
