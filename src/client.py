"""TCP client side of a hybrid node."""

from __future__ import annotations

import socket
import threading
import time
from typing import Any, Dict, List, Optional

from .protocol import ProtocolError, recv_json, send_json


class NodeClient:
    """Maintains exactly one active outgoing connection to a configured neighbor."""

    def __init__(self, node_id: str, neighbors: List[Dict[str, Any]]):
        self.node_id = node_id
        self.neighbors = neighbors

        self._socket: Optional[socket.socket] = None
        self._active_neighbor: Optional[Dict[str, Any]] = None
        self._lock = threading.Lock()
        self._stop_event = threading.Event()

        self._manager_thread: threading.Thread | None = None
        self._heartbeat_thread: threading.Thread | None = None

    @property
    def active_neighbor(self) -> Optional[Dict[str, Any]]:
        return self._active_neighbor

    def start(self) -> None:
        self._manager_thread = threading.Thread(
            target=self._connection_manager_loop,
            name=f"{self.node_id}-connection-manager",
            daemon=True,
        )

        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            name=f"{self.node_id}-heartbeat",
            daemon=True,
        )

        self._manager_thread.start()
        self._heartbeat_thread.start()

    def stop(self) -> None:
        self._stop_event.set()

        with self._lock:
            self._close_connection_locked()

    def is_connected(self) -> bool:
        return self._socket is not None and self._active_neighbor is not None

    def send_request(self, request: Dict[str, Any], silent: bool = False) -> Dict[str, Any]:
        with self._lock:
            if not self._socket or not self._active_neighbor:
                return {
                    "status": "error",
                    "exit_code": 1,
                    "message": "No active remote connection",
                }

            try:
                send_json(self._socket, request)
                return recv_json(self._socket)

            except ProtocolError as exc:
                lost_neighbor = (
                    self._active_neighbor.get("node_id", "unknown")
                    if self._active_neighbor
                    else "unknown"
                )

                self._close_connection_locked()

                if not silent:
                    print(f"[{self.node_id}] Lost connection to {lost_neighbor}: {exc}")

                return {
                    "status": "error",
                    "exit_code": 1,
                    "message": f"Connection lost: {exc}",
                }

    def _connection_manager_loop(self) -> None:
        while not self._stop_event.is_set():
            if not self.is_connected():
                self._try_connect_to_neighbors()

            time.sleep(1.0)

    def _heartbeat_loop(self) -> None:
        while not self._stop_event.is_set():
            time.sleep(3.0)

            if self.is_connected():
                response = self.send_request(
                    {"type": "PING", "from": self.node_id},
                    silent=True,
                )

                if response.get("status") != "ok":
                    print(f"[{self.node_id}] Heartbeat failed. Reconnection will be attempted.")

    def _try_connect_to_neighbors(self) -> None:
        for neighbor in self.neighbors:
            if self._stop_event.is_set() or self.is_connected():
                return

            node_id = neighbor.get("node_id", "unknown")
            host = neighbor.get("host", "127.0.0.1")
            port = int(neighbor.get("port"))

            print(f"[{self.node_id}] Trying to connect to {node_id} at {host}:{port}...")

            candidate_socket: socket.socket | None = None

            try:
                candidate_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                candidate_socket.settimeout(3.0)
                candidate_socket.connect((host, port))
                candidate_socket.settimeout(None)

                send_json(candidate_socket, {"type": "HELLO", "from": self.node_id})
                response = recv_json(candidate_socket)

                if response.get("status") != "ok":
                    raise ProtocolError(f"HELLO rejected by {node_id}: {response}")

                with self._lock:
                    self._socket = candidate_socket
                    self._active_neighbor = neighbor

                print(f"[{self.node_id}] Connected to {node_id}.")
                return

            except (OSError, ProtocolError, ValueError) as exc:
                print(f"[{self.node_id}] Could not connect to {node_id}: {exc}")

                if candidate_socket:
                    try:
                        candidate_socket.close()
                    except OSError:
                        pass

        time.sleep(2.0)

    def _close_connection_locked(self) -> None:
        if self._socket:
            try:
                self._socket.close()
            except OSError:
                pass

        self._socket = None
        self._active_neighbor = None