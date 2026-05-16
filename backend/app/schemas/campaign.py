from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CampaignBriefInput(BaseModel):
    brand_name: str = Field(min_length=2)
    product_name: str = Field(min_length=2)
    campaign_goal: str = Field(min_length=4)
    budget: int = Field(gt=0)
    platforms: list[str] = Field(min_length=1)
    target_niches: list[str] = Field(min_length=1)
    geographies: list[str] = Field(default_factory=list)
    tone: str = Field(min_length=3)
    deliverables: str = Field(min_length=3)
    campaign_window: str = Field(min_length=3)


class CampaignRunResponse(BaseModel):
    id: str
    status: str


class RunEventDTO(BaseModel):
    node_name: str
    status: str
    message: str
    metrics: dict


class CreatorResultDTO(BaseModel):
    creator_id: str
    handle: str
    display_name: str
    primary_niche: str
    platforms: dict
    fit_score: float
    tier_name: str
    offer_summary: dict
    why_selected: list[str]


class OutreachDraftDTO(BaseModel):
    id: str
    creator_id: str
    subject: str
    body: str
    personalization_references: list[str]
    staged_status: str


class AssetBriefDTO(BaseModel):
    id: str
    tier_name: str
    brief_payload: dict


class CampaignResultDTO(BaseModel):
    run_id: str
    status: str
    summary: dict
    creators: list[CreatorResultDTO]
    tiers: list[dict]
    outreach_drafts: list[OutreachDraftDTO]
    asset_briefs: list[AssetBriefDTO]
    quality_review: dict


class UpdateDraftInput(BaseModel):
    subject: str
    body: str


class UpdateAssetBriefInput(BaseModel):
    brief_payload: dict


class StageSendResponse(BaseModel):
    run_id: str
    staged_count: int
    status: Literal["staged"]

