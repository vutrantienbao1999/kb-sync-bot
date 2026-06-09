import requests

import src.config as cfg


def fetch_all_articles() -> list[dict]:
    subdomain = cfg.require("ZENDESK_SUBDOMAIN")
    email = cfg.require("ZENDESK_EMAIL")
    token = cfg.require("ZENDESK_API_TOKEN")

    articles = []
    url = f"https://{subdomain}/api/v2/help_center/articles.json"
    params: dict = {"per_page": 100}
    auth = (f"{email}/token", token)
    while url:
        resp = requests.get(url, params=params, auth=auth, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        articles.extend(data.get("articles", []))
        url = data.get("next_page")
        params = {}
    return articles
