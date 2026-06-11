import time
import src.config as cfg
from src.chunking import chunk_text
from src.providers.base import KnowledgeBaseProvider


_EMBED_MIN_INTERVAL = 1.5  # seconds between embed calls to avoid rate limits
_last_embed_time = 0.0


class LocalProvider(KnowledgeBaseProvider):
    def __init__(self, client=None, embed_client=None, db=None, collection_name="kb-articles"):
        self._client = client
        self._embed_client = embed_client
        self._db = db
        self._collection_name = collection_name

    def _get_client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(
                api_key=cfg.require("OPENAI_API_KEY"),
                base_url=cfg.OPENAI_BASE_URL or None,
            )
        return self._client

    def _get_embed_client(self):
        if self._embed_client is None:
            from openai import OpenAI
            api_key = cfg.EMBED_API_KEY or cfg.require("OPENAI_API_KEY")
            base_url = cfg.EMBED_BASE_URL or cfg.OPENAI_BASE_URL or None
            self._embed_client = OpenAI(api_key=api_key, base_url=base_url, timeout=60.0)
        return self._embed_client

    def _get_db(self):
        if self._db is None:
            import chromadb
            self._db = chromadb.PersistentClient(path=cfg.CHROMA_PATH)
        return self._db

    def _collection(self):
        return self._get_db().get_or_create_collection(self._collection_name)

    def ensure_vector_store(self) -> str:
        return "local-kb"

    def ensure_assistant(self) -> str:
        return "local-optibot"

    def _embed(self, texts: list) -> list:
        global _last_embed_time
        elapsed = time.monotonic() - _last_embed_time
        if elapsed < _EMBED_MIN_INTERVAL:
            time.sleep(_EMBED_MIN_INTERVAL - elapsed)
        for attempt in range(4):
            if attempt > 0:
                time.sleep(3.0 * attempt)
            try:
                resp = self._get_embed_client().embeddings.create(input=texts, model=cfg.EMBED_MODEL)
                _last_embed_time = time.monotonic()
                if not resp.data:
                    raise ValueError("No embedding data received")
                return [item.embedding for item in resp.data]
            except BaseException as exc:
                if attempt == 3:
                    raise

    def upsert(self, doc_id: str, filename: str, content: str, url: str) -> dict:
        if not content:
            return {"chunk_ids": []}

        chunks = chunk_text(content)
        if not chunks:
            return {"chunk_ids": []}

        ids = [f"{doc_id}__chunk{i}" for i in range(len(chunks))]
        embeddings = self._embed(chunks)
        metadatas = [{"doc_id": doc_id, "url": url, "filename": filename} for _ in chunks]

        col = self._collection()
        col.upsert(ids=ids, embeddings=embeddings, documents=chunks, metadatas=metadatas)
        return {"chunk_ids": ids}

    def delete(self, ref: dict) -> None:
        ids = ref.get("chunk_ids", [])
        if ids:
            self._collection().delete(ids=ids)

    def answer(self, question: str) -> tuple:
        q_embed = self._embed([question])[0]
        col = self._collection()
        results = col.query(query_embeddings=[q_embed], n_results=cfg.RETRIEVAL_TOP_K)

        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        context_parts = []
        urls = []
        for doc, meta in zip(docs, metas):
            url = meta.get("url", "")
            context_parts.append(f"Article URL: {url}\n{doc}")
            if url and url not in urls:
                urls.append(url)

        context = "\n\n".join(context_parts)
        messages = [
            {"role": "system", "content": "You are a helpful support assistant. Answer using only the provided articles. Cite URLs."},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ]

        resp = self._get_client().chat.completions.create(model=cfg.CHAT_MODEL, messages=messages)
        answer_text = resp.choices[0].message.content

        cited_urls = []
        for line in answer_text.splitlines():
            line = line.strip()
            if line.startswith("Article URL:"):
                u = line.split("Article URL:", 1)[1].strip()
                if u and u not in cited_urls:
                    cited_urls.append(u)

        return answer_text, cited_urls if cited_urls else urls
