import cv2
import numpy as np
import socket
from common.config import FORMAT
from common.protocol import TYPE_ERROR, TYPE_IMAGE, TYPE_TEXT, recv_message, send_message
from server.config import logger

def view_webcam_stream(connection: socket.socket, window_name: str = "Webcam Stream") -> None:
    """Reçoit et affiche les frames webcam jusqu'à l'appui sur 'q'."""
    while True:
        msg_type, data = recv_message(connection)

        if msg_type == TYPE_ERROR:
            logger.info(f"[Erreur webcam] {data.decode(FORMAT)}")
            break

        if msg_type != TYPE_IMAGE:
            break

        frame = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if frame is not None:
            cv2.imshow(window_name, frame)

        # Appuyer sur 'q' pour arrêter le stream
        if cv2.waitKey(1) & 0xFF == ord("q"):
            send_message(connection, TYPE_TEXT, "stop".encode(FORMAT))
            break
        send_message(connection, TYPE_TEXT, "next".encode(FORMAT))

    cv2.destroyAllWindows()
