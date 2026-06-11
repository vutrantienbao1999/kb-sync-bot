import math
from datetime import datetime, timezone

import src.config as cfg
from src.markdown_converter import content_hash, html_to_markdown


def run(provider=None, source=None, store=None) -> dict:
    from src.factory import get_provider, get_source, get_state_store

    if provider is None:
        provider = get_provider()
    if source is None:
        source = get_source()
    if store is None:
        store = get_state_store()

    provider.ensure_vector_store()
    provider.ensure_assistant()

    articles = source.fetch_all_articles()
    article_ids = {str(a["id"]) for a in articles}
    manifest = store.load_manifest()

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
            ref = provider.upsert(aid, filename, md, article["html_url"])
            manifest[aid] = {
                "slug": slug,
                "content_hash": chash,
                "edited_at": article.get("edited_at", ""),
                "ref": ref,
            }
            added += 1
        elif manifest[aid]["content_hash"] != chash:
            old_ref = manifest[aid].get("ref", {})
            provider.delete(old_ref)
            ref = provider.upsert(aid, filename, md, article["html_url"])
            manifest[aid].update(
                slug=slug,
                content_hash=chash,
                edited_at=article.get("edited_at", ""),
                ref=ref,
            )
            updated += 1
        else:
            skipped += 1

    for aid in list(manifest.keys()):
        if aid not in article_ids:
            old_ref = manifest[aid].get("ref", {})
            provider.delete(old_ref)
            del manifest[aid]
            deleted += 1

    store.save_manifest(manifest)

    total_files = len(manifest)
    token_estimate = total_chars // 4
    chunk_estimate = math.ceil(token_estimate / cfg.CHUNK_MAX_CHARS) if token_estimate > 0 else 0

    last_run = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "added": added,
        "updated": updated,
        "skipped": skipped,
        "deleted": deleted,
        "files": total_files,
        "chunks_estimate": chunk_estimate,
    }
    store.save_last_run(last_run)

    print(f"added={added} updated={updated} skipped={skipped} deleted={deleted} files={total_files} chunks≈{chunk_estimate}")
    return last_run
