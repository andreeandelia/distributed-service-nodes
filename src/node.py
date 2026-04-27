"""Hybrid node orchestration and console UI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from .client import NodeClient
from .server import NodeServer
from .service_manager import ServiceManager


class Node:
    """A node that is both server and client."""

    def __init__(self, node_config_path: str, services_config_path: str):
        self.node_config_path = Path(node_config_path)
        self.services_config_path = Path(services_config_path)
        self.config = self._load_node_config()

        self.node_id = self.config["node_id"]
        self.host = self.config.get("host", "127.0.0.1")
        self.port = int(self.config["port"])
        self.neighbors = self.config.get("neighbors", [])

        self.service_manager = ServiceManager(services_config_path)
        self.server = NodeServer(
            self.node_id,
            self.host,
            self.port,
            self.service_manager,
        )
        self.client = NodeClient(self.node_id, self.neighbors)

    def _load_node_config(self) -> Dict[str, Any]:
        with self.node_config_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def start(self) -> None:
        self.server.start()
        self.client.start()
        self._command_loop()

    def stop(self) -> None:
        print(f"[{self.node_id}] Shutting down...")
        self.client.stop()
        self.server.stop()

    def _command_loop(self) -> None:
        self._print_help()

        while True:
            try:
                raw_command = input(f"{self.node_id}> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                self.stop()
                return

            if not raw_command:
                continue

            parts = raw_command.split()
            command = parts[0].lower()

            if command in {"exit", "quit"}:
                self.stop()
                return

            if command == "help":
                self._print_help()
                continue

            if command == "peers":
                self._print_peers()
                continue

            if command == "connected":
                self._print_connected_neighbor()
                continue

            if len(parts) < 2:
                self._print_invalid_command()
                continue

            target = parts[0].lower()
            action = parts[1].lower()
            service = parts[2] if len(parts) >= 3 else None

            if target == "local":
                self._handle_local_command(action, service)
            elif target == "remote":
                self._handle_remote_command(action, service)
            else:
                self._print_invalid_command()

    def _handle_local_command(self, action: str, service: str | None) -> None:
        if action == "services":
            self._print_response(self.service_manager.list_services())

        elif action == "status" and service:
            self._print_response(self.service_manager.get_status(service))

        elif action == "start" and service:
            self._print_response(self.service_manager.start_service(service))

        elif action == "stop" and service:
            self._print_response(self.service_manager.stop_service(service))

        else:
            self._print_invalid_command()

    def _handle_remote_command(self, action: str, service: str | None) -> None:
        if action == "services":
            response = self.client.send_request(
                {
                    "type": "LIST_SERVICES",
                    "from": self.node_id,
                }
            )

        elif action == "status" and service:
            response = self.client.send_request(
                {
                    "type": "SERVICE_STATUS",
                    "service": service,
                    "from": self.node_id,
                }
            )

        elif action == "start" and service:
            response = self.client.send_request(
                {
                    "type": "START_SERVICE",
                    "service": service,
                    "from": self.node_id,
                }
            )

        elif action == "stop" and service:
            response = self.client.send_request(
                {
                    "type": "STOP_SERVICE",
                    "service": service,
                    "from": self.node_id,
                }
            )

        else:
            self._print_invalid_command()
            return

        self._print_response(response)

    def _print_peers(self) -> None:
        print("Configured neighbors:")

        if not self.neighbors:
            print("  - none")
            return

        active = self.client.active_neighbor

        for neighbor in self.neighbors:
            marker = ""
            if active and active.get("node_id") == neighbor.get("node_id"):
                marker = " [ACTIVE]"

            print(
                f"  - {neighbor['node_id']} "
                f"at {neighbor['host']}:{neighbor['port']}{marker}"
            )

    def _print_connected_neighbor(self) -> None:
        active = self.client.active_neighbor

        if not active:
            print("No active remote connection.")
            return

        print(f"Connected to {active['node_id']} at {active['host']}:{active['port']}")

    def _print_response(self, response: Dict[str, Any]) -> None:
        if response.get("status") == "ok":
            print("[OK]")
        else:
            print("[ERROR]")

        if "services" in response:
            print(f"Node: {response.get('node_id', self.node_id)}")

            for service in response["services"]:
                print(f"  - {service['name']}: {service['state']}")

            return

        for key, value in response.items():
            print(f"  {key}: {value}")

    def _print_help(self) -> None:
        print(
            "\nAvailable commands:\n"
            "  help\n"
            "  peers\n"
            "  connected\n"
            "  local services\n"
            "  local status <service-name>\n"
            "  local start <service-name>\n"
            "  local stop <service-name>\n"
            "  remote services\n"
            "  remote status <service-name>\n"
            "  remote start <service-name>\n"
            "  remote stop <service-name>\n"
            "  exit\n"
        )

    def _print_invalid_command(self) -> None:
        print("Invalid command. Type 'help' to see available commands.")