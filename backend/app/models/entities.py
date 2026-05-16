from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


def json_field(default: Any):
    return Field(default=default, sa_column=Column(JSON))


class CampaignRun(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    status: str = Field(default="pending", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    raw_brief: dict[str, Any] = json_field(default={})
    normalized_brief: dict[str, Any] = json_field(default={})
    final_summary: dict[str, Any] = json_field(default={})
    runtime_metrics: dict[str, Any] = json_field(default={})
    error_payload: dict[str, Any] = json_field(default={})


class Creator(SQLModel, table=True):
    id: str = Field(primary_key=True)
    handle: str
    display_name: str
    primary_niche: str
    secondary_niches: list[str] = json_field(default=[])
    platforms: dict[str, dict[str, float | int]] = json_field(default={})
    geo_regions: list[str] = json_field(default=[])
    tone_tags: list[str] = json_field(default=[])
    brand_fit_tags: list[str] = json_field(default=[])
    avg_fee_min: int
    avg_fee_max: int
    commission_preference: str
    response_speed_score: float
    audience_summary: str
    promo_history_summary: str
    profile_bio: str
    availability_score: float
    conversion_propensity_score: float
    brand_safety_flags: list[str] = json_field(default=[])


class CreatorRecentPost(SQLModel, table=True):
    id: str = Field(primary_key=True)
    creator_id: str = Field(index=True)
    platform: str
    post_date: str
    post_type: str
    content_summary: str
    theme_tags: list[str] = json_field(default=[])
    product_categories: list[str] = json_field(default=[])
    engagement_score: float
    safety_flags: list[str] = json_field(default=[])


class CampaignCandidate(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_run_id: str = Field(index=True)
    creator_id: str = Field(index=True)
    retrieval_score: float
    fit_score: float
    score_breakdown: dict[str, Any] = json_field(default={})
    selection_status: str = Field(default="candidate")


class CampaignTier(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_run_id: str = Field(index=True)
    tier_name: str
    creator_count: int
    budget_allocation: int
    fee_range: dict[str, Any] = json_field(default={})
    commission_range: dict[str, Any] = json_field(default={})
    deliverable_template: dict[str, Any] = json_field(default={})


class CreatorOffer(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_run_id: str = Field(index=True)
    creator_id: str = Field(index=True)
    tier_name: str
    offer_payload: dict[str, Any] = json_field(default={})
    rationale_payload: dict[str, Any] = json_field(default={})


class OutreachDraft(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_run_id: str = Field(index=True)
    creator_id: str = Field(index=True)
    subject: str
    body: str
    personalization_references: list[str] = json_field(default=[])
    review_flags: list[str] = json_field(default=[])
    staged_status: str = Field(default="draft")


class AssetBrief(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_run_id: str = Field(index=True)
    tier_name: str
    brief_payload: dict[str, Any] = json_field(default={})


class RunEvent(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_run_id: str = Field(index=True)
    node_name: str
    status: str
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    metrics: dict[str, Any] = json_field(default={})
    message: str = ""


class SendQueueItem(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_run_id: str = Field(index=True)
    creator_id: str = Field(index=True)
    staged_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = Field(default="staged")
    payload_snapshot: dict[str, Any] = json_field(default={})

