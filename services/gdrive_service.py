from __future__ import annotations

import io
import json
import os
import re
from urllib.parse import urlparse, parse_qs

from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

load_dotenv()

_SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

_MIME_EXPORT_MAP = {
    "application/vnd.google-apps.document": "text/plain",
    "application/vnd.google-apps.spreadsheet": "text/csv",
    "application/vnd.google-apps.presentation": "text/plain",
}

_MIME_LABEL = {
    "application/vnd.google-apps.document": "Google Doc",
    "application/vnd.google-apps.spreadsheet": "Google Sheet",
    "application/vnd.google-apps.presentation": "Google Slides",
    "application/vnd.google-apps.folder": "Folder",
    "application/pdf": "PDF",
    "text/plain": "Text",
    "text/csv": "CSV",
}

# ---------------------------------------------------------------------------
# URL → ID parser
# Supports all common Google Drive / Docs / Sheets / Slides URL formats
# ---------------------------------------------------------------------------
_PATTERNS = [
    # drive.google.com/drive/folders/<ID>
    r"drive\.google\.com/drive(?:/u/\d+)?/folders/([a-zA-Z0-9_-]+)",
    # drive.google.com/file/d/<ID>
    r"drive\.google\.com/file/d/([a-zA-Z0-9_-]+)",
    # docs.google.com/document/d/<ID>
    r"docs\.google\.com/document/d/([a-zA-Z0-9_-]+)",
    # docs.google.com/spreadsheets/d/<ID>
    r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)",
    # docs.google.com/presentation/d/<ID>
    r"docs\.google\.com/presentation/d/([a-zA-Z0-9_-]+)",
]


def parse_drive_id(url_or_id: str) -> str:
    """
    Accept either a raw Drive ID or any Google Drive/Docs/Sheets/Slides URL
    and return the bare file/folder ID.
    """
    url_or_id = url_or_id.strip()

    # Check ?id= query param (drive.google.com/open?id=XXX)
    parsed = urlparse(url_or_id)
    qs = parse_qs(parsed.query)
    if "id" in qs:
        return qs["id"][0]

    # Try regex patterns
    for pattern in _PATTERNS:
        m = re.search(pattern, url_or_id)
        if m:
            return m.group(1)

    # Assume it's already a raw ID (no slashes, reasonable length)
    return url_or_id


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------

def _build_credentials() -> Credentials:
    sa_file = os.getenv("GDRIVE_SERVICE_ACCOUNT_FILE", "").strip()
    sa_json = os.getenv("GDRIVE_SERVICE_ACCOUNT_JSON", "").strip()

    if sa_file:
        return Credentials.from_service_account_file(sa_file, scopes=_SCOPES)
    if sa_json:
        info = json.loads(sa_json)
        return Credentials.from_service_account_info(info, scopes=_SCOPES)

    raise EnvironmentError(
        "Google Drive credentials not found. Set GDRIVE_SERVICE_ACCOUNT_FILE "
        "or GDRIVE_SERVICE_ACCOUNT_JSON in your .env file."
    )


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class GDriveService:
    def __init__(self) -> None:
        creds = _build_credentials()
        self._drive = build("drive", "v3", credentials=creds, cache_discovery=False)

    # ------------------------------------------------------------------
    # Get metadata for a single file or folder
    # ------------------------------------------------------------------
    def get_metadata(self, file_id: str) -> dict:
        return (
            self._drive.files()
            .get(
                fileId=file_id,
                fields="id, name, mimeType, modifiedTime, size, webViewLink, parents",
            )
            .execute()
        )

    # ------------------------------------------------------------------
    # List files inside a folder
    # ------------------------------------------------------------------
    def list_files(self, folder_id: str = "root", max_results: int = 50) -> list[dict]:
        query = f"'{folder_id}' in parents and trashed = false"
        fields = "files(id, name, mimeType, modifiedTime, size, webViewLink)"

        response = (
            self._drive.files()
            .list(q=query, pageSize=max_results, fields=fields)
            .execute()
        )
        return response.get("files", [])

    # ------------------------------------------------------------------
    # Search files
    # ------------------------------------------------------------------
    def search_files(self, query: str, max_results: int = 20) -> list[dict]:
        safe = query.replace("'", "\\'")
        q = (
            f"(name contains '{safe}' or fullText contains '{safe}') "
            "and trashed = false"
        )
        fields = "files(id, name, mimeType, modifiedTime, webViewLink)"

        response = (
            self._drive.files()
            .list(q=q, pageSize=max_results, fields=fields)
            .execute()
        )
        return response.get("files", [])

    # ------------------------------------------------------------------
    # Read file content
    # ------------------------------------------------------------------
    def read_file(self, file_id: str, max_chars: int = 8000) -> str:
        meta = self.get_metadata(file_id)
        mime = meta.get("mimeType", "")
        name = meta.get("name", file_id)

        if mime == "application/vnd.google-apps.folder":
            return f"'{name}' là một Folder, không phải file. Dùng gdrive_list_files để xem nội dung."

        export_mime = _MIME_EXPORT_MAP.get(mime)
        buf = io.BytesIO()

        if export_mime:
            request = self._drive.files().export_media(fileId=file_id, mimeType=export_mime)
        else:
            request = self._drive.files().get_media(fileId=file_id)

        downloader = MediaIoBaseDownload(buf, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        raw = buf.getvalue()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", errors="replace")

        truncated = text[:max_chars]
        suffix = (
            f"\n\n[Truncated — showing {max_chars:,} of {len(text):,} chars]"
            if len(text) > max_chars
            else ""
        )
        return f"# {name}\n\n{truncated}{suffix}"
