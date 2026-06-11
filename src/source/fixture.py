import json
import os

from src.source.base import ArticleSource

_DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "fixtures", "zendesk_articles.json")


class FixtureArticleSource(ArticleSource):
    def __init__(self, path=None):
        self._path = path or os.path.abspath(_DEFAULT_PATH)

    def fetch_all_articles(self) -> list:
        with open(self._path) as f:
            data = json.load(f)
        return data["articles"]
