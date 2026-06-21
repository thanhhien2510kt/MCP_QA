from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.confluence_service import ConfluenceService


@lru_cache(maxsize=1)
def _confluence() -> ConfluenceService:
    return ConfluenceService()


def register_confluence_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def search_confluence(keyword: str, limit: int = 5) -> str:
        """
        Search Confluence pages by keyword and return matching page titles,
        URLs, and content excerpts.

        Args:
            keyword: Search term (e.g. "login", "payment flow", "BRD authentication")
            limit: Maximum number of results to return (default: 5, max: 10)
        """
        limit = min(max(1, limit), 10)

        try:
            results = _confluence().search(keyword, limit=limit)
        except Exception as exc:
            return f"Confluence search failed: {exc}"

        if not results:
            return f"No Confluence pages found for keyword: **{keyword}**"

        lines = [
            f"# Confluence Search Results",
            f"**Keyword:** {keyword}  |  **Results:** {len(results)}",
            "",
        ]

        for i, page in enumerate(results, 1):
            lines.append(f"## {i}. {page['title']}")
            if page["url"]:
                lines.append(f"**URL:** {page['url']}")
            lines.append("")
            content = page["content"].strip()
            if content:
                excerpt = content[:8000]
                if len(content) > 8000:
                    excerpt += "\n\n_[Content truncated — page has more content]_"
                lines.append(excerpt)
            else:
                lines.append("_No content available._")
            lines.append("")

        return "\n".join(lines)
