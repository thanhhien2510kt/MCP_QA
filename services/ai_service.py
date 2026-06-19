from __future__ import annotations

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class AIService:
    _SYSTEM_SCENARIOS = """You are a Senior QA Engineer with 10+ years of experience.
Generate comprehensive test scenarios for the given user story.

Return a markdown table with exactly these columns:
| Scenario ID | Scenario | Priority | Risk |

Rules:
- Scenario ID format: TS-001, TS-002, ...
- Priority: High / Medium / Low
- Risk: describe the business impact if this scenario fails
- Cover: happy path, error conditions, edge cases, integration points, security, performance
- Minimum 8 scenarios, maximum 20
"""

    _SYSTEM_TESTCASES = """You are a Senior QA Engineer with 10+ years of experience.
Generate comprehensive test cases covering ALL five test types.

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

    _SYSTEM_RTM = """You are a Senior QA Engineer. Generate a Requirements Traceability Matrix (RTM).

Return a markdown table:
| Requirement ID | Requirement Description | Test Case IDs | Coverage Status |

Rules:
- Requirement ID: REQ-001, REQ-002, ...
- Test Case IDs: comma-separated list (e.g. TC-001, TC-002)
- Coverage Status: Covered / Partial / Not Covered
- Every acceptance criterion must map to at least one test case
- Add a summary row at the bottom with overall totals
"""

    _SYSTEM_COVERAGE = """You are a Senior QA Lead. Analyze the test coverage for the given user story.

Structure your response as:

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

    _SYSTEM_SUMMARY = """You are a QA Manager preparing an executive test summary.

Structure your response as:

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

    def __init__(self) -> None:
        api_key = os.getenv("OPENAI_API_KEY", "")
        if not api_key:
            raise EnvironmentError(
                "OPENAI_API_KEY is not set. Add it to your .env file."
            )
        self.client = OpenAI(api_key=api_key)
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o")

    def _chat(self, system: str, user: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.3,
            max_tokens=4096,
        )
        return response.choices[0].message.content or ""

    def generate_scenarios(self, story_context: str) -> str:
        return self._chat(
            self._SYSTEM_SCENARIOS,
            f"Generate test scenarios for the following user story:\n\n{story_context}",
        )

    def generate_test_cases(self, story_context: str) -> str:
        return self._chat(
            self._SYSTEM_TESTCASES,
            f"Generate comprehensive test cases for the following user story:\n\n{story_context}",
        )

    def generate_rtm(self, story_context: str, test_cases_output: str) -> str:
        prompt = (
            f"Create an RTM for the following user story and test cases.\n\n"
            f"## User Story\n{story_context}\n\n"
            f"## Generated Test Cases\n{test_cases_output}"
        )
        return self._chat(self._SYSTEM_RTM, prompt)

    def analyze_coverage(self, story_context: str, test_cases_output: str) -> str:
        prompt = (
            f"Analyze test coverage for the following user story and test cases.\n\n"
            f"## User Story\n{story_context}\n\n"
            f"## Test Cases\n{test_cases_output}"
        )
        return self._chat(self._SYSTEM_COVERAGE, prompt)

    def generate_summary(
        self,
        story_context: str,
        test_cases_output: str,
        coverage_output: str,
    ) -> str:
        prompt = (
            f"Generate a test summary report.\n\n"
            f"## User Story\n{story_context}\n\n"
            f"## Test Cases\n{test_cases_output}\n\n"
            f"## Coverage Analysis\n{coverage_output}"
        )
        return self._chat(self._SYSTEM_SUMMARY, prompt)
