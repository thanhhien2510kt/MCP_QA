from __future__ import annotations

import io
import json
import os
from typing import Dict, List

import openpyxl
from docx import Document
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


class GDriveService:
    _SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

    _DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    _XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    _GDOC_MIME = "application/vnd.google-apps.document"
    _GSHEET_MIME = "application/vnd.google-apps.spreadsheet"

    _SEARCHABLE_MIMES = [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.google-apps.document",
        "application/vnd.google-apps.spreadsheet",
    ]

    def __init__(self) -> None:
        sa_file = os.getenv("GDRIVE_SERVICE_ACCOUNT_FILE", "")
        sa_json = os.getenv("GDRIVE_SERVICE_ACCOUNT_JSON", "")

        if sa_file:
            creds = service_account.Credentials.from_service_account_file(
                sa_file, scopes=self._SCOPES
            )
        elif sa_json:
            info = json.loads(sa_json)
            creds = service_account.Credentials.from_service_account_info(
                info, scopes=self._SCOPES
            )
        else:
            raise EnvironmentError(
                "Missing Google Drive credentials. Set GDRIVE_SERVICE_ACCOUNT_FILE "
                "(path to service account JSON file) or GDRIVE_SERVICE_ACCOUNT_JSON "
                "(JSON content as string) in your .env file."
            )

        self._service = build("drive", "v3", credentials=creds, cache_discovery=False)

    def search_documents(
        self, keyword: str, folder_id: str = "", limit: int = 5
    ) -> List[Dict[str, str]]:
        limit = min(max(1, limit), 10)
        results: List[Dict[str, str]] = []
        try:
            mime_filter = " or ".join(f"mimeType = '{m}'" for m in self._SEARCHABLE_MIMES)
            # Escape single quotes in keyword to prevent query injection
            safe_keyword = keyword.replace("'", "\\'")
            q = f"fullText contains '{safe_keyword}' and ({mime_filter}) and trashed = false"
            if folder_id:
                q += f" and '{folder_id}' in parents"

            resp = (
                self._service.files()
                .list(
                    q=q,
                    pageSize=limit,
                    fields="files(id,name,mimeType,webViewLink)",
                )
                .execute()
            )

            for f in resp.get("files", []):
                content = self._get_file_content(f["id"], f["mimeType"])
                results.append({
                    "title": f["name"],
                    "url": f.get("webViewLink", ""),
                    "content": content[:15000],
                })

        except Exception as exc:
            results.append({
                "title": "Google Drive Search Error",
                "url": "",
                "content": f"Could not search Google Drive: {exc}",
            })
        return results

    def _get_file_content(self, file_id: str, mime_type: str) -> str:
        try:
            if mime_type == self._GDOC_MIME:
                data = (
                    self._service.files()
                    .export(fileId=file_id, mimeType="text/plain")
                    .execute()
                )
                return data.decode("utf-8") if isinstance(data, bytes) else str(data)

            if mime_type == self._GSHEET_MIME:
                data = (
                    self._service.files()
                    .export(fileId=file_id, mimeType=self._XLSX_MIME)
                    .execute()
                )
                return self._extract_xlsx(data if isinstance(data, bytes) else data.encode())

            # Uploaded .docx or .xlsx — download directly
            request = self._service.files().get_media(fileId=file_id)
            buf = io.BytesIO()
            downloader = MediaIoBaseDownload(buf, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            buf.seek(0)
            raw = buf.read()

            if mime_type == self._DOCX_MIME:
                return self._extract_docx(raw)
            if mime_type == self._XLSX_MIME:
                return self._extract_xlsx(raw)
            return ""

        except Exception as exc:
            return f"Could not read file {file_id}: {exc}"

    def _extract_docx(self, data: bytes) -> str:
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)

    def _extract_xlsx(self, data: bytes) -> str:
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
        parts: List[str] = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            parts.append(f"Sheet: {sheet_name}")
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                if i >= 100:
                    parts.append("... (truncated at 100 rows)")
                    break
                row_text = " | ".join("" if c is None else str(c) for c in row)
                if row_text.strip(" |"):
                    parts.append(row_text)
        return "\n".join(parts)
