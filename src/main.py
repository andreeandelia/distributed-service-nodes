"""Application entry point."""

from __future__ import annotations

import argparse

from .node import Node


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Distributed Service Nodes")
    parser.add_argument(
        "--node-config",
        required=True,
        help="Path to node configuration JSON",
    )
    parser.add_argument(
        "--services-config",
        required=True,
        help="Path to services configuration JSON",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    node = Node(args.node_config, args.services_config)
    node.start()


if __name__ == "__main__":
    main()