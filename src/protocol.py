from __future__ import annotations

import json
import socket
from typing import Any, Dict


class ProtocolError(Exception):
    """Raised when a JSON message cannot be sent or received correctly."""


def send_json(sock: socket.socket, message: Dict[str, Any]) -> None:
    try:
        data = json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n"
        sock.sendall(data)
    except OSError as exc:
        raise ProtocolError(f"Could not send message: {exc}") from exc


def recv_json(sock: socket.socket) -> Dict[str, Any]:
    chunks: list[bytes] = []

    try:
        while True:
            byte = sock.recv(1)
            if not byte:
                raise ProtocolError("Connection closed by peer")
            if byte == b"\n":
                break
            chunks.append(byte)
    except OSError as exc:
        raise ProtocolError(f"Could not receive message: {exc}") from exc

    raw = b"".join(chunks).decode("utf-8").strip()
    if not raw:
        raise ProtocolError("Received empty message")

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ProtocolError(f"Invalid JSON received: {raw}") from exc

    if not isinstance(payload, dict):
        raise ProtocolError("JSON message must be an object")

    return payload