from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.confluence_service import ConfluenceService
from services.jira_service import JiraService


@lru_cache(maxsize=1)
def _jira() -> JiraService:
    return JiraService()


@lru_cache(maxsize=1)
def _confluence() -> ConfluenceService:
    return ConfluenceService()


def register_jira_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def get_user_story(issue_key: str) -> str:
        """
        Fetch a Jira user story and return its full details including
        summary, description, acceptance criteria, labels, and priority.

        Args:
            issue_key: Jira issue key (e.g. US-123, PROJ-456)
        """
        try:
            story = _jira().get_issue(issue_key)
        except Exception as exc:
            return f"Error fetching issue {issue_key}: {exc}"

        lines = [
            f"# User Story: {story.issue_key}",
            "",
            f"**Summary:** {story.summary}",
            f"**Priority:** {story.priority}",
            f"**Status:** {story.status}",
        ]

        if story.assignee:
            lines.append(f"**Assignee:** {story.assignee}")
        if story.reporter:
            lines.append(f"**Reporter:** {story.reporter}")
        if story.labels:
            lines.append(f"**Labels:** {', '.join(story.labels)}")
        if story.story_points is not None:
            lines.append(f"**Story Points:** {story.story_points}")
        if story.epic_link:
            lines.append(f"**Epic:** {story.epic_link}")

        lines.append("")
        lines.append("## Description")
        lines.append(story.description or "_No description provided._")

        lines.append("")
        lines.append("## Acceptance Criteria")
        if story.acceptance_criteria:
            for i, ac in enumerate(story.acceptance_criteria, 1):
                lines.append(f"{i}. {ac}")
        else:
            lines.append("_No explicit acceptance criteria found in the description._")

        return "\n".join(lines)

    @mcp.tool()
    def get_requirement_context(issue_key: str, srs_content: str = "") -> str:
        """
        Build a unified requirement context by merging the Jira user story
        with related Confluence documentation pages and optional SRS content.

        Process:
        1. Fetch the Jira story
        2. Extract meaningful keywords
        3. Search Confluence for related pages
        4. Optionally include SRS content provided directly (e.g. read from Google Drive)
        5. Merge all content into a single context document

        Args:
            issue_key: Jira issue key (e.g. US-123)
            srs_content: Optional SRS document content read from Google Drive.
                         Paste the text content of the SRS file here.
        """
        try:
            story = _jira().get_issue(issue_key)
        except Exception as exc:
            return f"Error fetching Jira issue {issue_key}: {exc}"

        keywords = _jira().extract_keywords(story)
        search_term = " ".join(keywords[:5])

        confluence_results: list[dict] = []
        try:
            confluence_results = _confluence().search(search_term, limit=5)
        except Exception as exc:
            confluence_results = [{"title": "Unavailable", "url": "", "content": str(exc)}]

        lines = [
            f"# Unified Requirement Context: {issue_key}",
            "",
            "## Jira User Story",
            story.to_context_string(),
            "",
            "## Keywords Extracted",
            ", ".join(keywords),
            "",
            "## Related Confluence Pages",
        ]

        if not confluence_results:
            lines.append("_No related Confluence pages found._")
        else:
            for page in confluence_results:
                lines.append(f"\n### {page['title']}")
                if page["url"]:
                    lines.append(f"URL: {page['url']}")
                lines.append(page["content"])

        if srs_content.strip():
            lines.append("")
            lines.append("## SRS Documentation")
            lines.append(srs_content[:6000])

        return "\n".join(lines)
