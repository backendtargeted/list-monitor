from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


Severity = Literal["INFO", "WARNING", "CRITICAL"]
RecommendationType = Literal[
    "DEACTIVATE",
    "INCREASE_DELAY_7200S",
    "MANAGEMENT_INTERVENTION",
    "NO_ACTION_INACTIVE",
    "MAINTAIN",
]


@dataclass
class ListStats:
    list_id: str
    name: str
    is_active: bool
    total_leads: int = 0
    human_answer_pct: float = 0.0
    na_count: int = 0
    new_count: int = 0


@dataclass
class AgentPerformance:
    agent_id: str
    user_group: str
    wait_avg_seconds: int


@dataclass
class PauseStats:
    agent_id: str
    user_group: str
    nonpause_seconds: int
    pause_seconds: int
    ready_seconds: int

    @property
    def ready_share(self) -> float:
        total = self.nonpause_seconds + self.pause_seconds
        return (self.ready_seconds / total) if total > 0 else 0.0


@dataclass
class OutboundInterval:
    interval: str
    total_calls: int
    no_answer_pct: float
    drop_pct: float


@dataclass
class CampaignMetrics:
    average_wait_seconds: float = 0.0
    ready_share: float = 0.0
    active_list_count: int = 0
    toxic_list_count: int = 0


@dataclass
class Recommendation:
    severity: Severity
    action: RecommendationType
    reason: str
    list_id: str | None = None


@dataclass
class AnalysisResult:
    metrics: CampaignMetrics
    recommendations: list[Recommendation] = field(default_factory=list)
