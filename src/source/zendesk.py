from src.source.base import ArticleSource


class ZendeskArticleSource(ArticleSource):
    def fetch_all_articles(self) -> list:
        from src.zendesk_client import fetch_all_articles
        return fetch_all_articles()
