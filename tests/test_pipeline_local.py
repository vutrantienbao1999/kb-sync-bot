"""
E2E pipeline tests using FakeProvider + FixtureSource + LocalStateStore.
4 delta scenarios + idempotency.
"""
import copy
import json
import os
import pytest
import chromadb

from src.providers.local_provider import LocalProvider
from src.source.fixture import FixtureArticleSource
from src.storage.local import LocalStateStore
from src import pipeline


# Reuse FakeClient from test_local_provider pattern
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


def _keyword_embed(text):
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
        return FakeChatResponse("Fake answer")


class FakeClient:
    def __init__(self):
        self.embeddings = FakeEmbeddingsClient()
        self.chat = type("chat", (), {"completions": FakeChatClient()})()


@pytest.fixture()
def infra(tmp_path):
    db = chromadb.EphemeralClient()
    provider = LocalProvider(client=FakeClient(), db=db)
    source = FixtureArticleSource()
    store = LocalStateStore(root=str(tmp_path / "state"))
    return provider, source, store


def test_first_run_adds_all(infra):
    provider, source, store = infra
    result = pipeline.run(provider=provider, source=source, store=store)
    assert result["added"] == 5
    assert result["updated"] == 0
    assert result["skipped"] == 0
    assert result["deleted"] == 0


def test_second_run_is_idempotent(infra):
    provider, source, store = infra
    pipeline.run(provider=provider, source=source, store=store)
    result = pipeline.run(provider=provider, source=source, store=store)
    assert result["added"] == 0
    assert result["updated"] == 0
    assert result["skipped"] == 5
    assert result["deleted"] == 0


def test_edit_one_article_marks_updated(infra, monkeypatch):
    provider, source, store = infra
    pipeline.run(provider=provider, source=source, store=store)

    original_fetch = source.fetch_all_articles

    def patched_fetch():
        articles = original_fetch()
        articles = copy.deepcopy(articles)
        for a in articles:
            if a["id"] == 101:
                a["body"] = "<p>UPDATED: New content about youtube videos</p>"
        return articles

    monkeypatch.setattr(source, "fetch_all_articles", patched_fetch)
    result = pipeline.run(provider=provider, source=source, store=store)
    assert result["added"] == 0
    assert result["updated"] == 1
    assert result["skipped"] == 4
    assert result["deleted"] == 0


def test_remove_one_article_marks_deleted(infra, monkeypatch):
    provider, source, store = infra
    pipeline.run(provider=provider, source=source, store=store)

    original_fetch = source.fetch_all_articles

    def patched_fetch():
        articles = original_fetch()
        return [a for a in articles if a["id"] != 105]

    monkeypatch.setattr(source, "fetch_all_articles", patched_fetch)
    result = pipeline.run(provider=provider, source=source, store=store)
    assert result["added"] == 0
    assert result["updated"] == 0
    assert result["skipped"] == 4
    assert result["deleted"] == 1
