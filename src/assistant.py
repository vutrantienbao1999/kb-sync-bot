from openai import OpenAI

from src.config import ASSISTANT_ID

_NAME = "OptiBot"
_INSTRUCTIONS = (
    "You are OptiBot, the customer-support bot for OptiSigns.com.\n\n"
    "• Tone: helpful, factual, concise.\n\n"
    "• Only answer using the uploaded docs.\n\n"
    "• Max 5 bullet points; else link to the doc.\n\n"
    "• Cite up to 3 \"Article URL:\" lines per reply."
)
_MODEL = "gpt-4o"


def ensure_assistant(client: OpenAI, vector_store_id: str) -> str:
    tool_resources = {"file_search": {"vector_store_ids": [vector_store_id]}}
    if ASSISTANT_ID:
        client.beta.assistants.update(
            ASSISTANT_ID,
            instructions=_INSTRUCTIONS,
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
