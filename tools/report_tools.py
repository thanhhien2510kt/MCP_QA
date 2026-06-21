from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.jira_service import JiraService
from services.confluence_service import ConfluenceService


@lru_cache(maxsize=1)
def _jira() -> JiraService:
    return JiraService()


@lru_cache(maxsize=1)
def _confluence() -> ConfluenceService:
    return ConfluenceService()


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
        Fetch requirement context for a Jira user story and return it with
        instructions for generating a complete executive test summary report.

        The report includes:
        - Executive Summary (business language)
        - Coverage Metrics (total test cases, breakdown by type, % coverage)
        - Key Risks (ordered by severity)
        - Test Recommendations (specific actions before release)
        - Release Readiness Assessment (Ready / Conditional / Not Ready)

        Args:
            issue_key: Jira issue key (e.g. US-123)
        """
        try:
            context = _build_context(issue_key)
            story = _jira().get_issue(issue_key)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        header = "\n".join([
            "# Test Summary Report",
            f"**Issue:** {issue_key}  |  **{story.summary}**",
            f"**Priority:** {story.priority}  |  **Status:** {story.status}",
            "",
            "---",
            "",
        ])

        return f"""{header}## Requirement Context

{context}

---

You are a QA Manager preparing an executive test summary.
Based on the requirement context above, first generate comprehensive test cases and analyze coverage,
then produce the full executive test summary report structured as:

## Executive Summary
(2-3 sentences for business stakeholders)

## Coverage Metrics
- Total Test Cases: N
- By Type: Positive: N | Negative: N | Boundary: N | Validation: N | Permission: N
- Requirement Coverage: XX%

## Key Risks
(bullet list, ordered by severity)

## Test Recommendations
(numbered list of actions before release)

## Release Readiness
**Status:** Ready | Conditional | Not Ready
**Rationale:** (one sentence)
"""
