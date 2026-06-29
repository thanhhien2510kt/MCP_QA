from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.gdrive_service import GDriveService


@lru_cache(maxsize=1)
def _gdrive() -> GDriveService:
    return GDriveService()


def register_gdrive_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def search_srs_documents(
        keyword: str, folder_id: str = "", limit: int = 5
    ) -> str:
        """
        Search SRS documents (.docx, .xlsx, Google Docs, Google Sheets) in
        Google Drive by keyword.

        Args:
            keyword: Search term (e.g. "fund switching registration", "investor portal")
            folder_id: Google Drive folder ID to search in. Find it in the folder URL:
                       https://drive.google.com/drive/folders/{FOLDER_ID}
                       Leave empty to search the entire shared drive.
            limit: Maximum number of results to return (default: 5, max: 10)
        """
        limit = min(max(1, limit), 10)
        try:
            results = _gdrive().search_documents(keyword, folder_id=folder_id, limit=limit)
        except Exception as exc:
            return f"Google Drive search failed: {exc}"

        if not results:
            return f"No SRS documents found for keyword: **{keyword}**"

        folder_label = folder_id or "(entire drive)"
        lines = [
            "# Google Drive SRS Search Results",
            f"**Keyword:** {keyword}  |  **Folder ID:** {folder_label}  |  **Results:** {len(results)}",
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
