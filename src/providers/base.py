from abc import ABC, abstractmethod


class KnowledgeBaseProvider(ABC):
    @abstractmethod
    def ensure_vector_store(self) -> str: ...

    @abstractmethod
    def ensure_assistant(self) -> str: ...

    @abstractmethod
    def upsert(self, doc_id: str, filename: str, content: str, url: str) -> dict: ...

    @abstractmethod
    def delete(self, ref: dict) -> None: ...

    @abstractmethod
    def answer(self, question: str) -> tuple: ...
