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
    def get_project_bugs(
        project_key: str,
        max_results: int = 100,
        status_filter: str = "",
    ) -> str:
        """
        Fetch all Bug-type issues from a Jira project for QC insight analysis.

        Returns a structured bug list including priority, status, assignee,
        dates, components, and description — ready for the qc-bug-insight-analyzer skill.

        Args:
            project_key: Jira project key (e.g. PROJ, SHOP, AUTH)
            max_results: Maximum number of bugs to fetch (default: 100, max: 200)
            status_filter: Optional status filter (e.g. "Open", "In Progress", "Resolved").
                           Leave empty to fetch all statuses.
        """
        max_results = min(max(1, max_results), 200)

        try:
            bugs = _jira().get_project_bugs(project_key, max_results, status_filter)
        except Exception as exc:
            return f"Error fetching bugs for project {project_key}: {exc}"

        if not bugs:
            filter_note = f" with status '{status_filter}'" if status_filter else ""
            return f"No bugs found in project **{project_key}**{filter_note}."

        lines = [
            f"# Bug List: Project {project_key}",
            f"**Total fetched:** {len(bugs)}  |  "
            f"**Status filter:** {status_filter or 'All'}",
            "",
        ]

        for bug in bugs:
            lines.append(f"## {bug['key']}: {bug['summary']}")
            lines.append(f"- **Priority:** {bug['priority']}")
            lines.append(f"- **Status:** {bug['status']}")
            lines.append(f"- **Resolution:** {bug['resolution']}")
            lines.append(f"- **Assignee:** {bug['assignee']}")
            lines.append(f"- **Reporter:** {bug['reporter']}")
            lines.append(f"- **Created:** {bug['created']}  |  **Updated:** {bug['updated']}")
            if bug["components"]:
                lines.append(f"- **Components:** {', '.join(bug['components'])}")
            if bug["fix_versions"]:
                lines.append(f"- **Fix Version:** {', '.join(bug['fix_versions'])}")
            if bug["labels"]:
                lines.append(f"- **Labels:** {', '.join(bug['labels'])}")
            if bug["description"]:
                lines.append(f"- **Description:** {bug['description']}")
            lines.append("")

        lines += [
            "---",
            "",
            "You are a Senior QA Lead performing a bug insight analysis for this project.",
            "Analyze the bug list above and produce a comprehensive QC Bug Insight Report structured as:",
            "",
            "## 1. Overview",
            "- Total bugs, open vs resolved ratio",
            "- Date range (oldest → newest)",
            "",
            "## 2. Priority Breakdown",
            "| Priority | Count | % of Total |",
            "- Highlight if Critical/Blocker bugs are unresolved",
            "",
            "## 3. Status Distribution",
            "| Status | Count | % of Total |",
            "",
            "## 4. Top Bug-Prone Areas",
            "- By Component (if available)",
            "- By Label pattern",
            "- By Reporter / Assignee load",
            "",
            "## 5. Aging Analysis",
            "- Bugs open > 30 days (list key + summary)",
            "- Bugs open > 7 days with High/Critical priority",
            "",
            "## 6. Risk Assessment",
            "| Risk Area | Level | Reason |",
            "(High / Medium / Low)",
            "",
            "## 7. Recommendations",
            "(numbered list of concrete actions for the QA/Dev team)",
        ]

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
