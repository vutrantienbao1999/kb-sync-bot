import inspect

import pytest


def test_knowledge_base_provider_abc():
    from src.providers.base import KnowledgeBaseProvider
    abstract = {
        name for name, method in inspect.getmembers(KnowledgeBaseProvider, predicate=inspect.isfunction)
        if getattr(method, "__isabstractmethod__", False)
    }
    assert abstract == {"ensure_vector_store", "ensure_assistant", "upsert", "delete", "answer"}


def test_article_source_abc():
    from src.source.base import ArticleSource
    abstract = {
        name for name, method in inspect.getmembers(ArticleSource, predicate=inspect.isfunction)
        if getattr(method, "__isabstractmethod__", False)
    }
    assert abstract == {"fetch_all_articles"}


def test_state_store_abc():
    from src.storage.base import StateStore
    abstract = {
        name for name, method in inspect.getmembers(StateStore, predicate=inspect.isfunction)
        if getattr(method, "__isabstractmethod__", False)
    }
    assert abstract == {"load_manifest", "save_manifest", "save_last_run"}


def test_cannot_instantiate_abstract_classes():
    from src.providers.base import KnowledgeBaseProvider
    from src.source.base import ArticleSource
    from src.storage.base import StateStore
    for cls in (KnowledgeBaseProvider, ArticleSource, StateStore):
        with pytest.raises(TypeError):
            cls()
