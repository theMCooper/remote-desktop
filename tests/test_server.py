import os
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from cryptography.fernet import Fernet

os.environ.setdefault("RAT_SECRET_KEY", Fernet.generate_key().decode())

from common.config import DISCONNECT_MESSAGE, FORMAT
from common.protocol import TYPE_ERROR, TYPE_FILE, TYPE_IMAGE, TYPE_TEXT
from server import app, config as server_config, viewer


@pytest.fixture(autouse=True)
def reset_server_state():
    """Réinitialise l'état global du serveur entre chaque test."""
    app.agents.clear()
    app.running = True
    yield
    app.agents.clear()
    app.running = True

# =====================================================================
# Tests de server/viewer.py
# =====================================================================

def test_view_webcam_stream_displays_and_stops_on_q(monkeypatch):
    mock_conn = MagicMock()
    fake_frame = np.zeros((10, 10, 3), dtype=np.uint8)

    # 1re frame -> 'next', 2e frame -> 'q' ('stop')
    monkeypatch.setattr(
        viewer,
        "recv_message",
        MagicMock(side_effect=[(TYPE_IMAGE, b"img1"), (TYPE_IMAGE, b"img2")]),
    )
    send_mock = MagicMock()
    monkeypatch.setattr(viewer, "send_message", send_mock)
    monkeypatch.setattr(viewer.cv2, "imdecode", lambda buf, flag: fake_frame)
    imshow_mock = MagicMock()
    monkeypatch.setattr(viewer.cv2, "imshow", imshow_mock)
    monkeypatch.setattr(viewer.cv2, "waitKey", MagicMock(side_effect=[0, ord("q")]))
    destroy_mock = MagicMock()
    monkeypatch.setattr(viewer.cv2, "destroyAllWindows", destroy_mock)

    viewer.view_webcam_stream(mock_conn)

    assert imshow_mock.call_count == 2
    assert send_mock.call_args_list[0].args == (mock_conn, TYPE_TEXT, b"next")
    assert send_mock.call_args_list[1].args == (mock_conn, TYPE_TEXT, b"stop")
    destroy_mock.assert_called_once()


def test_view_webcam_stream_stops_on_error(monkeypatch):
    mock_conn = MagicMock()
    monkeypatch.setattr(viewer, "recv_message", lambda c: (TYPE_ERROR, b"Pas de webcam"))
    send_mock = MagicMock()
    monkeypatch.setattr(viewer, "send_message", send_mock)
    destroy_mock = MagicMock()
    monkeypatch.setattr(viewer.cv2, "destroyAllWindows", destroy_mock)

    viewer.view_webcam_stream(mock_conn)

    send_mock.assert_not_called()
    destroy_mock.assert_called_once()


def test_view_webcam_stream_stops_on_non_image(monkeypatch):
    mock_conn = MagicMock()
    monkeypatch.setattr(viewer, "recv_message", lambda c: (TYPE_TEXT, b"fin"))
    destroy_mock = MagicMock()
    monkeypatch.setattr(viewer.cv2, "destroyAllWindows", destroy_mock)

    viewer.view_webcam_stream(mock_conn)
    destroy_mock.assert_called_once()


# =====================================================================
# Tests de server/app.py
# =====================================================================

def test_accept_loop_registers_agent_and_stops_on_oserror():
    fake_conn = MagicMock()
    server_sock = MagicMock()
    server_sock.accept.side_effect = [(fake_conn, ("127.0.0.1", 5555)), OSError("closed")]

    app.accept_loop(server_sock)

    assert 1 in app.agents
    assert app.agents[1] == (fake_conn, ("127.0.0.1", 5555))


def test_show_help_logs_commands(caplog):
    with caplog.at_level("INFO", logger="SERVER"):
        app.show_help()
    assert "Commandes serveur" in caplog.text
    assert "interact agent <id>" in caplog.text


def test_command_loop_list_and_exit(monkeypatch, caplog):
    server_sock = MagicMock()
    inputs = iter(["list", "", "commande_inconnue", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    with caplog.at_level("INFO", logger="SERVER"):
        app.command_loop(server_sock)

    assert "Aucun agent connecté." in caplog.text
    assert "Commande inconnue" in caplog.text
    assert app.running is False
    server_sock.close.assert_called_once()


def test_command_loop_interact_existing_and_missing(monkeypatch, caplog):
    server_sock = MagicMock()
    fake_conn = MagicMock()
    app.agents[1] = (fake_conn, ("10.0.0.2", 4242))

    handle_mock = MagicMock()
    monkeypatch.setattr(app, "handle_agent", handle_mock)

    inputs = iter(["list", "interact agent 99", "interact agent 1", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    with caplog.at_level("INFO", logger="SERVER"):
        app.command_loop(server_sock)

    assert "Agent 1 : 10.0.0.2:4242" in caplog.text
    assert "L'agent n'existe pas" in caplog.text
    handle_mock.assert_called_once_with(1, fake_conn, ("10.0.0.2", 4242))


def test_handle_agent_text_and_exit(monkeypatch, caplog):
    conn = MagicMock()
    app.agents[1] = (conn, ("127.0.0.1", 1234))

    inputs = iter(["whoami", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    send_mock = MagicMock()
    monkeypatch.setattr(app, "send_message", send_mock)
    monkeypatch.setattr(app, "recv_message", lambda c: (TYPE_TEXT, b"root"))

    with caplog.at_level("INFO", logger="SERVER"):
        app.handle_agent(1, conn, ("127.0.0.1", 1234))

    send_mock.assert_called_once_with(conn, TYPE_TEXT, b"whoami")
    assert "root" in caplog.text
    # 'exit' ne ferme pas la connexion, l'agent reste dans la liste
    assert 1 in app.agents


def test_handle_agent_disconnect_removes_agent(monkeypatch):
    conn = MagicMock()
    app.agents[1] = (conn, ("127.0.0.1", 1234))

    monkeypatch.setattr("builtins.input", lambda _: "shutdown")
    monkeypatch.setattr(app, "send_message", MagicMock())
    monkeypatch.setattr(app, "recv_message", lambda c: (TYPE_TEXT, DISCONNECT_MESSAGE.encode(FORMAT)))

    app.handle_agent(1, conn, ("127.0.0.1", 1234))

    conn.close.assert_called_once()
    assert 1 not in app.agents


def test_handle_agent_connection_error_removes_agent(monkeypatch):
    conn = MagicMock()
    app.agents[1] = (conn, ("127.0.0.1", 1234))

    monkeypatch.setattr("builtins.input", lambda _: "ls")
    monkeypatch.setattr(app, "send_message", MagicMock(side_effect=ConnectionError("coupé")))

    app.handle_agent(1, conn, ("127.0.0.1", 1234))

    conn.close.assert_called_once()
    assert 1 not in app.agents


def test_handle_agent_download_file(monkeypatch, tmp_path):
    conn = MagicMock()
    dest = tmp_path / "recu.txt"

    inputs = iter(["download test.txt", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr(app, "send_message", MagicMock())
    monkeypatch.setattr(app, "recv_message", lambda c: (f"{TYPE_FILE}:{dest}", b"contenu"))

    app.handle_agent(1, conn, ("127.0.0.1", 1234))

    assert dest.read_bytes() == b"contenu"


def test_handle_agent_upload_file(monkeypatch, tmp_path):
    conn = MagicMock()
    src = tmp_path / "local.txt"
    src.write_bytes(b"data_upload")

    inputs = iter([f"upload {src} /tmp/remote.txt", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    send_mock = MagicMock()
    monkeypatch.setattr(app, "send_message", send_mock)
    monkeypatch.setattr(
        app,
        "recv_message",
        lambda c: (TYPE_TEXT, f"{TYPE_FILE}:{src}:/tmp/remote.txt".encode(FORMAT)),
    )

    app.handle_agent(1, conn, ("127.0.0.1", 1234))

    assert send_mock.call_args_list[1].args == (conn, f"{TYPE_FILE}:/tmp/remote.txt", b"data_upload")


def test_handle_agent_webcam_stream(monkeypatch):
    conn = MagicMock()
    inputs = iter(["webcam_stream", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr(app, "send_message", MagicMock())
    stream_mock = MagicMock()
    monkeypatch.setattr(app, "view_webcam_stream", stream_mock)

    app.handle_agent(1, conn, ("127.0.0.1", 1234))

    stream_mock.assert_called_once_with(conn)


def test_handle_agent_image(monkeypatch, tmp_path):
    conn = MagicMock()
    monkeypatch.chdir(tmp_path)
    fake_img = np.zeros((10, 10, 3), dtype=np.uint8)

    inputs = iter(["screenshot", "exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr(app, "send_message", MagicMock())
    monkeypatch.setattr(app, "recv_message", lambda c: (TYPE_IMAGE, b"fake_jpg_bytes"))
    monkeypatch.setattr(app.cv2, "imdecode", lambda buf, flag: fake_img)
    monkeypatch.setattr(app.cv2, "imshow", MagicMock())
    monkeypatch.setattr(app.cv2, "getWindowProperty", lambda w, p: 1)
    monkeypatch.setattr(app.cv2, "waitKey", lambda ms: ord("q"))
    monkeypatch.setattr(app.cv2, "destroyAllWindows", MagicMock())

    app.handle_agent(1, conn, ("127.0.0.1", 1234))

    saved_images = list((tmp_path / "screen").glob("*.jpg"))
    assert len(saved_images) == 1
    assert saved_images[0].read_bytes() == b"fake_jpg_bytes"

