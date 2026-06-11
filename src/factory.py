import src.config as cfg


def get_source():
    backend = cfg.ARTICLE_SOURCE
    if backend == "fixture":
        from src.source.fixture import FixtureArticleSource
        return FixtureArticleSource()
    elif backend == "zendesk":
        from src.source.zendesk import ZendeskArticleSource
        return ZendeskArticleSource()
    raise ValueError(f"Unknown ARTICLE_SOURCE: {backend!r}")


def get_provider():
    backend = cfg.PROVIDER
    if backend == "local":
        from src.providers.local_provider import LocalProvider
        return LocalProvider()
    elif backend == "openai":
        from src.providers.openai_provider import OpenAIProvider
        return OpenAIProvider()
    raise ValueError(f"Unknown PROVIDER: {backend!r}")


def get_state_store():
    backend = cfg.STORAGE_BACKEND
    if backend == "local":
        from src.storage.local import LocalStateStore
        return LocalStateStore()
    elif backend == "spaces":
        from src.storage.spaces import SpacesStateStore
        return SpacesStateStore()
    raise ValueError(f"Unknown STORAGE_BACKEND: {backend!r}")
