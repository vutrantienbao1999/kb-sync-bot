# kb-sync-bot

Dockerized daily pipeline that scrapes a Zendesk Help Center, converts articles to Markdown, and syncs only the delta to an OpenAI Vector Store backing an OptiBot Assistant. Runs once and exits 0.

---

## Setup

```bash
git clone <repo-url>
cd kb-sync-bot
pip install -r requirements.txt
cp .env.sample .env
# fill in .env with your keys
```

Required env vars (see `.env.sample`):

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key |
| `ZENDESK_SUBDOMAIN` | e.g. `support.optisigns.com` |
| `ZENDESK_EMAIL` | Zendesk agent email (for API auth) |
| `ZENDESK_API_TOKEN` | Zendesk API token |
| `VECTOR_STORE_ID` | OpenAI Vector Store ID (created on first run if blank) |
| `ASSISTANT_ID` | OpenAI Assistant ID (created on first run if blank) |
| `SPACES_BUCKET` | DigitalOcean Spaces bucket name |
| `SPACES_REGION` | e.g. `nyc3` |
| `SPACES_ACCESS_KEY` | DO Spaces access key |
| `SPACES_SECRET_KEY` | DO Spaces secret key |

---

## Run locally

```bash
python main.py
```

Or with Docker:

```bash
docker build -t kb-sync-bot .
docker run --env-file .env kb-sync-bot
```

Grader contract:

```bash
docker run -e OPENAI_API_KEY=... -e ZENDESK_SUBDOMAIN=... ... kb-sync-bot
```

Container runs once, prints summary, exits 0.

---

## Local-first testing (zero cost)

Run the full pipeline locally against a Chroma vector DB and a 9router OpenAI-compatible proxy — no Zendesk credentials required.

**Prerequisites:** 9router running at `http://localhost:20128/v1` with model `cx/gpt-5.4-mini` available.

### Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run unit tests (zero env vars needed)
pytest -v

# 3. Run the sync pipeline locally
PROVIDER=local ARTICLE_SOURCE=fixture STORAGE_BACKEND=local \
OPENAI_BASE_URL=http://localhost:20128/v1 OPENAI_API_KEY=sk-local \
CHAT_MODEL=cx/gpt-5.4-mini CHROMA_PATH=data/chroma python main.py
# Output: added=5 updated=0 skipped=0 deleted=0

# 4. Ask a question with citation
PROVIDER=local OPENAI_BASE_URL=http://localhost:20128/v1 OPENAI_API_KEY=sk-local \
CHAT_MODEL=cx/gpt-5.4-mini CHROMA_PATH=data/chroma python -m src.ask "How do I add a YouTube video?"
```

### Backend selection

| Variable | Local (default) | Production |
|---|---|---|
| `PROVIDER` | `local` | `openai` |
| `ARTICLE_SOURCE` | `fixture` | `zendesk` |
| `STORAGE_BACKEND` | `local` | `spaces` |
| `OPENAI_BASE_URL` | `http://localhost:20128/v1` | _(empty — real OpenAI)_ |
| `CHAT_MODEL` | `cx/gpt-5.4-mini` | `gpt-4o` |

**Swap to production = env-var change only, no code change.**

---

## Architecture

```
Zendesk Help Center API
        │
        ▼
zendesk_client.py   ← paginated fetch, all articles
        │
        ▼
markdown_converter.py  ← BeautifulSoup strip nav/script/ads
                          markdownify → clean .md
                          append "Article URL: <html_url>"
        │
        ▼
state_store.py     ← load manifest.json from DO Spaces
                      sha256 content hash per article
                      classify: NEW / UPDATED / SKIPPED
        │
        ▼
openai_uploader.py ← upload file (API only, no UI)
                      attach to Vector Store with static chunking
                      detach+delete stale file on UPDATE
        │
        ▼
assistant.py       ← create/update OptiBot Assistant (idempotent)
        │
        ▼
state_store.py     ← save manifest.json + last_run.json → DO Spaces
        │
        ▼
stdout: added=X updated=Y skipped=Z files=N chunks≈M
exit 0
```

---

## Chunking strategy

Static chunking: `max_chunk_size_tokens=800`, `chunk_overlap_tokens=400`.

**Why:** Support docs are short and self-contained. High overlap (50%) ensures retrieval hits context around term boundaries — critical for how-to steps that span chunk edges. OpenAI handles embedding; we provide stable chunk boundaries. Chunk count in logs is an estimate (`ceil(tokens / (800 - 400))`).

---

## Delta logic

On each run, `state_store` downloads `manifest.json` from DO Spaces. Manifest maps `article_id → {slug, content_hash, edited_at, openai_file_id, vector_store_file_id}`.

- **NEW:** id absent from manifest → upload + attach + record.
- **UPDATED:** `sha256(markdown)` differs from stored hash → detach+delete old Vector Store file → upload new → attach → update record.
- **SKIPPED:** hash matches → no-op.
- **DELETED:** id in manifest but absent from Zendesk fetch → detach+delete + remove from manifest.

Second consecutive run on same data → `added=0 updated=0` (idempotent).

---

## Daily job on DigitalOcean

See `deploy/README.md` for full provisioning steps.

Crontab (runs daily at 03:00):

```
0 3 * * * docker run --rm --env-file /opt/kb-sync-bot/.env kb-sync-bot >> /var/log/kb-sync-bot/run-$(date +\%F).log 2>&1
```

Last run artefact: `last_run.json` in DO Spaces (public read URL in `deploy/README.md`).

---

## Screenshot

OptiBot answering "How do I add a YouTube video?" with cited Article URLs:

![OptiBot screenshot](docs/screenshot-youtube.png)

---

## Project structure

```
src/
  config.py              env + constants
  zendesk_client.py      Zendesk Help Center API fetch (paginated)
  markdown_converter.py  HTML → clean Markdown
  state_store.py         manifest load/save (DO Spaces), sha256
  openai_uploader.py     file upload, vector store attach/detach
  assistant.py           OptiBot Assistant create/update
  pipeline.py            orchestration: fetch → diff → upload → log
main.py                  entrypoint (exits 0)
Dockerfile
.env.sample
tests/
deploy/
data/markdown/           generated article files (gitignored)
docs/                    screenshots
```

---

## Security

- No secrets in code — env only.
- `.env` is gitignored; `.env.sample` shipped with placeholder values.
- Verify: `git log --all --full-history -- .env` should return nothing.
