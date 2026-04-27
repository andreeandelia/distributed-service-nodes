"""TCP server side of a hybrid node."""

from __future__ import annotations

import socket
import threading
from typing import Any, Dict, Tuple

from .protocol import ProtocolError, recv_json, send_json
from .service_manager import ServiceManager


class NodeServer:
    """Accepts TCP requests from other nodes and executes local commands."""

    def __init__(self, node_id: str, host: str, port: int, service_manager: ServiceManager):
        self.node_id = node_id
        self.host = host
        self.port = port
        self.service_manager = service_manager

        self._server_socket: socket.socket | None = None
        self._client_sockets: set[socket.socket] = set()
        self._client_sockets_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(
            target=self._serve,
            name=f"{self.node_id}-server",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

        if self._server_socket:
            try:
                self._server_socket.close()
            except OSError:
                pass

        with self._client_sockets_lock:
            for client_socket in list(self._client_sockets):
                try:
                    client_socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

                try:
                    client_socket.close()
                except OSError:
                    pass

            self._client_sockets.clear()

    def _serve(self) -> None:
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind((self.host, self.port))
        self._server_socket.listen()
        self._server_socket.settimeout(1.0)

        print(f"[{self.node_id}] Server started on {self.host}:{self.port}")

        while not self._stop_event.is_set():
            try:
                client_socket, address = self._server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            threading.Thread(
                target=self._handle_client,
                args=(client_socket, address),
                name=f"{self.node_id}-client-handler",
                daemon=True,
            ).start()

        print(f"[{self.node_id}] Server stopped")

    def _handle_client(self, client_socket: socket.socket, address: Tuple[str, int]) -> None:
        print(f"[{self.node_id}] Accepted connection from {address[0]}:{address[1]}")

        with self._client_sockets_lock:
            self._client_sockets.add(client_socket)

        try:
            with client_socket:
                while not self._stop_event.is_set():
                    try:
                        request = recv_json(client_socket)
                        response = self._dispatch(request)
                        send_json(client_socket, response)

                    except ProtocolError as exc:
                        print(f"[{self.node_id}] Connection closed or invalid request from {address}: {exc}")
                        break

                    except Exception as exc:
                        error_response = {
                            "status": "error",
                            "exit_code": 1,
                            "message": f"Internal server error: {exc}",
                        }

                        try:
                            send_json(client_socket, error_response)
                        except ProtocolError:
                            break

        finally:
            with self._client_sockets_lock:
                self._client_sockets.discard(client_socket)

    def _dispatch(self, request: Dict[str, Any]) -> Dict[str, Any]:
        request_type = request.get("type")

        if request_type == "HELLO":
            return {
                "status": "ok",
                "type": "HELLO_ACK",
                "node_id": self.node_id,
                "message": f"Connected to {self.node_id}",
            }

        if request_type == "PING":
            return {
                "status": "ok",
                "type": "PONG",
                "node_id": self.node_id,
            }

        if request_type == "LIST_SERVICES":
            response = self.service_manager.list_services()
            response["node_id"] = self.node_id
            return response

        if request_type == "SERVICE_STATUS":
            return self.service_manager.get_status(str(request.get("service", "")))

        if request_type == "START_SERVICE":
            return self.service_manager.start_service(str(request.get("service", "")))

        if request_type == "STOP_SERVICE":
            return self.service_manager.stop_service(str(request.get("service", "")))

        return {
            "status": "error",
            "exit_code": 1,
            "message": f"Unknown request type: {request_type}",
        }