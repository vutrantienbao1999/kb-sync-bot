import src.config as cfg


def chunk_text(text: str, max_chars: int = None, overlap_chars: int = None) -> list[str]:
    if max_chars is None:
        max_chars = cfg.CHUNK_MAX_CHARS
    if overlap_chars is None:
        overlap_chars = cfg.CHUNK_OVERLAP_CHARS

    if overlap_chars >= max_chars:
        raise ValueError(f"overlap_chars ({overlap_chars}) must be < max_chars ({max_chars})")

    if not text:
        return []

    step = max_chars - overlap_chars
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + max_chars])
        start += step
    return chunks
