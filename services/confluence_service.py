from __future__ import annotations

import os
import re
from typing import List, Dict

from atlassian import Confluence
from dotenv import load_dotenv

load_dotenv()


class ConfluenceService:
    def __init__(self) -> None:
        url = os.getenv("CONFLUENCE_URL", "").rstrip("/")
        email = os.getenv("CONFLUENCE_EMAIL", "")
        token = os.getenv("CONFLUENCE_API_TOKEN", "")

        if not all([url, email, token]):
            raise EnvironmentError(
                "Missing Confluence credentials. Ensure CONFLUENCE_URL, CONFLUENCE_EMAIL, "
                "and CONFLUENCE_API_TOKEN are set in your .env file."
            )

        self.client = Confluence(
            url=url,
            username=email,
            password=token,
            cloud=False,
        )
        self._base_url = url

    def search(self, keyword: str, limit: int = 5) -> List[Dict[str, str]]:
        results: List[Dict[str, str]] = []
        try:
            cql = (
                f'text ~ "{keyword}" AND type = "page" '
                f"ORDER BY lastmodified DESC"
            )
            raw = self.client.cql(cql, limit=limit, expand="body.storage")

            for item in raw.get("results", []):
                content_obj = item.get("content", {})
                page_id = content_obj.get("id", "")
                title = content_obj.get("title", "Untitled")

                body = (
                    content_obj.get("body", {})
                    .get("storage", {})
                    .get("value", "")
                )
                text = self._strip_html(body) if body else self._fetch_page_text(page_id)

                space_key = (
                    item.get("resultGlobalContainer", {})
                    .get("title", "")
                )
                url = f"{self._base_url}/wiki/spaces/{space_key}/pages/{page_id}"

                results.append({
                    "title": title,
                    "url": url,
                    "content": text[:15000],
                })
        except Exception as exc:
            results.append({
                "title": "Search Error",
                "url": "",
                "content": f"Could not search Confluence: {exc}",
            })
        return results

    def _fetch_page_text(self, page_id: str) -> str:
        if not page_id:
            return ""
        try:
            page = self.client.get_page_by_id(page_id, expand="body.storage")
            html = page.get("body", {}).get("storage", {}).get("value", "")
            return self._strip_html(html)
        except Exception as exc:
            return f"Could not fetch page {page_id}: {exc}"

    def _strip_html(self, html: str) -> str:
        no_tags = re.sub(r"<[^>]+>", " ", html)
        no_entities = re.sub(r"&[a-zA-Z]+;", " ", no_tags)
        collapsed = re.sub(r"\s+", " ", no_entities)
        return collapsed.strip()
