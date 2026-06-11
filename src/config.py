import os


def require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Set it in your .env file or environment. See .env.sample for the full list."
        )
    return value


# Provider selection (lazy — no validation at import)
PROVIDER = os.environ.get("PROVIDER", "local")
ARTICLE_SOURCE = os.environ.get("ARTICLE_SOURCE", "fixture")
STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "local")

# OpenAI / proxy
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "http://localhost:20128/v1")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "text-embedding-3-small")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "cx/gpt-5.4-mini")

# Embedding-specific overrides (fall back to OPENAI_* if blank)
EMBED_BASE_URL = os.environ.get("EMBED_BASE_URL", "")
EMBED_API_KEY = os.environ.get("EMBED_API_KEY", "")

# Chroma / retrieval
CHROMA_PATH = os.environ.get("CHROMA_PATH", "data/chroma")
RETRIEVAL_TOP_K = int(os.environ.get("RETRIEVAL_TOP_K", "5"))

# Chunking
CHUNK_MAX_CHARS = int(os.environ.get("CHUNK_MAX_CHARS", "1200"))
CHUNK_OVERLAP_CHARS = int(os.environ.get("CHUNK_OVERLAP_CHARS", "200"))

# Zendesk (read lazily by zendesk_client)
ZENDESK_SUBDOMAIN = os.environ.get("ZENDESK_SUBDOMAIN", "")
ZENDESK_EMAIL = os.environ.get("ZENDESK_EMAIL", "")
ZENDESK_API_TOKEN = os.environ.get("ZENDESK_API_TOKEN", "")

# Spaces / S3 (read lazily by state_store)
SPACES_BUCKET = os.environ.get("SPACES_BUCKET", "")
SPACES_REGION = os.environ.get("SPACES_REGION", "")
SPACES_ACCESS_KEY = os.environ.get("SPACES_ACCESS_KEY", "")
SPACES_SECRET_KEY = os.environ.get("SPACES_SECRET_KEY", "")

# OpenAI Assistants / Vector Stores
VECTOR_STORE_ID = os.environ.get("VECTOR_STORE_ID", "")
ASSISTANT_ID = os.environ.get("ASSISTANT_ID", "")

# Legacy token-based chunking constants (kept for pipeline compat)
CHUNK_MAX_TOKENS = 800
CHUNK_OVERLAP_TOKENS = 400
MANIFEST_KEY = "manifest.json"
LAST_RUN_KEY = "last_run.json"
