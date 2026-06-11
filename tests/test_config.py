import importlib
import os
import sys

import pytest


def _reimport_config():
    """Force fresh reimport of src.config."""
    for mod in list(sys.modules.keys()):
        if mod.startswith("src"):
            del sys.modules[mod]
    return importlib.import_module("src.config")


def test_import_with_no_env_vars(monkeypatch):
    """import src.config must succeed with zero env vars."""
    for key in [
        "OPENAI_API_KEY", "ZENDESK_SUBDOMAIN", "ZENDESK_EMAIL", "ZENDESK_API_TOKEN",
        "SPACES_BUCKET", "SPACES_REGION", "SPACES_ACCESS_KEY", "SPACES_SECRET_KEY",
    ]:
        monkeypatch.delenv(key, raising=False)
    cfg = _reimport_config()
    assert cfg is not None


def test_require_raises_when_missing(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cfg = _reimport_config()
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        cfg.require("OPENAI_API_KEY")


def test_require_returns_value_when_set(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    cfg = _reimport_config()
    assert cfg.require("OPENAI_API_KEY") == "sk-test-123"


def test_new_provider_vars_have_defaults(monkeypatch):
    for key in ["PROVIDER", "ARTICLE_SOURCE", "STORAGE_BACKEND", "OPENAI_BASE_URL",
                "EMBED_MODEL", "CHAT_MODEL", "CHROMA_PATH"]:
        monkeypatch.delenv(key, raising=False)
    cfg = _reimport_config()
    assert cfg.PROVIDER == "local"
    assert cfg.ARTICLE_SOURCE == "fixture"
    assert cfg.STORAGE_BACKEND == "local"
    assert cfg.OPENAI_BASE_URL == "http://localhost:20128/v1"
    assert cfg.EMBED_MODEL == "text-embedding-3-small"
    assert cfg.CHAT_MODEL == "cx/gpt-5.4-mini"
    assert cfg.CHROMA_PATH == "data/chroma"


def test_retrieval_and_chunk_vars(monkeypatch):
    monkeypatch.delenv("RETRIEVAL_TOP_K", raising=False)
    monkeypatch.delenv("CHUNK_MAX_CHARS", raising=False)
    monkeypatch.delenv("CHUNK_OVERLAP_CHARS", raising=False)
    cfg = _reimport_config()
    assert cfg.RETRIEVAL_TOP_K == 5
    assert cfg.CHUNK_MAX_CHARS == 1200
    assert cfg.CHUNK_OVERLAP_CHARS == 200


def test_embed_override_vars_default_to_empty(monkeypatch):
    monkeypatch.delenv("EMBED_BASE_URL", raising=False)
    monkeypatch.delenv("EMBED_API_KEY", raising=False)
    cfg = _reimport_config()
    assert cfg.EMBED_BASE_URL == ""
    assert cfg.EMBED_API_KEY == ""


def test_embed_override_vars_configurable(monkeypatch):
    monkeypatch.setenv("EMBED_BASE_URL", "http://localhost:11435/v1")
    monkeypatch.setenv("EMBED_API_KEY", "sk-local-embed")
    cfg = _reimport_config()
    assert cfg.EMBED_BASE_URL == "http://localhost:11435/v1"
    assert cfg.EMBED_API_KEY == "sk-local-embed"
