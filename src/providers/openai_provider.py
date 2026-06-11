import src.config as cfg
from src.providers.base import KnowledgeBaseProvider


class OpenAIProvider(KnowledgeBaseProvider):
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            from src.openai_uploader import get_client
            self._client = get_client()
        return self._client

    def ensure_vector_store(self) -> str:
        vs_id = cfg.VECTOR_STORE_ID
        if not vs_id:
            client = self._get_client()
            vs = client.beta.vector_stores.create(name="OptiBot KB")
            vs_id = vs.id
            print(f"[IMPORTANT] Created Vector Store — set VECTOR_STORE_ID={vs_id} in .env")
        return vs_id

    def ensure_assistant(self) -> str:
        from src.assistant import ensure_assistant as _ensure
        return _ensure(self._get_client(), self.ensure_vector_store())

    def upsert(self, doc_id: str, filename: str, content: str, url: str) -> dict:
        from src.openai_uploader import upload_file, attach_to_vector_store
        client = self._get_client()
        vs_id = self.ensure_vector_store()
        file_id = upload_file(client, filename, content)
        vs_file_id = attach_to_vector_store(client, vs_id, file_id)
        return {"file_id": file_id, "vs_file_id": vs_file_id}

    def delete(self, ref: dict) -> None:
        from src.openai_uploader import detach_and_delete
        client = self._get_client()
        vs_id = self.ensure_vector_store()
        detach_and_delete(client, vs_id, ref["vs_file_id"], ref["file_id"])

    def answer(self, question: str) -> tuple:
        client = self._get_client()
        assistant_id = cfg.ASSISTANT_ID
        if not assistant_id:
            assistant_id = self.ensure_assistant()

        thread = client.beta.threads.create()
        client.beta.threads.messages.create(thread_id=thread.id, role="user", content=question)
        run = client.beta.threads.runs.create_and_poll(thread_id=thread.id, assistant_id=assistant_id)

        messages = client.beta.threads.messages.list(thread_id=thread.id, order="asc")
        answer_text = ""
        for msg in messages.data:
            if msg.role == "assistant":
                for block in msg.content:
                    if hasattr(block, "text"):
                        answer_text += block.text.value

        cited_urls = []
        for line in answer_text.splitlines():
            line = line.strip()
            if line.startswith("Article URL:"):
                u = line.split("Article URL:", 1)[1].strip()
                if u and u not in cited_urls:
                    cited_urls.append(u)

        return answer_text, cited_urls
