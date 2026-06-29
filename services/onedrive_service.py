from __future__ import annotations

import io
import os
import time
from typing import Dict, List, Optional

import msal
import openpyxl
import requests
from docx import Document


class OneDriveService:
    _GRAPH_BASE = "https://graph.microsoft.com/v1.0"
    _ALLOWED_EXTS = {".docx", ".xlsx"}

    def __init__(self) -> None:
        tenant_id = os.getenv("ONEDRIVE_TENANT_ID", "")
        client_id = os.getenv("ONEDRIVE_CLIENT_ID", "")
        client_secret = os.getenv("ONEDRIVE_CLIENT_SECRET", "")
        self._user_email = os.getenv("ONEDRIVE_USER_EMAIL", "")
        self._drive_id = os.getenv("ONEDRIVE_DRIVE_ID", "")

        if not all([tenant_id, client_id, client_secret]):
            raise EnvironmentError(
                "Missing OneDrive credentials. Ensure ONEDRIVE_TENANT_ID, ONEDRIVE_CLIENT_ID, "
                "and ONEDRIVE_CLIENT_SECRET are set in your .env file."
            )
        if not self._user_email and not self._drive_id:
            raise EnvironmentError(
                "Set ONEDRIVE_USER_EMAIL (e.g. user@company.com) or ONEDRIVE_DRIVE_ID in .env "
                "to specify which OneDrive to access."
            )

        self._app = msal.ConfidentialClientApplication(
            client_id,
            authority=f"https://login.microsoftonline.com/{tenant_id}",
            client_credential=client_secret,
        )
        self._token: Optional[str] = None
        self._token_expires: float = 0

    def search_documents(
        self, keyword: str, folder_path: str = "", limit: int = 5
    ) -> List[Dict[str, str]]:
        limit = min(max(1, limit), 10)
        results: List[Dict[str, str]] = []
        try:
            drive_url = self._drive_url()
            folder = folder_path.strip("/")
            if folder:
                search_url = f"{drive_url}/root:/{folder}:/search(q='{keyword}')"
            else:
                search_url = f"{drive_url}/search(q='{keyword}')"

            resp = requests.get(search_url, headers=self._headers(), timeout=30)
            resp.raise_for_status()
            items = resp.json().get("value", [])

            count = 0
            for item in items:
                if count >= limit:
                    break
                name: str = item.get("name", "")
                ext = os.path.splitext(name)[1].lower()
                if ext not in self._ALLOWED_EXTS:
                    continue
                item_id: str = item.get("id", "")
                web_url: str = item.get("webUrl", "")
                content = self._get_file_content(item_id, name)
                results.append({
                    "title": name,
                    "url": web_url,
                    "content": content[:15000],
                })
                count += 1

        except Exception as exc:
            results.append({
                "title": "OneDrive Search Error",
                "url": "",
                "content": f"Could not search OneDrive: {exc}",
            })
        return results

    def _get_token(self) -> str:
        if self._token and time.time() < self._token_expires - 60:
            return self._token
        result = self._app.acquire_token_for_client(
            scopes=["https://graph.microsoft.com/.default"]
        )
        if "access_token" not in result:
            raise RuntimeError(
                f"MSAL authentication failed: {result.get('error_description', result)}"
            )
        self._token = result["access_token"]
        self._token_expires = time.time() + result.get("expires_in", 3600)
        return self._token

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._get_token()}"}

    def _drive_url(self) -> str:
        if self._drive_id:
            return f"{self._GRAPH_BASE}/drives/{self._drive_id}"
        return f"{self._GRAPH_BASE}/users/{self._user_email}/drive"

    def _get_file_content(self, item_id: str, file_name: str) -> str:
        try:
            url = f"{self._drive_url()}/items/{item_id}/content"
            resp = requests.get(
                url, headers=self._headers(), timeout=60, allow_redirects=True
            )
            resp.raise_for_status()
            ext = os.path.splitext(file_name)[1].lower()
            if ext == ".docx":
                return self._extract_docx(resp.content)
            if ext == ".xlsx":
                return self._extract_xlsx(resp.content)
            return ""
        except Exception as exc:
            return f"Could not read {file_name}: {exc}"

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
