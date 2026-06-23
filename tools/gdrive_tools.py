from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.gdrive_service import GDriveService, parse_drive_id, _MIME_LABEL


@lru_cache(maxsize=1)
def _gdrive() -> GDriveService:
    return GDriveService()


def _fmt_files(files: list[dict]) -> list[str]:
    lines = []
    for f in files:
        label = _MIME_LABEL.get(f["mimeType"], f["mimeType"].split(".")[-1])
        size_str = f" ({int(f['size']):,} bytes)" if f.get("size") else ""
        modified = (f.get("modifiedTime") or "")[:10]
        link = f.get("webViewLink", "")
        lines.append(f"- **{f['name']}** `[{label}]`{size_str}")
        lines.append(f"  - ID: `{f['id']}`")
        if modified:
            lines.append(f"  - Modified: {modified}")
        if link:
            lines.append(f"  - Link: {link}")
    return lines


def register_gdrive_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def gdrive_connect(drive_url: str) -> str:
        """
        Connect to any Google Drive link — folder or file — and return its contents.

        This is the main entry point. User pastes any Google Drive / Docs / Sheets /
        Slides URL (or a raw file/folder ID) and this tool automatically:
        - Detects whether it is a file or a folder
        - If folder: lists all files inside with their IDs and links
        - If file: reads and returns its text content

        Accepts any of these URL formats:
          https://drive.google.com/drive/folders/<ID>
          https://drive.google.com/file/d/<ID>/view
          https://drive.google.com/open?id=<ID>
          https://docs.google.com/document/d/<ID>/edit
          https://docs.google.com/spreadsheets/d/<ID>/edit
          https://docs.google.com/presentation/d/<ID>/edit
          Or just a raw ID string.

        Args:
            drive_url: Google Drive URL or raw file/folder ID
        """
        try:
            item_id = parse_drive_id(drive_url)
            meta = _gdrive().get_metadata(item_id)
        except Exception as exc:
            return (
                f"Không thể kết nối Google Drive.\n"
                f"Lỗi: {exc}\n\n"
                "Kiểm tra lại:\n"
                "1. Link có đúng không?\n"
                "2. File/Folder đã được share với service account email chưa?\n"
                "   (xem email trong GDRIVE_SERVICE_ACCOUNT_FILE → field `client_email`)"
            )

        mime = meta.get("mimeType", "")
        name = meta.get("name", item_id)
        link = meta.get("webViewLink", "")
        modified = (meta.get("modifiedTime") or "")[:10]

        if mime == "application/vnd.google-apps.folder":
            # --- Folder: list contents ---
            try:
                files = _gdrive().list_files(item_id, max_results=100)
            except Exception as exc:
                return f"Kết nối folder '{name}' thành công nhưng lỗi khi liệt kê files: {exc}"

            lines = [
                f"# Folder: {name}",
                f"**ID:** `{item_id}`",
                f"**Modified:** {modified}",
                f"**Link:** {link}",
                f"**Files:** {len(files)}",
                "",
            ]

            if not files:
                lines.append("_Folder trống hoặc chưa có file nào được share với service account._")
            else:
                lines += _fmt_files(files)
                lines += [
                    "",
                    "---",
                    "_Dùng `gdrive_read_file` với ID của file để đọc nội dung._",
                ]

            return "\n".join(lines)

        else:
            # --- File: read content ---
            try:
                content = _gdrive().read_file(item_id)
            except Exception as exc:
                return f"Kết nối file '{name}' thành công nhưng lỗi khi đọc: {exc}"

            return content

    @mcp.tool()
    def gdrive_list_files(
        folder_url_or_id: str = "root",
        max_results: int = 50,
    ) -> str:
        """
        List files inside a Google Drive folder.

        Args:
            folder_url_or_id: Google Drive folder URL or raw folder ID.
                              Use "root" to list top-level shared files.
                              Example: https://drive.google.com/drive/folders/1Bxi...
            max_results: Maximum number of files to return (default: 50, max: 200)
        """
        max_results = min(max(1, max_results), 200)

        folder_id = parse_drive_id(folder_url_or_id) if folder_url_or_id != "root" else "root"

        try:
            files = _gdrive().list_files(folder_id, max_results)
        except Exception as exc:
            return f"Error listing files in folder '{folder_url_or_id}': {exc}"

        if not files:
            return f"No files found in folder `{folder_url_or_id}`."

        lines = [
            f"# Files in folder: {folder_url_or_id}",
            f"**Count:** {len(files)}",
            "",
        ]
        lines += _fmt_files(files)
        return "\n".join(lines)

    @mcp.tool()
    def gdrive_read_file(
        file_url_or_id: str,
        max_chars: int = 8000,
    ) -> str:
        """
        Read the text content of a file from Google Drive.

        Supports:
        - Google Docs → exported as plain text
        - Google Sheets → exported as CSV
        - Google Slides → exported as plain text
        - Plain text / Markdown files → read directly

        Args:
            file_url_or_id: Google Drive file URL or raw file ID.
                            Example: https://docs.google.com/document/d/1abc.../edit
            max_chars: Maximum characters to return (default: 8000, max: 50000)
        """
        max_chars = min(max(500, max_chars), 50000)
        file_id = parse_drive_id(file_url_or_id)
        try:
            return _gdrive().read_file(file_id, max_chars)
        except Exception as exc:
            return f"Error reading file '{file_url_or_id}': {exc}"

    @mcp.tool()
    def gdrive_search_files(
        query: str,
        max_results: int = 20,
    ) -> str:
        """
        Search for files in Google Drive by name or content keyword.

        Args:
            query: Search keyword — matches file names and full-text content
            max_results: Maximum number of results (default: 20, max: 100)
        """
        max_results = min(max(1, max_results), 100)
        try:
            files = _gdrive().search_files(query, max_results)
        except Exception as exc:
            return f"Error searching Google Drive for '{query}': {exc}"

        if not files:
            return f"No files found matching `{query}`."

        lines = [
            f"# Google Drive Search: {query}",
            f"**Results:** {len(files)}",
            "",
        ]
        lines += _fmt_files(files)
        return "\n".join(lines)
