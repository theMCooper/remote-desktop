import socket
import threading
from server.config import WINDOW_TITLE, logger, ADDR, SERVER, DEFAULT_PORT
from common.config import DISCONNECT_MESSAGE, FORMAT
from common.network import recv_packet, send_packet


agents: dict[int, tuple[socket.socket, tuple[str, int]]] = {}
agents_lock = threading.Lock()
running = True


def main(argv: list[str] | None = None) -> None:
    """fonction main du programme"""
    logger.info(f"lancement du programme '{WINDOW_TITLE}'")
    logger.info("[starting] server is starting...")
    start_server()


def accept_loop(server_sock: socket.socket) -> None:
    """Tourne en arrière-plan pour accepter les connexions des agents."""
    agent_id = 1
    while running:
        try:
            conn, addr = server_sock.accept()
            with agents_lock:
                agents[agent_id] = (conn, addr)
            logger.info(f"Agent {agent_id} connecté depuis {addr[0]}:{addr[1]}")
            agent_id += 1
        except OSError:
            break


def command_loop(server_sock: socket.socket) -> None:
    """Tourne dans le thread principal pour lire tes commandes."""
    global running
    while running:
        cmd = input("server> ").strip().lower().split(" ")
        if cmd[0] == "list":
            with agents_lock:
                if not agents:
                    logger.info("Aucun agent connecté.")
                for aid, (_, addr) in agents.items():
                    logger.info(f"Agent {aid} : {addr[0]}:{addr[1]}")

        elif len(cmd) == 3 and cmd[0] == "interact" and cmd[1] == "agent" and cmd[2].isnumeric():
            with agents_lock:
                agent = agents.get(int(cmd[2]))
            if agent is None:
                logger.info("L'agent n'existe pas, tapez 'list' pour voir les agents disponibles.")
            else:
                sock, addr = agent
                logger.info(f"Connexion à l'agent {cmd[2]}")
                handle_agent(int(cmd[2]), sock, addr)

        elif cmd[0] == "exit":
            logger.info("Arrêt du serveur...")
            running = False
            server_sock.close()
            break

        elif cmd == [""]:
            continue

        else:
            logger.warning(f"Commande inconnue : {' '.join(cmd)} (commandes : list, exit)")


def handle_agent(aid: int, connection: socket.socket, address: tuple[str, int]) -> None:
    """fonction qui sert à envoyé des commande à l'agent"""
    while True:
        cmd = input(f"rat agent {aid}> ").strip().lower().encode(FORMAT)
        try:
            send_packet(connection, cmd)
            msg = recv_packet(connection).decode(FORMAT)
        except (ConnectionError, OSError):
            logger.warning(f"Connexion perdue avec l'agent {aid}")
            break

        if msg == DISCONNECT_MESSAGE:
            logger.warning(f"L'agent {aid} s'est déconnecté")
            break
        logger.info(f"[{address}] {msg}")

    # Nettoyage propre si l'agent est déconnecté
    connection.close()
    with agents_lock:
        agents.pop(aid, None)


def start_server() -> None:
    """fonction qui lance le server"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(ADDR)
    server.listen()
    logger.info(f"[listening] le serveur ecoute en {SERVER}:{DEFAULT_PORT}")
    listener_thread = threading.Thread(
        target=accept_loop,
        args=(server,),
        daemon=True,
    )
    listener_thread.start()
    command_loop(server)
