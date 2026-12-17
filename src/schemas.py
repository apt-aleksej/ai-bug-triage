from typing import Literal
from pydantic import BaseModel, Field


BugCategory = Literal[
    "UI",
    "API/Backend",
    "Data/DB",
    "Environment",
    "Performance",
    "Security",
    "Other",
]

SeverityLevel = Literal["Critical", "High", "Medium", "Low"]


class BugAnalysis(BaseModel):
    summary: str = Field(
        description="Concise one-line ticket title summarizing the defect."
    )
    category: BugCategory = Field(
        description="Primary technical area of the bug."
    )
    severity: SeverityLevel = Field(
        description="Estimated severity based on user and system impact."
    )
    severity_rationale: str = Field(
        description="Brief 1-sentence justification for the chosen severity."
    )
    root_cause_hypothesis: str = Field(
        description="Most likely technical root cause inferred from the description and logs."
    )
    repro_steps: list[str] = Field(
        description="Draft step-by-step instructions to reproduce the issue."
    )
    suggested_owner: str = Field(
        description="Recommended team/role to investigate (e.g., Backend Team, DevOps, Frontend)."
    )