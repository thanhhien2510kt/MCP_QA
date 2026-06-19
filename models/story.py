from __future__ import annotations

from typing import Optional, List
from pydantic import BaseModel, Field


class UserStory(BaseModel):
    issue_key: str
    summary: str
    description: Optional[str] = None
    acceptance_criteria: List[str] = Field(default_factory=list)
    labels: List[str] = Field(default_factory=list)
    priority: str = "Medium"
    status: str = ""
    assignee: Optional[str] = None
    reporter: Optional[str] = None
    story_points: Optional[float] = None
    epic_link: Optional[str] = None

    def to_context_string(self) -> str:
        lines: List[str] = [
            f"Issue Key: {self.issue_key}",
            f"Summary: {self.summary}",
            f"Priority: {self.priority}",
            f"Status: {self.status}",
        ]
        if self.assignee:
            lines.append(f"Assignee: {self.assignee}")
        if self.reporter:
            lines.append(f"Reporter: {self.reporter}")
        if self.labels:
            lines.append(f"Labels: {', '.join(self.labels)}")
        if self.story_points is not None:
            lines.append(f"Story Points: {self.story_points}")
        if self.epic_link:
            lines.append(f"Epic: {self.epic_link}")
        if self.description:
            lines.append(f"\nDescription:\n{self.description}")
        if self.acceptance_criteria:
            lines.append("\nAcceptance Criteria:")
            for i, ac in enumerate(self.acceptance_criteria, 1):
                lines.append(f"  {i}. {ac}")
        return "\n".join(lines)
