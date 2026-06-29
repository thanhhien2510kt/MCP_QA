from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.onedrive_service import OneDriveService


@lru_cache(maxsize=1)
def _onedrive() -> OneDriveService:
    return OneDriveService()


def register_onedrive_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def search_srs_documents(
        keyword: str, folder_path: str = "", limit: int = 5
    ) -> str:
        """
        Search SRS documents (.docx, .xlsx) in OneDrive for Business by keyword.

        Args:
            keyword: Search term (e.g. "fund switching registration", "investor portal")
            folder_path: OneDrive folder path to search in
                         (e.g. "Projects/MEI Phase 2B/SRS").
                         Leave empty to search the entire drive.
            limit: Maximum number of results to return (default: 5, max: 10)
        """
        limit = min(max(1, limit), 10)
        try:
            results = _onedrive().search_documents(
                keyword, folder_path=folder_path, limit=limit
            )
        except Exception as exc:
            return f"OneDrive search failed: {exc}"

        if not results:
            return f"No SRS documents found for keyword: **{keyword}**"

        folder_label = folder_path or "(entire drive)"
        lines = [
            "# OneDrive SRS Search Results",
            f"**Keyword:** {keyword}  |  **Folder:** {folder_label}  |  **Results:** {len(results)}",
            "",
        ]
        for i, doc in enumerate(results, 1):
            lines.append(f"## {i}. {doc['title']}")
            if doc["url"]:
                lines.append(f"**URL:** {doc['url']}")
            lines.append("")
            content = doc["content"].strip()
            if content:
                excerpt = content[:8000]
                if len(content) > 8000:
                    excerpt += "\n\n_[Content truncated — document has more content]_"
                lines.append(excerpt)
            else:
                lines.append("_No content available._")
            lines.append("")

        return "\n".join(lines)
