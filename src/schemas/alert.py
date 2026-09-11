from enum import StrEnum

from pydantic import BaseModel, Field


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Alert(BaseModel):
    title: str = Field(min_length=1, max_length=256)
    message: str = Field(default="", max_length=3500)
    severity: Severity = Severity.INFO
    source: str | None = Field(default=None, max_length=128)

    def to_text(self) -> str:
        parts = [f"[{self.severity.upper()}] {self.title}", self.message]
        if self.source:
            parts.append(f"Source: {self.source}")
        return "\n".join(part for part in parts if part)
