from __future__ import annotations

from typing import Any, TypedDict


class WorkflowState(TypedDict, total=False):
    run_id: str
    brief: dict[str, Any]
    normalized_brief: dict[str, Any]
    candidate_ids: list[str]
    scored_candidates: list[dict[str, Any]]
    shortlisted: list[dict[str, Any]]
    tiers: list[dict[str, Any]]
    offers: list[dict[str, Any]]
    outreach_drafts: list[dict[str, Any]]
    asset_briefs: list[dict[str, Any]]
    quality_review: dict[str, Any]
    summary: dict[str, Any]

