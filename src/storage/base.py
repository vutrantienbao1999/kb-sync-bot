from abc import ABC, abstractmethod


class StateStore(ABC):
    @abstractmethod
    def load_manifest(self) -> dict: ...

    @abstractmethod
    def save_manifest(self, manifest: dict) -> None: ...

    @abstractmethod
    def save_last_run(self, data: dict) -> None: ...
