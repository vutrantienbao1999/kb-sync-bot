from abc import ABC, abstractmethod


class ArticleSource(ABC):
    @abstractmethod
    def fetch_all_articles(self) -> list: ...
