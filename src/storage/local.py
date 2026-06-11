import json
from pathlib import Path

from src.storage.base import StateStore


class LocalStateStore(StateStore):
    def __init__(self, root="data/state"):
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)

    def load_manifest(self) -> dict:
        path = self._root / "manifest.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text())

    def save_manifest(self, manifest: dict) -> None:
        (self._root / "manifest.json").write_text(json.dumps(manifest, indent=2))

    def save_last_run(self, data: dict) -> None:
        (self._root / "last_run.json").write_text(json.dumps(data, indent=2))
