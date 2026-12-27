import importlib
import logging
import os
import socket
import struct
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from cryptography.fernet import Fernet, InvalidToken

# Garantit qu'une clé valide existe avant l'import de common.network (utile en CI ou sans .env)
os.environ.setdefault("RAT_SECRET_KEY", Fernet.generate_key().decode())

from common import config, logger as common_logger, network, protocol


# =====================================================================
# Tests de common/logger.py
# =====================================================================

def test_setup_logging_creates_file_and_writes(tmp_path):
    log_file = tmp_path / "nested" / "test.log"
    common_logger.setup_logging(log_file=str(log_file), level="DEBUG")

    test_log = logging.getLogger("TEST")
    test_log.debug("message de test debug")

    assert log_file.is_file()
    content = log_file.read_text(encoding="utf-8")
    assert "TEST" in content
    assert "DEBUG" in content
    assert "message de test debug" in content


def test_setup_logging_invalid_level_defaults_to_info(tmp_path):
    log_file = tmp_path / "fallback.log"
    common_logger.setup_logging(log_file=str(log_file), level="NIVEAU_INCONNU")
    assert logging.getLogger().level == logging.INFO


# =====================================================================
# Tests de common/network.py
# =====================================================================

def test_recv_exact_fragmented_chunks():
    mock_sock = MagicMock()
    mock_sock.recv.side_effect = [b"he", b"llo ", b"world"]

    result = network.recv_exact(mock_sock, 11)
    assert result == b"hello world"
    assert mock_sock.recv.call_count == 3


def test_recv_exact_connection_closed():
    mock_sock = MagicMock()
    mock_sock.recv.side_effect = [b"abc", b""]

    with pytest.raises(ConnectionError):
        network.recv_exact(mock_sock, 10)


def test_send_and_recv_packet_roundtrip():
    s1, s2 = socket.socketpair()
    try:
        payload = b"donnees secretes \x00\xff\x10"
        network.send_packet(s1, payload)
        received = network.recv_packet(s2)
        assert received == payload
    finally:
        s1.close()
        s2.close()


def test_send_packet_encrypts_payload():
    s1, s2 = socket.socketpair()
    try:
        payload = b"texte_en_clair_tres_visible"
        network.send_packet(s1, payload)

        # Lecture brute sur le socket pour vérifier que le clair n'apparaît pas
        header = network.recv_exact(s2, network.HEADER_SIZE)
        (size,) = struct.unpack(network.HEADER_FORMAT, header)
        raw_encrypted = network.recv_exact(s2, size)

        assert payload not in raw_encrypted
        assert network.cipher.decrypt(raw_encrypted) == payload
    finally:
        s1.close()
        s2.close()


def test_recv_packet_tampered_data_raises():
    s1, s2 = socket.socketpair()
    try:
        fake_encrypted = b"paquet_corrompu_non_fernet"
        header = struct.pack(network.HEADER_FORMAT, len(fake_encrypted))
        s1.sendall(header + fake_encrypted)

        with pytest.raises(InvalidToken):
            network.recv_packet(s2)
    finally:
        s1.close()
        s2.close()


def test_network_missing_key_exits(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda: None)
    monkeypatch.delenv("RAT_SECRET_KEY", raising=False)

    with pytest.raises(SystemExit):
        importlib.reload(network)

    # Restaure un état valide pour les tests suivants
    monkeypatch.setenv("RAT_SECRET_KEY", Fernet.generate_key().decode())
    importlib.reload(network)


def test_network_invalid_key_exits(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda: None)
    monkeypatch.setenv("RAT_SECRET_KEY", "cle_invalide")

    with pytest.raises(SystemExit):
        importlib.reload(network)

    # Restaure un état valide pour les tests suivants
    monkeypatch.setenv("RAT_SECRET_KEY", Fernet.generate_key().decode())
    importlib.reload(network)


# =====================================================================
# Tests de common/protocol.py
# =====================================================================

@pytest.mark.parametrize(
    "msg_type, data",
    [
        (protocol.TYPE_TEXT, b"bonjour"),
        (protocol.TYPE_TEXT, b"ligne1\nligne2\nligne3"),
        (protocol.TYPE_IMAGE, b"\x89PNG\r\n\x1a\n"),
        (protocol.TYPE_FILE, b""),
        (protocol.TYPE_ERROR, b"Permission denied"),
        (protocol.TYPE_EVENT, b"key_a"),
    ],
)
def test_send_and_recv_message(msg_type, data):
    s1, s2 = socket.socketpair()
    try:
        protocol.send_message(s1, msg_type, data)
        received_type, received_data = protocol.recv_message(s2)
        assert received_type == msg_type
        assert received_data == data
    finally:
        s1.close()
        s2.close()


def test_read_file_bytes_success(tmp_path):
    f = tmp_path / "sample.bin"
    f.write_bytes(b"\x01\x02\x03abc")
    assert protocol.read_file_bytes(str(f)) == b"\x01\x02\x03abc"


def test_read_file_bytes_missing_or_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        protocol.read_file_bytes(str(tmp_path / "inexistant.txt"))

    with pytest.raises(FileNotFoundError):
        protocol.read_file_bytes(str(tmp_path))


def test_save_file_bytes_creates_parents(tmp_path):
    dest = tmp_path / "a" / "b" / "out.bin"
    protocol.save_file_bytes(str(dest), b"contenu binaire")

    assert dest.is_file()
    assert dest.read_bytes() == b"contenu binaire"

