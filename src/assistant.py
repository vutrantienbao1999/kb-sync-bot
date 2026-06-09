from openai import OpenAI

from src.config import ASSISTANT_ID

_NAME = "OptiBot"
_INSTRUCTIONS = (
    "You are OptiBot, an expert assistant for OptiSigns digital signage software. "
    "Answer questions using the knowledge base. Always cite the Article URL from the source document."
)
_MODEL = "gpt-4o"


def ensure_assistant(client: OpenAI, vector_store_id: str) -> str:
    tool_resources = {"file_search": {"vector_store_ids": [vector_store_id]}}
    if ASSISTANT_ID:
        client.beta.assistants.update(
            ASSISTANT_ID,
            tool_resources=tool_resources,
        )
        return ASSISTANT_ID
    assistant = client.beta.assistants.create(
        name=_NAME,
        instructions=_INSTRUCTIONS,
        model=_MODEL,
        tools=[{"type": "file_search"}],
        tool_resources=tool_resources,
    )
    return assistant.id
