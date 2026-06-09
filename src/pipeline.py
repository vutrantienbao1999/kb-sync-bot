import math
from datetime import datetime, timezone

import src.config as cfg
from src.assistant import ensure_assistant
from src.markdown_converter import content_hash, html_to_markdown
from src.openai_uploader import attach_to_vector_store, detach_and_delete, get_client, upload_file
from src.state_store import load_manifest, save_last_run, save_manifest
from src.zendesk_client import fetch_all_articles


def run() -> None:
    client = get_client()

    vector_store_id = cfg.VECTOR_STORE_ID
    if not vector_store_id:
        vs = client.beta.vector_stores.create(name="OptiBot KB")
        vector_store_id = vs.id
        print(f"[IMPORTANT] Created Vector Store — set VECTOR_STORE_ID={vector_store_id} in .env")

    articles = fetch_all_articles()
    article_ids = {str(a["id"]) for a in articles}
    manifest = load_manifest()

    added = updated = skipped = deleted = 0
    total_chars = 0

    for article in articles:
        aid = str(article["id"])
        md = html_to_markdown(article.get("body") or "", article["html_url"])
        chash = content_hash(md)
        slug = article.get("slug") or article["html_url"].rsplit("/", 1)[-1]
        filename = f"{aid}-{slug}.md"
        total_chars += len(md)

        if aid not in manifest:
            file_id = upload_file(client, filename, md)
            vs_file_id = attach_to_vector_store(client, vector_store_id, file_id)
            manifest[aid] = {
                "slug": slug,
                "content_hash": chash,
                "edited_at": article.get("edited_at", ""),
                "openai_file_id": file_id,
                "vector_store_file_id": vs_file_id,
            }
            added += 1
        elif manifest[aid]["content_hash"] != chash:
            old = manifest[aid]
            detach_and_delete(client, vector_store_id, old["vector_store_file_id"], old["openai_file_id"])
            file_id = upload_file(client, filename, md)
            vs_file_id = attach_to_vector_store(client, vector_store_id, file_id)
            manifest[aid].update(
                slug=slug,
                content_hash=chash,
                edited_at=article.get("edited_at", ""),
                openai_file_id=file_id,
                vector_store_file_id=vs_file_id,
            )
            updated += 1
        else:
            skipped += 1

    for aid in list(manifest.keys()):
        if aid not in article_ids:
            old = manifest[aid]
            detach_and_delete(client, vector_store_id, old["vector_store_file_id"], old["openai_file_id"])
            del manifest[aid]
            deleted += 1

    assistant_id = ensure_assistant(client, vector_store_id)
    if not cfg.ASSISTANT_ID:
        print(f"[IMPORTANT] Created Assistant — set ASSISTANT_ID={assistant_id} in .env")

    save_manifest(manifest)

    total_files = len(manifest)
    token_estimate = total_chars // 4
    chunk_estimate = math.ceil(token_estimate / (cfg.CHUNK_MAX_TOKENS - cfg.CHUNK_OVERLAP_TOKENS))

    last_run = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "added": added,
        "updated": updated,
        "skipped": skipped,
        "deleted": deleted,
        "files": total_files,
        "chunks_estimate": chunk_estimate,
        "vector_store_id": vector_store_id,
        "assistant_id": assistant_id,
    }
    save_last_run(last_run)

    print(f"added={added} updated={updated} skipped={skipped} deleted={deleted} files={total_files} chunks≈{chunk_estimate}")
