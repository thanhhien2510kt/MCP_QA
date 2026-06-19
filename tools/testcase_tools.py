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


def register_testcase_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def generate_test_scenarios(issue_key: str) -> str:
        """
        Generate test scenarios for a Jira user story using AI analysis
        of the story requirements and related Confluence documentation.

        Output includes a table with columns:
        Scenario ID | Scenario | Priority | Risk

        Args:
            issue_key: Jira issue key (e.g. US-123)
        """
        try:
            context = _build_context(issue_key)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        try:
            result = _ai().generate_scenarios(context)
        except Exception as exc:
            return f"Error generating scenarios: {exc}"

        header = f"# Test Scenarios: {issue_key}\n\n"
        return header + result

    @mcp.tool()
    def generate_test_cases(issue_key: str) -> str:
        """
        Generate comprehensive test cases for a Jira user story covering:
        - Positive cases (valid inputs, happy paths)
        - Negative cases (invalid inputs, error flows)
        - Boundary cases (min/max values, edge cases)
        - Validation cases (field formats, constraints)
        - Permission cases (role-based access, authorization)

        Each test case includes: ID, Title, Type, Preconditions, Test Steps,
        Expected Result, Priority, and Requirement Reference.

        Args:
            issue_key: Jira issue key (e.g. US-123)
        """
        try:
            context = _build_context(issue_key)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        try:
            result = _ai().generate_test_cases(context)
        except Exception as exc:
            return f"Error generating test cases: {exc}"

        header = f"# Test Cases: {issue_key}\n\n"
        return header + result

    @mcp.tool()
    def generate_rtm(issue_key: str) -> str:
        """
        Generate a Requirements Traceability Matrix (RTM) that maps each
        acceptance criterion / requirement to its corresponding test cases.

        Output table columns:
        Requirement ID | Requirement Description | Test Case IDs | Coverage Status

        Args:
            issue_key: Jira issue key (e.g. US-123)
        """
        try:
            context = _build_context(issue_key)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        try:
            test_cases = _ai().generate_test_cases(context)
            rtm = _ai().generate_rtm(context, test_cases)
        except Exception as exc:
            return f"Error generating RTM: {exc}"

        lines = [
            f"# Requirements Traceability Matrix: {issue_key}",
            "",
            rtm,
        ]
        return "\n".join(lines)

    @mcp.tool()
    def analyze_test_coverage(issue_key: str) -> str:
        """
        Analyze test coverage for a Jira user story and return:
        - Coverage percentage (overall and by test type)
        - Missing areas (untested requirements or scenarios)
        - Risk areas (high-impact gaps)
        - Actionable recommendations

        Args:
            issue_key: Jira issue key (e.g. US-123)
        """
        try:
            context = _build_context(issue_key)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        try:
            test_cases = _ai().generate_test_cases(context)
            analysis = _ai().analyze_coverage(context, test_cases)
        except Exception as exc:
            return f"Error analyzing coverage: {exc}"

        header = f"# Test Coverage Analysis: {issue_key}\n\n"
        return header + analysis
