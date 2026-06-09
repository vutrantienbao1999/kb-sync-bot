import io

from openai import OpenAI

from src.config import CHUNK_MAX_TOKENS, CHUNK_OVERLAP_TOKENS, OPENAI_API_KEY


def get_client() -> OpenAI:
    return OpenAI(api_key=OPENAI_API_KEY)


def upload_file(client: OpenAI, filename: str, content: str) -> str:
    response = client.files.create(
        file=(filename, io.BytesIO(content.encode()), "text/plain"),
        purpose="assistants",
    )
    return response.id


def attach_to_vector_store(client: OpenAI, vector_store_id: str, file_id: str) -> str:
    vsf = client.beta.vector_stores.files.create(
        vector_store_id=vector_store_id,
        file_id=file_id,
        chunking_strategy={
            "type": "static",
            "static": {
                "max_chunk_size_tokens": CHUNK_MAX_TOKENS,
                "chunk_overlap_tokens": CHUNK_OVERLAP_TOKENS,
            },
        },
    )
    return vsf.id


def detach_and_delete(
    client: OpenAI,
    vector_store_id: str,
    vector_store_file_id: str,
    openai_file_id: str,
) -> None:
    client.beta.vector_stores.files.delete(
        vector_store_id=vector_store_id,
        file_id=vector_store_file_id,
    )
    client.files.delete(openai_file_id)
