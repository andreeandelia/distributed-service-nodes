from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


class ServiceManager:
    """Keeps service definitions and simulated runtime states."""

    def __init__(self, services_config_path: str):
        self.services_config_path = Path(services_config_path)
        self.services: Dict[str, Dict[str, Any]] = {}
        self.states: Dict[str, str] = {}
        self._load_services()

    def _load_services(self) -> None:
        with self.services_config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)

        for service in config.get("services", []):
            name = service.get("name")
            if not name:
                continue

            self.services[name] = {
                "name": name,
                "start_command": service.get("start_command", f"simulate start {name}"),
                "stop_command": service.get("stop_command", f"simulate stop {name}"),
            }
            self.states[name] = service.get("initial_state", "stopped")

    def list_services(self) -> Dict[str, Any]:
        return {
            "status": "ok",
            "services": [
                {
                    "name": name,
                    "state": self.states[name],
                    "start_command": service["start_command"],
                    "stop_command": service["stop_command"],
                }
                for name, service in sorted(self.services.items())
            ],
        }

    def get_status(self, service_name: str) -> Dict[str, Any]:
        if service_name not in self.services:
            return {
                "status": "error",
                "exit_code": 1,
                "message": f"Service '{service_name}' not found",
            }

        return {
            "status": "ok",
            "service": service_name,
            "state": self.states[service_name],
        }

    def start_service(self, service_name: str) -> Dict[str, Any]:
        if service_name not in self.services:
            return {
                "status": "error",
                "service": service_name,
                "action": "start",
                "exit_code": 1,
                "message": f"Service '{service_name}' not found",
            }

        if self.states[service_name] == "running":
            return {
                "status": "ok",
                "service": service_name,
                "action": "start",
                "exit_code": 0,
                "message": f"Service '{service_name}' is already running",
            }

        command = self.services[service_name]["start_command"]
        self.states[service_name] = "running"

        return {
            "status": "ok",
            "service": service_name,
            "action": "start",
            "exit_code": 0,
            "command": command,
            "message": f"Service '{service_name}' started successfully",
        }

    def stop_service(self, service_name: str) -> Dict[str, Any]:
        if service_name not in self.services:
            return {
                "status": "error",
                "service": service_name,
                "action": "stop",
                "exit_code": 1,
                "message": f"Service '{service_name}' not found",
            }

        if self.states[service_name] == "stopped":
            return {
                "status": "ok",
                "service": service_name,
                "action": "stop",
                "exit_code": 0,
                "message": f"Service '{service_name}' is already stopped",
            }

        command = self.services[service_name]["stop_command"]
        self.states[service_name] = "stopped"

        return {
            "status": "ok",
            "service": service_name,
            "action": "stop",
            "exit_code": 0,
            "command": command,
            "message": f"Service '{service_name}' stopped successfully",
        }
