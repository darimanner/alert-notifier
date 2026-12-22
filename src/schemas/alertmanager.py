from typing import Literal

from pydantic import BaseModel, Field


class AlertmanagerAlert(BaseModel):
    status: Literal["firing", "resolved"]
    labels: dict[str, str] = {}
    annotations: dict[str, str] = {}

    def to_text(self) -> str:
        title = f"[{self.status.upper()}] {self.labels.get('alertname', 'Unnamed alert')}"
        if severity := self.labels.get("severity"):
            title += f" ({severity})"
        details = self.annotations.get("summary") or self.annotations.get("description")
        return f"{title}\n{details}" if details else title


class AlertmanagerGroup(BaseModel):
    alerts: list[AlertmanagerAlert] = Field(min_length=1)

    def to_text(self) -> str:
        return "\n\n".join(alert.to_text() for alert in self.alerts)
