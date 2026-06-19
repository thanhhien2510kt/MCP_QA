from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.jira_service import JiraService
from services.confluence_service import ConfluenceService
from services.ai_service import AIService


@lru_cache(maxsize=1)
def _jira() -> JiraService:
    return JiraService()


@lru_cache(maxsize=1)
def _confluence() -> ConfluenceService:
    return ConfluenceService()


@lru_cache(maxsize=1)
def _ai() -> AIService:
    return AIService()


def _build_context(issue_key: str) -> str:
    story = _jira().get_issue(issue_key)
    context = story.to_context_string()

    keywords = _jira().extract_keywords(story)
    try:
        search_term = " ".join(keywords[:4])
        pages = _confluence().search(search_term, limit=3)
        if pages:
            confluence_block = "\n\n## Related Documentation\n"
            for page in pages:
                if page["content"] and "Error" not in page["title"]:
                    confluence_block += f"\n### {page['title']}\n{page['content'][:1000]}\n"
            context += confluence_block
    except Exception:
        pass

    return context


def register_report_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def generate_test_summary(issue_key: str) -> str:
        """
        Generate a complete executive test summary report for a Jira user story.

        The report includes:
        - Executive Summary (business language)
        - Coverage Metrics (total test cases, breakdown by type, % coverage)
        - Key Risks (ordered by severity)
        - Test Recommendations (specific actions before release)
        - Release Readiness Assessment (Ready / Conditional / Not Ready)

        This tool internally generates test cases and coverage analysis,
        then synthesizes them into a management-ready report.

        Args:
            issue_key: Jira issue key (e.g. US-123)
        """
        try:
            context = _build_context(issue_key)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        try:
            test_cases = _ai().generate_test_cases(context)
            coverage = _ai().analyze_coverage(context, test_cases)
            summary = _ai().generate_summary(context, test_cases, coverage)
        except Exception as exc:
            return f"Error generating test summary: {exc}"

        story = _jira().get_issue(issue_key)

        header_lines = [
            f"# Test Summary Report",
            f"**Issue:** {issue_key}  |  **{story.summary}**",
            f"**Priority:** {story.priority}  |  **Status:** {story.status}",
            "",
            "---",
            "",
        ]

        return "\n".join(header_lines) + summary
