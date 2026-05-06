from __future__ import annotations

from .models import (
    AgentPerformance,
    AnalysisResult,
    CampaignMetrics,
    ListStats,
    OutboundInterval,
    PauseStats,
    Recommendation,
)

WAIT_TARGET_SECONDS = 15
WAIT_CRITICAL_SECONDS = 20
LIST_HEALTH_TARGET_PCT = 1.0
TOXIC_RATE_PCT = 0.5
FRESHNESS_TARGET_NEW = 500
RECYCLE_NA_THRESHOLD = 10000


def _average(values: list[int]) -> float:
    return (sum(values) / len(values)) if values else 0.0


def _compute_ready_share(pause_rows: list[PauseStats]) -> float:
    if not pause_rows:
        return 0.0
    ready = sum(item.ready_seconds for item in pause_rows)
    total = sum(item.ready_seconds + item.pause_seconds + item.nonpause_seconds for item in pause_rows)
    return (ready / total) if total > 0 else 0.0


def evaluate_campaign(
    list_rows: list[ListStats],
    agent_rows: list[AgentPerformance],
    pause_rows: list[PauseStats],
    outbound_rows: list[OutboundInterval] | None = None,
) -> AnalysisResult:
    del outbound_rows  # Reserved for trend enrichments.
    recommendations: list[Recommendation] = []

    avg_wait = _average([row.wait_avg_seconds for row in agent_rows])
    ready_share = _compute_ready_share(pause_rows)

    active_lists = [item for item in list_rows if item.is_active]
    toxic_count = 0

    for item in active_lists:
        # Logic A: Toxic list finder
        if avg_wait > WAIT_CRITICAL_SECONDS and item.human_answer_pct < TOXIC_RATE_PCT:
            toxic_count += 1
            recommendations.append(
                Recommendation(
                    severity="CRITICAL",
                    action="DEACTIVATE",
                    list_id=item.list_id,
                    reason=(
                        f"Active list {item.list_id} has {item.human_answer_pct:.2f}% human answer "
                        f"while campaign wait is {avg_wait:.1f}s."
                    ),
                )
            )

        # Logic B: Recycle auditor
        if item.na_count > RECYCLE_NA_THRESHOLD and item.new_count == 0:
            recommendations.append(
                Recommendation(
                    severity="WARNING",
                    action="INCREASE_DELAY_7200S",
                    list_id=item.list_id,
                    reason=(
                        f"List {item.list_id} has NA={item.na_count} and NEW={item.new_count}; "
                        "increase NA recycle delay to 7200s."
                    ),
                )
            )

        # Freshness target checks
        if item.new_count < FRESHNESS_TARGET_NEW:
            recommendations.append(
                Recommendation(
                    severity="INFO",
                    action="MAINTAIN",
                    list_id=item.list_id,
                    reason=f"List {item.list_id} freshness is low (NEW={item.new_count}, target > {FRESHNESS_TARGET_NEW}).",
                )
            )

        if item.human_answer_pct <= LIST_HEALTH_TARGET_PCT:
            recommendations.append(
                Recommendation(
                    severity="INFO",
                    action="MAINTAIN",
                    list_id=item.list_id,
                    reason=(
                        f"List {item.list_id} health is below target "
                        f"({item.human_answer_pct:.2f}% <= {LIST_HEALTH_TARGET_PCT:.2f}%)."
                    ),
                )
            )

    # Logic C: Staffing vs Dialer
    if avg_wait > WAIT_TARGET_SECONDS and ready_share < 0.10:
        recommendations.append(
            Recommendation(
                severity="WARNING",
                action="MANAGEMENT_INTERVENTION",
                reason=(
                    f"High wait ({avg_wait:.1f}s) with low READY share ({ready_share:.1%}) suggests agent conduct issue."
                ),
            )
        )

    if not recommendations:
        recommendations.append(
            Recommendation(
                severity="INFO",
                action="MAINTAIN",
                reason="No critical issues found. Continue monitoring.",
            )
        )

    metrics = CampaignMetrics(
        average_wait_seconds=avg_wait,
        ready_share=ready_share,
        active_list_count=len(active_lists),
        toxic_list_count=toxic_count,
    )
    return AnalysisResult(metrics=metrics, recommendations=recommendations)


def campaign_status_color(metrics: CampaignMetrics) -> str:
    if metrics.average_wait_seconds > WAIT_CRITICAL_SECONDS or metrics.toxic_list_count > 0:
        return "red"
    if metrics.average_wait_seconds > WAIT_TARGET_SECONDS:
        return "goldenrod"
    return "green"
