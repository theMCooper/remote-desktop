import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest
from cryptography.fernet import Fernet

# Garantit une clé valide avant l'import des modules qui chargent common.network
os.environ.setdefault("RAT_SECRET_KEY", Fernet.generate_key().decode())

from client import agent, capture, config as client_config, controller
from common.config import DISCONNECT_MESSAGE, FORMAT
from common.protocol import TYPE_ERROR, TYPE_FILE, TYPE_IMAGE, TYPE_TEXT


@pytest.fixture(autouse=True)
def reset_keylogger_state():
    """Réinitialise l'état global du keylogger entre chaque test."""
    capture.touches.clear()
    capture.listener = None
    yield
    capture.touches.clear()
    capture.listener = None




# =====================================================================
# Tests de client/controller.py
# =====================================================================

def test_get_agent_help():
    help_text = controller.get_agent_help()
    assert "Commandes disponibles (Agent)" in help_text
    for cmd in ("help", "shutdown", "shell", "screenshot", "hashdump"):
        assert cmd in help_text


def test_get_network_config(monkeypatch):
    fake_addr = SimpleNamespace(family=SimpleNamespace(name="AF_INET"), address="192.168.1.10")
    monkeypatch.setattr(controller.psutil, "net_if_addrs", lambda: {"eth0": [fake_addr]})

    result = controller.get_network_config()
    assert "[eth0]" in result
    assert "AF_INET : 192.168.1.10" in result


def test_search_file_found_and_not_found(monkeypatch, tmp_path):
    (tmp_path / "notes_secret.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "autre.log").write_text("ok", encoding="utf-8")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)

    found = controller.search_file("secret")
    assert "notes_secret.txt" in found
    assert "autre.log" not in found

    not_found = controller.search_file("introuvable_xyz")
    assert "Aucun fichier trouvé" in not_found


def test_hashdump_linux_success(monkeypatch):
    monkeypatch.setattr(controller.platform, "system", lambda: "Linux")
    monkeypatch.setattr(Path, "read_text", lambda self, **kw: "root:*:19000:0:99999:7:::")

    msg_type, data = controller.hashdump()
    assert msg_type == TYPE_TEXT
    assert b"root:*" in data


def test_hashdump_linux_permission_error_fallback(monkeypatch):
    monkeypatch.setattr(controller.platform, "system", lambda: "Linux")

    def fake_read_text(self, **kw):
        if str(self) == "/etc/shadow":
            raise PermissionError("denied")
        return "root:x:0:0:root:/root:/bin/bash"

    monkeypatch.setattr(Path, "read_text", fake_read_text)

    msg_type, data = controller.hashdump()
    assert msg_type == TYPE_TEXT
    assert b"Acc" in data and b"root:x:0:0" in data


def test_hashdump_windows_unavailable(monkeypatch):
    monkeypatch.setattr(controller.platform, "system", lambda: "Windows")
    monkeypatch.setattr(Path, "is_file", lambda self: False)

    msg_type, data = controller.hashdump()
    assert msg_type == TYPE_ERROR
    assert b"SAM inaccessible" in data


def test_hashdump_unsupported_os(monkeypatch):
    monkeypatch.setattr(controller.platform, "system", lambda: "Darwin")

    msg_type, data = controller.hashdump()
    assert msg_type == TYPE_ERROR
    assert b"OS non support" in data


def test_run_shell_cd_command_and_exit(monkeypatch, tmp_path):
    conn = MagicMock()
    sub = tmp_path / "sous_dossier"
    sub.mkdir()
    monkeypatch.chdir(tmp_path)

    messages = iter([
        (TYPE_TEXT, b"cd sous_dossier"),
        (TYPE_TEXT, b"cd inexistant"),
        (TYPE_TEXT, b"echo salut"),
        (TYPE_TEXT, b"exit_shell"),
    ])
    monkeypatch.setattr(controller, "recv_message", lambda c: next(messages))
    send_mock = MagicMock()
    monkeypatch.setattr(controller, "send_message", send_mock)

    fake_proc = SimpleNamespace(stdout="salut\n", stderr="")
    monkeypatch.setattr(controller.subprocess, "run", lambda *a, **kw: fake_proc)

    controller.run_shell(conn)

    sent_types_and_msgs = [(c.args[1], c.args[2].decode(FORMAT)) for c in send_mock.call_args_list]
    assert any("Shell ouvert" in msg for _, msg in sent_types_and_msgs)
    assert any("sous_dossier" in msg for _, msg in sent_types_and_msgs)
    assert any(t == TYPE_ERROR and "Dossier introuvable" in msg for t, msg in sent_types_and_msgs)
    assert (TYPE_TEXT, "salut") in sent_types_and_msgs
    assert (TYPE_TEXT, "Shell fermé.") in sent_types_and_msgs


# =====================================================================
# Tests de client/capture.py
# =====================================================================

def test_take_screenshot(monkeypatch):
    fake_raw = SimpleNamespace(size=(2, 2), bgra=b"\x00\x00\x00\xff" * 4)

    class FakeMSS:
        monitors = [{}, {"top": 0, "left": 0, "width": 2, "height": 2}]
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def grab(self, mon): return fake_raw

    monkeypatch.setattr(capture.mss, "mss", FakeMSS)

    data = capture.take_screenshot()
    assert data.startswith(b"\xff\xd8")  # Signature JPEG


def test_webcam_snapshot_success_and_error(monkeypatch):
    fake_cap = MagicMock()
    fake_cap.isOpened.return_value = True
    fake_cap.read.return_value = (True, np.zeros((10, 10, 3), dtype=np.uint8))

    monkeypatch.setattr(capture.cv2, "VideoCapture", lambda idx: fake_cap)
    monkeypatch.setattr(capture.cv2, "imencode", lambda ext, frame, params: (True, np.array([1, 2, 3], dtype=np.uint8)))

    data = capture.webcam_snapshot()
    assert data == b"\x01\x02\x03"
    fake_cap.release.assert_called_once()

    # Cas caméra indisponible
    fake_cap.isOpened.return_value = False
    with pytest.raises(RuntimeError):
        capture.webcam_snapshot()


def test_webcam_stream_sends_frames_and_stops(monkeypatch):
    conn = MagicMock()
    fake_cap = MagicMock()
    fake_cap.isOpened.return_value = True
    fake_cap.read.return_value = (True, np.zeros((10, 10, 3), dtype=np.uint8))

    monkeypatch.setattr(capture.cv2, "VideoCapture", lambda idx: fake_cap)
    monkeypatch.setattr(capture.cv2, "imencode", lambda ext, f, p: (True, np.array([9, 8], dtype=np.uint8)))

    send_mock = MagicMock()
    monkeypatch.setattr(capture, "send_message", send_mock)
    monkeypatch.setattr(
        capture,
        "recv_message",
        MagicMock(side_effect=[(TYPE_TEXT, b"next"), (TYPE_TEXT, b"stop")]),
    )

    capture.webcam_stream(conn)

    assert send_mock.call_count == 2
    assert send_mock.call_args_list[0].args == (conn, TYPE_IMAGE, b"\x09\x08")
    fake_cap.release.assert_called_once()


def test_record_audio(monkeypatch):
    fake_samples = np.zeros((4410, 1), dtype=np.int16)
    monkeypatch.setattr(capture.sd, "rec", lambda *a, **kw: fake_samples)
    monkeypatch.setattr(capture.sd, "wait", lambda: None)

    wav_bytes = capture.record_audio(seconds=1, sample_rate=4410)
    assert wav_bytes.startswith(b"RIFF")
    assert b"WAVE" in wav_bytes[:12]


def test_keylogger_lifecycle_and_recording(monkeypatch):
    fake_listener = MagicMock()
    monkeypatch.setattr(capture.keyboard, "Listener", lambda on_press: fake_listener)

    assert "démarré" in capture.start_keylogger()
    assert "déjà actif" in capture.start_keylogger()
    fake_listener.start.assert_called_once()

    # Simule des frappes
    capture.enregistrer_touche(SimpleNamespace(char="a"))
    capture.enregistrer_touche(capture.keyboard.Key.space)
    capture.enregistrer_touche(capture.keyboard.Key.enter)
    capture.enregistrer_touche(SimpleNamespace(name="shift"))

    assert capture.get_keylogs() == "a \n[shift]"
    assert capture.get_keylogs() == "Aucune frappe enregistrée."

    assert "arrêté" in capture.stop_keylogger()
    assert "pas actif" in capture.stop_keylogger()
    fake_listener.stop.assert_called_once()


# =====================================================================
# Tests de client/agent.py
# =====================================================================

def test_connect_agent_retries_then_succeeds(monkeypatch):
    fake_sock = MagicMock()
    fake_sock.connect.side_effect = [ConnectionRefusedError("refused"), None]

    monkeypatch.setattr(agent.socket, "socket", lambda *a: fake_sock)
    sleep_mock = MagicMock()
    monkeypatch.setattr(agent.time, "sleep", sleep_mock)

    result = agent.connect_agent(retry_delay=1)

    assert result is fake_sock
    assert fake_sock.connect.call_count == 2
    sleep_mock.assert_called_once_with(1)


def test_executive_loop_commands(monkeypatch, tmp_path):
    conn = MagicMock()
    monkeypatch.setattr(agent, "connect_agent", lambda: conn)

    # Fichier pour tester download et destination pour TYPE_FILE
    src_file = tmp_path / "doc.txt"
    src_file.write_bytes(b"secret_doc")
    dst_file = tmp_path / "uploaded.txt"

    commands = iter([
        (TYPE_TEXT, b"help"),
        (TYPE_TEXT, b"ipconfig"),
        (TYPE_TEXT, f"download {src_file}".encode(FORMAT)),
        (TYPE_TEXT, b"upload local.txt remote.txt"),
        (TYPE_TEXT, b"search mon_fichier"),
        (TYPE_TEXT, b"hashdump"),
        (TYPE_TEXT, b"screenshot"),
        (TYPE_TEXT, b"keylogger start"),
        (TYPE_TEXT, b"keylogger dump"),
        (TYPE_TEXT, b"keylogger stop"),
        (TYPE_TEXT, b"webcam_snapshot"),
        (TYPE_TEXT, b"record_audio 2"),
        (TYPE_TEXT, b"commande_inconnue"),
        (f"{TYPE_FILE}:{dst_file}", b"contenu_recu"),
        (TYPE_TEXT, b"shutdown"),
    ])

    monkeypatch.setattr(agent, "recv_message", lambda c: next(commands))
    send_mock = MagicMock()
    monkeypatch.setattr(agent, "send_message", send_mock)

    monkeypatch.setattr(agent, "get_agent_help", lambda: "aide")
    monkeypatch.setattr(agent, "get_network_config", lambda: "eth0")
    monkeypatch.setattr(agent, "search_file", lambda q: f"found:{q}")
    monkeypatch.setattr(agent, "hashdump", lambda: (TYPE_TEXT, b"hashes"))
    monkeypatch.setattr(agent, "take_screenshot", lambda: b"jpg_screen")
    monkeypatch.setattr(agent, "start_keylogger", lambda: "started")
    monkeypatch.setattr(agent, "get_keylogs", lambda: "abc")
    monkeypatch.setattr(agent, "stop_keylogger", lambda: "stopped")
    monkeypatch.setattr(agent, "webcam_snapshot", lambda: b"jpg_cam")
    monkeypatch.setattr(agent, "record_audio", lambda s: b"wav_data")

    agent.executive_loop()

    assert dst_file.read_bytes() == b"contenu_recu"
    conn.close.assert_called_once()

    sent = [(c.args[1], c.args[2]) for c in send_mock.call_args_list]
    assert (TYPE_TEXT, b"aide") in sent
    assert (TYPE_TEXT, b"eth0") in sent
    assert (f"{TYPE_FILE}:download/doc.txt", b"secret_doc") in sent
    assert (TYPE_TEXT, b"FILE:local.txt:remote.txt") in sent
    assert (TYPE_TEXT, b"found:mon_fichier") in sent
    assert (TYPE_TEXT, b"hashes") in sent
    assert (TYPE_IMAGE, b"jpg_screen") in sent
    assert (TYPE_IMAGE, b"jpg_cam") in sent
    assert (TYPE_TEXT, DISCONNECT_MESSAGE.encode(FORMAT)) in sent

