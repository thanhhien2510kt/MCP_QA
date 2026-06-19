from __future__ import annotations

from enum import Enum
from typing import List, Dict, Optional
from pydantic import BaseModel, Field


class Priority(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class TestType(str, Enum):
    POSITIVE = "Positive"
    NEGATIVE = "Negative"
    BOUNDARY = "Boundary"
    VALIDATION = "Validation"
    PERMISSION = "Permission"


class CoverageStatus(str, Enum):
    COVERED = "Covered"
    PARTIAL = "Partial"
    NOT_COVERED = "Not Covered"


class ReleaseReadiness(str, Enum):
    READY = "Ready"
    CONDITIONAL = "Conditional"
    NOT_READY = "Not Ready"


class TestStep(BaseModel):
    step_number: int
    action: str
    expected_result: str


class TestCase(BaseModel):
    tc_id: str
    title: str
    test_type: TestType
    preconditions: List[str] = Field(default_factory=list)
    test_steps: List[TestStep] = Field(default_factory=list)
    expected_result: str
    priority: Priority
    requirement_ref: str = ""


class TestScenario(BaseModel):
    scenario_id: str
    scenario: str
    priority: Priority
    risk: str


class RTMEntry(BaseModel):
    requirement_id: str
    requirement: str
    test_case_ids: List[str] = Field(default_factory=list)
    coverage_status: CoverageStatus


class RiskArea(BaseModel):
    area: str
    risk_level: str
    description: str


class CoverageAnalysis(BaseModel):
    issue_key: str
    total_requirements: int
    covered_requirements: int
    coverage_percentage: float
    missing_areas: List[str] = Field(default_factory=list)
    risk_areas: List[RiskArea] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class TestSummary(BaseModel):
    issue_key: str
    executive_summary: str
    coverage_percentage: float
    total_test_cases: int
    test_breakdown: Dict[str, int] = Field(default_factory=dict)
    risks: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    release_readiness: ReleaseReadiness
