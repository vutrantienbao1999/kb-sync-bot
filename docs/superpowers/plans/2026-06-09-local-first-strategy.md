# OptiBot Mini-Clone — Local-First Development Strategy

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reorder the kb-sync-bot build so ~70% of functionality is implemented, tested, and Docker-validated locally with zero paid services, then swap in OpenAI and DigitalOcean behind stable interfaces with minimal code changes.

**Architecture:** Introduce two seams — `StateStore` (manifest/last-run persistence) and `KnowledgeBaseProvider` (file upload + vector store + assistant) — each selected by env var at runtime. Local implementations (`LocalStateStore`, `LocalProvider`) let the entire pipeline + delta logic run end-to-end offline against a recorded Zendesk fixture. Production implementations (`SpacesStateStore`, `OpenAIProvider`) are drop-in swaps.

**Tech Stack:** Python 3.12, requests, beautifulsoup4, markdownify, boto3 (Spaces only), openai (OpenAI only), pytest, Docker.

---

## 1. Constraint Summary

| Constraint | Impact |
|---|---|
| No OpenAI billing yet | Cannot upload files, build real vector store, create assistant, or run retrieval/citation screenshot. |
| No DigitalOcean credentials yet | Cannot persist manifest to Spaces, publish `last_run.json` URL, or run the droplet cron job. |
| Solo dev, ~10h | Must front-load all unblocked work; treat paid services as a final swap, not a prerequisite. |

**Principle:** External dependencies are injected, never imported by `pipeline.py`. The orchestration logic (delta classification, idempotency, summary) is the highest-value deliverable and is 100% testable locally.

---

## 2. Updated Architecture Diagram

```
                       ┌─────────────────────────────────────────┐
                       │              pipeline.run()               │
                       │  fetch → diff → sync → persist → summary  │
                       └───────┬───────────────┬───────────────┬───┘
                               │               │               │
                ┌──────────────▼──┐   ┌─────────▼────────┐  ┌───▼──────────────┐
                │ ArticleSource    │   │ KnowledgeBase    │  │ StateStore       │
                │ (interface)      │   │ Provider (iface) │  │ (interface)      │
                └───┬─────────┬────┘   └──────┬──────┬────┘  └────┬────────┬────┘
                    │         │               │      │            │        │
        ┌───────────▼──┐ ┌────▼────────┐ ┌────▼──┐ ┌─▼────────┐ ┌▼──────┐ ┌▼──────────┐
        │ Fixture      │ │ Zendesk     │ │ Local │ │ OpenAI   │ │ Local │ │ Spaces    │
        │ Source       │ │ Source      │ │Provider│ │Provider  │ │ Store │ │ Store     │
        │ (recorded    │ │ (live HTTP, │ │(disk + │ │(files,   │ │(./data│ │ (boto3,   │
        │  JSON)       │ │  free read) │ │ fake   │ │ vector   │ │ /state│ │  DO       │
        │              │ │             │ │  ids)  │ │ store,   │ │ json) │ │  Spaces)  │
        │              │ │             │ │        │ │ assistant│ │       │ │           │
        └──────────────┘ └─────────────┘ └────────┘ └──────────┘ └───────┘ └───────────┘
         LOCAL-ONLY        LOCAL-ONLY      LOCAL     OPENAI-DEP    LOCAL    DO-DEPENDENT
                                          -ONLY                   -ONLY

   Backend selected at runtime:
     ARTICLE_SOURCE = fixture | zendesk      (default: fixture)
     PROVIDER       = local   | openai       (default: local)
     STORAGE_BACKEND= local   | spaces       (default: local)
```

Data flow unchanged from the original README; only the **edges** become pluggable.

---

## 3. Dependency Classification

### Local-only (no external account)
- `markdown_converter.py` — HTML → Markdown (already done, 6 tests pass).
- `pipeline.py` orchestration + delta classification (NEW/UPDATED/SKIPPED/DELETED).
- `LocalStateStore` — manifest + last_run on filesystem.
- `LocalProvider` — fake file upload / attach / detach / assistant, recorded to disk.
- `FixtureArticleSource` — recorded Zendesk JSON, deterministic.
- Docker build + local run validation.
- All unit + integration tests, idempotency proof.

### OpenAI-dependent (needs billing)
- `OpenAIProvider`: real `files.create`, `vector_stores.files.create` with static chunking, `assistants.create/update`.
- Real chunk counts (our log value stays an estimate either way).
- `file_search` retrieval + citation screenshot (the take-home proof image).

### DigitalOcean-dependent (needs account)
- `SpacesStateStore`: boto3 manifest/last_run persistence surviving container restarts.
- Public `last_run.json` URL.
- Droplet + crontab daily 03:00 job, `deploy/README.md` provisioning.

---

## 4. Interface Abstractions

### 4.1 StateStore

```python
# src/storage/base.py
from abc import ABC, abstractmethod


class StateStore(ABC):
    @abstractmethod
    def load_manifest(self) -> dict: ...

    @abstractmethod
    def save_manifest(self, manifest: dict) -> None: ...

    @abstractmethod
    def save_last_run(self, data: dict) -> None: ...
```

```python
# src/storage/local.py
import json
from pathlib import Path

from src.storage.base import StateStore


class LocalStateStore(StateStore):
    def __init__(self, root: str = "data/state") -> None:
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)

    def load_manifest(self) -> dict:
        path = self._root / "manifest.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text())

    def save_manifest(self, manifest: dict) -> None:
        (self._root / "manifest.json").write_text(json.dumps(manifest, indent=2))

    def save_last_run(self, data: dict) -> None:
        (self._root / "last_run.json").write_text(json.dumps(data, indent=2))
```

`SpacesStateStore` = current `state_store.py` boto3 body moved behind the same three methods (no `ACL="public-read"` — already removed).

### 4.2 KnowledgeBaseProvider

```python
# src/providers/base.py
from abc import ABC, abstractmethod


class KnowledgeBaseProvider(ABC):
    @abstractmethod
    def ensure_vector_store(self) -> str: ...

    @abstractmethod
    def upload_and_attach(self, filename: str, content: str) -> tuple[str, str]:
        """Return (openai_file_id, vector_store_file_id)."""

    @abstractmethod
    def detach_and_delete(self, vector_store_file_id: str, file_id: str) -> None: ...

    @abstractmethod
    def ensure_assistant(self, vector_store_id: str) -> str: ...
```

`LocalProvider` writes each `content` to `data/markdown/<filename>`, returns synthetic ids (`f"local-file-{uuid4().hex}"`), tracks attach/detach in a `data/state/provider_registry.json` so delete/orphan behaviour is observable offline. `OpenAIProvider` wraps the existing `openai_uploader.py` + `assistant.py`.

### 4.3 ArticleSource (free, but abstracted for deterministic tests)

```python
# src/source/base.py
from abc import ABC, abstractmethod


class ArticleSource(ABC):
    @abstractmethod
    def fetch_all_articles(self) -> list[dict]: ...
```

`FixtureArticleSource` reads `tests/fixtures/zendesk_articles.json`. `ZendeskArticleSource` = current `zendesk_client.py` (now Basic-Auth'd).

### 4.4 Factory

```python
# src/factory.py
import src.config as cfg
from src.providers.local import LocalProvider
from src.source.fixture import FixtureArticleSource
from src.storage.local import LocalStateStore


def get_state_store():
    if cfg.STORAGE_BACKEND == "spaces":
        from src.storage.spaces import SpacesStateStore
        return SpacesStateStore()
    return LocalStateStore()


def get_provider():
    if cfg.PROVIDER == "openai":
        from src.providers.openai_provider import OpenAIProvider
        return OpenAIProvider()
    return LocalProvider()


def get_source():
    if cfg.ARTICLE_SOURCE == "zendesk":
        from src.source.zendesk import ZendeskArticleSource
        return ZendeskArticleSource()
    return FixtureArticleSource()
```

Lazy imports keep boto3/openai out of the local path entirely — local runs need neither library installed.

---

## 5. Phase Breakdown

### Phase 0 — Seam Extraction (Local-only)
- **Objective:** Refactor existing concrete modules behind the three interfaces with no behaviour change.
- **Deliverables:** `src/storage/{base,local,spaces}.py`, `src/providers/{base,local,openai_provider}.py`, `src/source/{base,fixture,zendesk}.py`, `src/factory.py`; `config.py` gains `STORAGE_BACKEND`, `PROVIDER`, `ARTICLE_SOURCE` (default `local`/`local`/`fixture`); OpenAI/Spaces env vars become required only when their backend is selected (lazy validation).
- **Acceptance Criteria:** existing 6 tests still pass; `pipeline.run()` imports only interfaces + factory, no `boto3`/`openai` import at module top level; `import src.pipeline` succeeds with no env vars set.
- **Dependencies:** none.

### Phase 1 — Local End-to-End Pipeline (Local-only)
- **Objective:** Run the full fetch→diff→sync→persist→summary loop against fixture data + local backends.
- **Deliverables:** `tests/fixtures/zendesk_articles.json` (≥5 articles, varied), `LocalProvider` + `LocalStateStore` wired through `pipeline.run()`, summary line printed.
- **Acceptance Criteria:** `PROVIDER=local STORAGE_BACKEND=local ARTICLE_SOURCE=fixture python main.py` prints `added=N updated=0 skipped=0 deleted=0 ...`, exits 0, and writes `data/state/manifest.json` + `data/markdown/*.md`.
- **Dependencies:** Phase 0.

### Phase 2 — Delta Logic + Idempotency Tests (Local-only)
- **Objective:** Prove the four delta states and idempotency without any paid service.
- **Deliverables:** integration tests driving `pipeline.run()` twice and mutating the fixture between runs.
- **Acceptance Criteria:** test asserts run #1 = `added=N`; run #2 (same data) = `added=0 updated=0 skipped=N deleted=0`; editing one article body → `updated=1`; removing one → `deleted=1`; `content_hash` change detection verified; `LocalProvider` registry shows the orphaned file was detached+deleted.
- **Dependencies:** Phase 1.

### Phase 3 — Docker Validation (Local-only)
- **Objective:** Satisfy the grader's `docker run … exit 0` contract entirely offline.
- **Deliverables:** Dockerfile confirmed; `data/` volume mount documented; local compose/run snippet in README.
- **Acceptance Criteria:** `docker build -t kb-sync-bot . && docker run --rm -e PROVIDER=local -e STORAGE_BACKEND=local -e ARTICLE_SOURCE=fixture -v $(pwd)/data:/app/data kb-sync-bot` prints the summary and exits 0.
- **Dependencies:** Phase 1 (Phase 2 recommended).

### Phase 4 — OpenAI Integration (OpenAI-dependent ⚠ billing)
- **Objective:** Swap `PROVIDER=openai`; produce real vector store, assistant, and citation screenshot.
- **Deliverables:** verified `OpenAIProvider`, `docs/screenshot-youtube.png`, populated `VECTOR_STORE_ID`/`ASSISTANT_ID`.
- **Acceptance Criteria:** `PROVIDER=openai ARTICLE_SOURCE=zendesk python main.py` syncs real articles; OptiBot answers "How do I add a YouTube video?" citing an Article URL; second run idempotent.
- **Dependencies:** Phase 1–3 green; OpenAI billing active.

### Phase 5 — DigitalOcean Deployment (DO-dependent ⚠ account)
- **Objective:** Swap `STORAGE_BACKEND=spaces`; run as daily cron on a droplet.
- **Deliverables:** verified `SpacesStateStore`, droplet + crontab, `deploy/README.md` provisioning steps, last_run artefact location.
- **Acceptance Criteria:** manifest persists across two container runs via Spaces; daily cron logs a successful run; container still exits 0.
- **Dependencies:** Phase 4 green; DO account + Spaces keys.

---

## 6. Local Development Workflow

```bash
# one-time
pip install -r requirements-dev.txt      # requests, bs4, markdownify, pytest (no boto3/openai needed)
cp .env.sample .env                       # local defaults need no secrets

# inner loop
pytest tests/ -q                          # unit + integration, <1s
PROVIDER=local STORAGE_BACKEND=local ARTICLE_SOURCE=fixture python main.py
cat data/state/manifest.json             # inspect delta result
ls data/markdown/                        # inspect generated docs

# docker gate (still offline)
docker build -t kb-sync-bot .
docker run --rm -e PROVIDER=local -e STORAGE_BACKEND=local -e ARTICLE_SOURCE=fixture \
  -v $(pwd)/data:/app/data kb-sync-bot
```

Split `requirements.txt` → `requirements-dev.txt` (local) + extras for `boto3`/`openai`, so local devs install neither paid SDK. (Or keep one file; lazy imports mean unused SDKs never load.)

---

## 7. Migration Path: Local → OpenAI → DigitalOcean

| Step | Change | Code touched |
|---|---|---|
| Local baseline | defaults | none |
| → OpenAI | set `PROVIDER=openai`, add `OPENAI_API_KEY`, run with `ARTICLE_SOURCE=zendesk` | none (factory swap) |
| → Spaces | set `STORAGE_BACKEND=spaces`, add 4 `SPACES_*` vars | none (factory swap) |
| → Deploy | provision droplet + cron | infra only, `deploy/README.md` |

Migration is **env-var only**. The single code requirement is that `OpenAIProvider`/`SpacesStateStore` honour the same interface signatures defined in Phase 0 — enforced by shared interface tests run against both implementations.

---

## 8. Features That Cannot Be Validated Locally

**Requires OpenAI billing:**
- Real file upload to OpenAI + actual vector store embedding.
- `file_search` retrieval quality + citation behaviour.
- The OptiBot answer screenshot (take-home proof artefact).
- True chunk count (our logged value is an estimate by design — not a gap).

**Requires DigitalOcean account:**
- Cross-restart manifest durability in the cloud.
- Public `last_run.json` URL.
- Droplet cron daily job execution + logs.
- `deploy/README.md` provisioning steps end-to-end.

Everything else — delta correctness, idempotency, markdown conversion, summary output, exit code, Docker contract — is fully validated in Phases 0–3.

---

## 9. Recommended Execution Order (~10h solo)

| Order | Phase | Est. | Cumulative | Paid? |
|---|---|---|---|---|
| 1 | Phase 0 — seams | 1.5h | 1.5h | no |
| 2 | Phase 1 — local E2E | 2.5h | 4.0h | no |
| 3 | Phase 2 — delta/idempotency tests | 2.0h | 6.0h | no |
| 4 | Phase 3 — Docker offline | 1.0h | 7.0h | no |
| — | **Local milestone: ~70% done, demoable, grader Docker contract met** | | | |
| 5 | Phase 4 — OpenAI swap + screenshot | 2.0h | 9.0h | OpenAI |
| 6 | Phase 5 — DO deploy | 1.5h | 10.5h | DO |

If time runs out, Phases 0–3 alone are a coherent, testable, Docker-validated submission. Phases 4–5 are unblocked instantly the moment credentials arrive — no rework.

---

## 10. Risk Assessment & Mitigation

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Local/prod interface drift (works local, breaks on OpenAI) | Med | High | Shared interface contract tests run against both impls; signatures locked in Phase 0. |
| Fixture diverges from real Zendesk shape | Med | Med | Record fixture from one real (free) `articles.json` read; keep `next_page=null` + `edited_at`/`slug` fields. |
| Pipeline still couples to concretes after refactor | Med | High | Phase 0 acceptance: `import src.pipeline` with zero env vars must succeed (proves no top-level boto3/openai). |
| OpenAI billing never arrives in time | Low | High | Phases 0–3 ship a complete local submission independent of OpenAI. |
| `pipeline.py:78` division-by-zero if `CHUNK_MAX==CHUNK_OVERLAP` or empty KB | Low | Med | Guard chunk estimate (`max(denominator,1)` and `0 chars → 0 chunks`) during Phase 1. |
| `LocalProvider` masks real OpenAI errors (false confidence) | Med | Med | LocalProvider models failure paths (missing id → raise) so orphan/detach handling is exercised. |
| Docker volume not mounted → state lost between runs | Low | Low | Document `-v $(pwd)/data:/app/data`; idempotency test catches missing persistence. |
| Secrets leak via committed `.env`/state | Low | High | `.env` + `data/` gitignored; ACL public-read already removed from last_run. |

---

## 11. Self-Review

- **Spec coverage:** reordering (§5,§9), 3-way separation (§3), local replacements (§4.1 LocalStateStore, §6 Docker-local), per-phase Obj/Deliv/AC/Deps (§5), blocked-feature list (§8), 3 abstractions (§4), compatibility/min-change migration (§7), 10h order (§9), arch diagram (§2), workflow (§6), migration (§7), risk (§10) — all present.
- **Placeholder scan:** interface bodies are concrete; no TBD/"handle errors" left abstract (LocalStateStore/LocalProvider/factory shown in full).
- **Type consistency:** `upload_and_attach → (file_id, vs_file_id)` and `detach_and_delete(vs_file_id, file_id)` ordering consistent across §4.2 and pipeline usage; `load_manifest/save_manifest/save_last_run` names match existing `state_store.py`.
