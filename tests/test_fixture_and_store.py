import json
import pytest

from src.source.fixture import FixtureArticleSource
from src.storage.local import LocalStateStore


def test_fixture_source_returns_5_articles():
    source = FixtureArticleSource()
    articles = source.fetch_all_articles()
    assert len(articles) == 5
    ids = {a["id"] for a in articles}
    assert ids == {101, 102, 103, 104, 105}
    assert articles[0]["slug"] == "101-add-youtube-video"


def test_local_state_store_roundtrip(tmp_path):
    store = LocalStateStore(root=str(tmp_path))

    assert store.load_manifest() == {}

    manifest = {"101": {"slug": "youtube", "content_hash": "abc123", "ref": {"chunk_ids": ["101__chunk0"]}}}
    store.save_manifest(manifest)
    loaded = store.load_manifest()
    assert loaded == manifest

    last_run = {"added": 1, "updated": 0, "skipped": 0, "deleted": 0}
    store.save_last_run(last_run)
    last_run_path = tmp_path / "last_run.json"
    assert last_run_path.exists()
    assert json.loads(last_run_path.read_text()) == last_run
