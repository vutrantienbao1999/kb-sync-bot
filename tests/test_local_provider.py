import math

import pytest
import chromadb

from src.providers.local_provider import LocalProvider


VOCAB = ["youtube", "schedule", "billing", "screen", "playlist", "settings"]


class FakeEmbedding:
    def __init__(self, embedding):
        self.embedding = embedding


class FakeEmbeddingsResponse:
    def __init__(self, data):
        self.data = data


class FakeMessage:
    def __init__(self, content):
        self.content = content


class FakeChoice:
    def __init__(self, content):
        self.message = FakeMessage(content)


class FakeChatResponse:
    def __init__(self, content):
        self.choices = [FakeChoice(content)]


def _keyword_embed(text: str) -> list[float]:
    """Deterministic: one-hot over 6-word vocab (no zeros — safe for cosine)."""
    vec = [0.1] * len(VOCAB)
    t = text.lower()
    for i, word in enumerate(VOCAB):
        if word in t:
            vec[i] = 1.0
    return vec


class FakeEmbeddingsClient:
    def create(self, input, model):
        if isinstance(input, str):
            input = [input]
        return FakeEmbeddingsResponse([FakeEmbedding(_keyword_embed(t)) for t in input])


class FakeChatClient:
    def create(self, model, messages):
        sources = ""
        for msg in messages:
            if "Article URL:" in msg.get("content", ""):
                sources = msg["content"]
        return FakeChatResponse(f"Answer based on: {sources}")


class FakeClient:
    def __init__(self):
        self.embeddings = FakeEmbeddingsClient()
        self.chat = type("chat", (), {"completions": FakeChatClient()})()


@pytest.fixture()
def provider(tmp_path):
    db = chromadb.EphemeralClient()
    return LocalProvider(client=FakeClient(), db=db)


def test_ensure_vector_store(provider):
    assert provider.ensure_vector_store() == "local-kb"


def test_ensure_assistant(provider):
    assert provider.ensure_assistant() == "local-optibot"


def test_upsert_returns_chunk_ids(provider):
    ref = provider.upsert("101", "101-youtube.md", "How to add a youtube video to your playlist", "https://example.com/101")
    assert "chunk_ids" in ref
    assert len(ref["chunk_ids"]) >= 1


def test_delete_removes_chunks(provider):
    ref = provider.upsert("102", "102-schedule.md", "How to schedule content on your screen", "https://example.com/102")
    provider.delete(ref)
    col = provider._collection()
    result = col.get(ids=ref["chunk_ids"])
    assert result["ids"] == []


def test_answer_returns_text_and_urls(provider):
    provider.upsert("101", "101-youtube.md", "How to add a youtube video\nArticle URL: https://example.com/101-add-youtube-video", "https://example.com/101")
    answer, urls = provider.answer("How do I add a youtube video?")
    assert isinstance(answer, str)
    assert len(answer) > 0
    assert isinstance(urls, list)
