from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.jira_service import JiraService
from services.gdrive_service import GDriveService, parse_drive_id


@lru_cache(maxsize=1)
def _jira() -> JiraService:
    return JiraService()


@lru_cache(maxsize=1)
def _gdrive() -> GDriveService:
    return GDriveService()


def register_change_impact_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def get_change_request_context(issue_key: str, srs_url: str) -> str:
        """
        Fetch a Jira change request sub-task and its related SRS document from
        Google Drive, then return the combined raw context.

        Use this tool when the user wants to analyze the impact of a customer
        change request and generate focused test cases. The tool only fetches
        and combines data — analysis and test case generation is handled by the
        skill/instructions layer.

        Args:
            issue_key: Jira sub-task key for the change request (e.g. PROJ-123)
            srs_url: Google Drive URL or file ID of the SRS document.
                     Accepts any Google Drive / Docs / Sheets / Slides URL.
        """
        errors: list[str] = []

        # --- Fetch Jira task ---
        jira_block = ""
        try:
            story = _jira().get_issue(issue_key)
            lines = [
                f"## Jira Change Request: {story.issue_key}",
                f"**Summary:** {story.summary}",
                f"**Priority:** {story.priority}",
                f"**Status:** {story.status}",
            ]
            if story.assignee:
                lines.append(f"**Assignee:** {story.assignee}")
            if story.labels:
                lines.append(f"**Labels:** {', '.join(story.labels)}")
            lines += ["", "### Description", story.description or "_No description._", ""]
            if story.acceptance_criteria:
                lines.append("### Acceptance Criteria")
                for i, ac in enumerate(story.acceptance_criteria, 1):
                    lines.append(f"{i}. {ac}")
            jira_block = "\n".join(lines)
        except Exception as exc:
            errors.append(f"Jira ({issue_key}): {exc}")

        # --- Read SRS from Google Drive ---
        srs_block = ""
        try:
            file_id = parse_drive_id(srs_url)
            srs_block = _gdrive().read_file(file_id, max_chars=10000)
        except Exception as exc:
            errors.append(f"Google Drive ({srs_url}): {exc}")

        # --- Combine ---
        parts = []
        if jira_block:
            parts.append(jira_block)
        if srs_block:
            parts.append(f"## SRS Document\n\n{srs_block}")
        if errors:
            parts.append("## Errors\n" + "\n".join(f"- {e}" for e in errors))

        return "\n\n---\n\n".join(parts)

    @mcp.tool()
    def get_change_request_context_batch(
        issue_keys: str,
        srs_url: str,
    ) -> str:
        """
        Fetch multiple Jira change request sub-tasks and one shared SRS document
        from Google Drive, then return the combined raw context for all tasks.

        Use when a sprint or release contains several change requests referencing
        the same SRS. The tool only fetches and combines data.

        Args:
            issue_keys: Comma-separated Jira sub-task keys (e.g. "PROJ-101,PROJ-102,PROJ-103")
            srs_url: Google Drive URL or file ID of the shared SRS document.
        """
        keys = [k.strip() for k in issue_keys.split(",") if k.strip()]
        if not keys:
            return "Error: provide at least one issue key."

        errors: list[str] = []

        # --- Fetch all Jira tasks ---
        tasks_block = "## Jira Change Requests\n"
        for key in keys:
            try:
                story = _jira().get_issue(key)
                tasks_block += f"\n### {story.issue_key}: {story.summary}\n"
                tasks_block += f"- **Priority:** {story.priority} | **Status:** {story.status}\n"
                if story.description:
                    tasks_block += f"- **Description:** {story.description[:800]}\n"
                if story.acceptance_criteria:
                    tasks_block += "- **Acceptance Criteria:**\n"
                    for i, ac in enumerate(story.acceptance_criteria, 1):
                        tasks_block += f"  {i}. {ac}\n"
            except Exception as exc:
                errors.append(f"{key}: {exc}")

        # --- Read SRS once ---
        srs_block = ""
        try:
            file_id = parse_drive_id(srs_url)
            srs_block = f"## SRS Document\n\n{_gdrive().read_file(file_id, max_chars=10000)}"
        except Exception as exc:
            errors.append(f"Google Drive ({srs_url}): {exc}")

        # --- Combine ---
        parts = [tasks_block]
        if srs_block:
            parts.append(srs_block)
        if errors:
            parts.append("## Errors\n" + "\n".join(f"- {e}" for e in errors))

        return "\n\n---\n\n".join(parts)
