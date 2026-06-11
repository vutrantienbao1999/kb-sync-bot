from src.storage.base import StateStore


class SpacesStateStore(StateStore):
    def load_manifest(self) -> dict:
        from src.state_store import load_manifest
        return load_manifest()

    def save_manifest(self, manifest: dict) -> None:
        from src.state_store import save_manifest
        save_manifest(manifest)

    def save_last_run(self, data: dict) -> None:
        from src.state_store import save_last_run
        save_last_run(data)
