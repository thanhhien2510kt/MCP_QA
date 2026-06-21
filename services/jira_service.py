from __future__ import annotations

import os
import re
from typing import Optional

from atlassian import Jira
from dotenv import load_dotenv

from models.story import UserStory

load_dotenv()


class JiraService:
    def __init__(self) -> None:
        url = os.getenv("JIRA_URL", "").rstrip("/")
        email = os.getenv("JIRA_EMAIL", "")
        token = os.getenv("JIRA_API_TOKEN", "")

        if not all([url, email, token]):
            raise EnvironmentError(
                "Missing Jira credentials. Ensure JIRA_URL, JIRA_EMAIL, "
                "and JIRA_API_TOKEN are set in your .env file."
            )

        self.client = Jira(
            url=url,
            username=email,
            password=token,
            cloud=False,
        )
        self._base_url = url

    def get_issue(self, issue_key: str) -> UserStory:
        issue = self.client.issue(issue_key)
        fields = issue.get("fields", {})

        description_raw = fields.get("description") or ""
        description_text = self._parse_description(description_raw)
        acceptance_criteria = self._extract_acceptance_criteria(description_text)

        priority_obj = fields.get("priority") or {}
        status_obj = fields.get("status") or {}
        assignee_obj = fields.get("assignee") or {}
        reporter_obj = fields.get("reporter") or {}
        story_points = fields.get("story_points") or fields.get("customfield_10016")
        epic_obj = fields.get("customfield_10014") or fields.get("customfield_10008")

        return UserStory(
            issue_key=issue_key,
            summary=fields.get("summary", ""),
            description=description_text,
            acceptance_criteria=acceptance_criteria,
            labels=fields.get("labels", []),
            priority=priority_obj.get("name", "Medium"),
            status=status_obj.get("name", ""),
            assignee=assignee_obj.get("displayName") if assignee_obj else None,
            reporter=reporter_obj.get("displayName") if reporter_obj else None,
            story_points=float(story_points) if story_points else None,
            epic_link=str(epic_obj) if epic_obj else None,
        )

    def _parse_description(self, raw) -> str:
        if isinstance(raw, str):
            return raw
        if isinstance(raw, dict):
            return self._adf_to_text(raw)
        return ""

    def _adf_to_text(self, node: dict) -> str:
        node_type = node.get("type", "")
        text_parts: list[str] = []

        if node_type == "text":
            return node.get("text", "")

        for child in node.get("content", []):
            child_text = self._adf_to_text(child)
            if child_text:
                text_parts.append(child_text)

        separator = "\n" if node_type in {
            "paragraph", "heading", "bulletList", "orderedList",
            "listItem", "blockquote", "codeBlock", "rule",
        } else ""

        return separator.join(filter(None, text_parts))

    def _extract_acceptance_criteria(self, description: str) -> list[str]:
        if not description:
            return []

        criteria: list[str] = []
        ac_patterns = re.compile(
            r"acceptance\s+criteria|given|when|then|ac\s*\d*[:\-]",
            re.IGNORECASE,
        )
        in_section = False

        for line in description.split("\n"):
            stripped = line.strip()

            if ac_patterns.search(stripped) and not criteria:
                in_section = True
                if re.match(r"^(given|when|then)\b", stripped, re.IGNORECASE):
                    criteria.append(stripped)
                continue

            if in_section:
                if re.match(r"^#{1,3}\s", stripped) and criteria:
                    break
                cleaned = re.sub(r"^[\-\*\+\d\.\)]\s+", "", stripped).strip()
                if cleaned:
                    criteria.append(cleaned)

        if not criteria and description:
            for line in description.split("\n"):
                stripped = line.strip()
                cleaned = re.sub(r"^[\-\*\+\d\.\)]\s+", "", stripped).strip()
                if cleaned and len(cleaned) > 10:
                    criteria.append(cleaned)
                if len(criteria) >= 10:
                    break

        return criteria

    def get_project_bugs(
        self,
        project_key: str,
        max_results: int = 100,
        status: str = "",
    ) -> list[dict]:
        jql = f'project = "{project_key}" AND issuetype = Bug'
        if status:
            jql += f' AND status = "{status}"'
        jql += " ORDER BY priority ASC, created DESC"

        result = self.client.jql(jql, limit=max_results)
        issues = result.get("issues", [])

        bugs: list[dict] = []
        for issue in issues:
            fields = issue.get("fields", {})
            priority_obj = fields.get("priority") or {}
            status_obj = fields.get("status") or {}
            assignee_obj = fields.get("assignee") or {}
            reporter_obj = fields.get("reporter") or {}
            resolution_obj = fields.get("resolution") or {}

            description_text = self._parse_description(fields.get("description") or "")
            components = [c.get("name", "") for c in (fields.get("components") or [])]
            fix_versions = [v.get("name", "") for v in (fields.get("fixVersions") or [])]

            created = (fields.get("created") or "")[:10]
            updated = (fields.get("updated") or "")[:10]

            bugs.append({
                "key": issue.get("key", ""),
                "summary": fields.get("summary", ""),
                "priority": priority_obj.get("name", "Medium"),
                "status": status_obj.get("name", ""),
                "assignee": assignee_obj.get("displayName") if assignee_obj else "Unassigned",
                "reporter": reporter_obj.get("displayName") if reporter_obj else "",
                "created": created,
                "updated": updated,
                "resolution": resolution_obj.get("name", "Unresolved") if resolution_obj else "Unresolved",
                "labels": fields.get("labels", []),
                "components": components,
                "fix_versions": fix_versions,
                "description": description_text[:300] if description_text else "",
            })

        return bugs

    def extract_keywords(self, story: UserStory) -> list[str]:
        text = f"{story.summary} {story.description or ''}"
        words = re.findall(r"\b[A-Za-z][A-Za-z0-9]{3,}\b", text)
        stopwords = {
            "that", "this", "with", "from", "have", "will", "should",
            "user", "able", "when", "then", "given", "system",
        }
        seen: set[str] = set()
        keywords: list[str] = []
        for w in words:
            lower = w.lower()
            if lower not in stopwords and lower not in seen:
                seen.add(lower)
                keywords.append(w)
        return keywords[:10]
