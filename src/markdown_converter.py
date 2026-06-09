import hashlib

import markdownify
from bs4 import BeautifulSoup

_STRIP_TAGS = ["nav", "script", "style", "footer", "header", "aside"]


def html_to_markdown(html: str, article_url: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup.find_all(_STRIP_TAGS):
        tag.decompose()
    md = markdownify.markdownify(str(soup), heading_style="ATX").strip()
    return f"{md}\n\nArticle URL: {article_url}"


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()
