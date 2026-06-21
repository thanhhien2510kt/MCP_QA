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


def _build_context(issue_key: str, srs_content: str = "") -> str:
    story = _jira().get_issue(issue_key)
    context = story.to_context_string()

    keywords = _jira().extract_keywords(story)
    search_term = " ".join(keywords[:4])

    try:
        pages = _confluence().search(search_term, limit=3)
        if pages:
            confluence_block = "\n\n## Related Documentation\n"
            for page in pages:
                if page["content"] and "Error" not in page["title"]:
                    confluence_block += f"\n### {page['title']}\n{page['content'][:3000]}\n"
            context += confluence_block
    except Exception:
        pass

    if srs_content.strip():
        context += f"\n\n## SRS Documentation\n{srs_content[:6000]}\n"

    return context


def register_testcase_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def generate_test_scenarios(issue_key: str, srs_content: str = "") -> str:
        """
        Fetch requirement context for a Jira user story and return it with
        instructions for generating test scenarios.

        Output will include a table with columns:
        Scenario ID | Scenario | Priority | Risk

        Args:
            issue_key: Jira issue key (e.g. US-123)
            srs_content: Optional SRS document content to include in context.
        """
        try:
            context = _build_context(issue_key, srs_content)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        return f"""# Requirement Context for Test Scenarios: {issue_key}

{context}

---

You are a Senior QA Engineer with 10+ years of experience.
Generate comprehensive test scenarios for the requirement context above.

Return a markdown table with exactly these columns:
| Scenario ID | Scenario | Priority | Risk |

Rules:
- Scenario ID format: TS-001, TS-002, ...
- Priority: High / Medium / Low
- Risk: describe the business impact if this scenario fails
- Cover: happy path, error conditions, edge cases, integration points, security, performance
- Minimum 8 scenarios, maximum 20
"""

    @mcp.tool()
    def generate_test_cases(issue_key: str, srs_content: str = "") -> str:
        """
        Fetch requirement context for a Jira user story and return it with
        instructions for generating comprehensive test cases covering:
        - Positive cases (valid inputs, happy paths)
        - Negative cases (invalid inputs, error flows)
        - Boundary cases (min/max values, edge cases)
        - Validation cases (field formats, constraints)
        - Permission cases (role-based access, authorization)

        Each test case includes: ID, Title, Type, Preconditions, Test Steps,
        Expected Result, Priority, and Requirement Reference.

        Args:
            issue_key: Jira issue key (e.g. US-123)
            srs_content: Optional SRS document content to include in context.
        """
        try:
            context = _build_context(issue_key, srs_content)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        return f"""# Requirement Context for Test Cases: {issue_key}

{context}

---

You are a Senior QA Engineer with 10+ years of experience.
Generate comprehensive test cases covering ALL five test types for the requirement context above.

For each test case use this exact format:

### TC-XXX: [Title]
- **Type:** Positive | Negative | Boundary | Validation | Permission
- **Priority:** High | Medium | Low
- **Preconditions:**
  1. [precondition]
- **Test Steps:**
  1. [action] → Expected: [result]
- **Expected Result:** [overall expected result]
- **Requirement Ref:** [AC number or description]

Generate:
- At least 3 Positive test cases (valid inputs, happy paths)
- At least 3 Negative test cases (invalid inputs, error flows)
- At least 2 Boundary test cases (min/max values, limits)
- At least 2 Validation test cases (field formats, constraints)
- At least 2 Permission test cases (role-based access, unauthorized access)
"""

    @mcp.tool()
    def generate_rtm(issue_key: str, srs_content: str = "") -> str:
        """
        Fetch requirement context for a Jira user story and return it with
        instructions for generating a Requirements Traceability Matrix (RTM)
        that maps each acceptance criterion to corresponding test cases.

        Output table columns:
        Requirement ID | Requirement Description | Test Case IDs | Coverage Status

        Args:
            issue_key: Jira issue key (e.g. US-123)
            srs_content: Optional SRS document content to include in context.
        """
        try:
            context = _build_context(issue_key, srs_content)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        return f"""# Requirement Context for RTM: {issue_key}

{context}

---

You are a Senior QA Engineer with 10+ years of experience.
First, generate comprehensive test cases (Positive, Negative, Boundary, Validation, Permission) for the requirements above.
Then, generate a Requirements Traceability Matrix (RTM) mapping each acceptance criterion to its test cases.

RTM format — return a markdown table:
| Requirement ID | Requirement Description | Test Case IDs | Coverage Status |

Rules:
- Requirement ID: REQ-001, REQ-002, ...
- Test Case IDs: comma-separated list (e.g. TC-001, TC-002)
- Coverage Status: Covered / Partial / Not Covered
- Every acceptance criterion must map to at least one test case
- Add a summary row at the bottom with overall totals
"""

    @mcp.tool()
    def analyze_test_coverage(issue_key: str, srs_content: str = "") -> str:
        """
        Fetch requirement context for a Jira user story and return it with
        instructions for analyzing test coverage including:
        - Coverage percentage (overall and by test type)
        - Missing areas (untested requirements or scenarios)
        - Risk areas (high-impact gaps)
        - Actionable recommendations

        Args:
            issue_key: Jira issue key (e.g. US-123)
            srs_content: Optional SRS document content to include in context.
        """
        try:
            context = _build_context(issue_key, srs_content)
        except Exception as exc:
            return f"Error building context for {issue_key}: {exc}"

        return f"""# Requirement Context for Coverage Analysis: {issue_key}

{context}

---

You are a Senior QA Lead with 10+ years of experience.
First, generate comprehensive test cases for the requirements above.
Then, analyze the test coverage and structure your response as:

## Coverage Summary
- Overall Coverage: XX%
- Positive Coverage: XX%
- Negative Coverage: XX%
- Boundary Coverage: XX%

## Missing Areas
(bullet list of untested scenarios or requirements)

## Risk Areas
| Area | Risk Level | Impact |
(High/Medium/Low risk level)

## Recommendations
(numbered list of specific, actionable recommendations)
"""
