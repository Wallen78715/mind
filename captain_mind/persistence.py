"""Persistent state store for Captain Mind.

Rule: no identity-critical or authority-critical state may live only in RAM.
Everything durable goes through this store with atomic writes.
"""
import json
import os


class Store:
    def __init__(self, root: str):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def path(self, name: str) -> str:
        return os.path.join(self.root, name)

    def read_json(self, name: str, default=None):
        p = self.path(name)
        if not os.path.exists(p):
            return default
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)

    def write_json(self, name: str, data) -> None:
        p = self.path(name)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
        os.replace(tmp, p)
