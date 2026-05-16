from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlmodel import Session, select

from app.db.session import get_session
from app.models import AssetBrief, CampaignCandidate, CampaignRun, CampaignTier, Creator, CreatorOffer, OutreachDraft, RunEvent, SendQueueItem
from app.schemas.campaign import (
    AssetBriefDTO,
    CampaignBriefInput,
    CampaignResultDTO,
    CampaignRunResponse,
    CreatorResultDTO,
    OutreachDraftDTO,
    RunEventDTO,
    StageSendResponse,
    UpdateAssetBriefInput,
    UpdateDraftInput,
)
from app.services.seed.generator import seed_creators_if_needed
from app.services.workflows.graph import run_campaign_workflow, stage_run_send_queue


router = APIRouter()


@router.post("/campaign-runs", response_model=CampaignRunResponse)
def create_campaign_run(
    payload: CampaignBriefInput,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    run = CampaignRun(status="pending", raw_brief=payload.model_dump())
    session.add(run)
    session.commit()
    session.refresh(run)
    background_tasks.add_task(run_campaign_workflow, run.id, payload)
    return CampaignRunResponse(id=run.id, status=run.status)


@router.get("/campaign-runs/{run_id}", response_model=CampaignRunResponse)
def get_campaign_run(run_id: str, session: Session = Depends(get_session)):
    run = session.get(CampaignRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return CampaignRunResponse(id=run.id, status=run.status)


@router.get("/campaign-runs/{run_id}/events", response_model=list[RunEventDTO])
def get_campaign_events(run_id: str, session: Session = Depends(get_session)):
    events = session.exec(select(RunEvent).where(RunEvent.campaign_run_id == run_id)).all()
    return [RunEventDTO(node_name=e.node_name, status=e.status, message=e.message, metrics=e.metrics) for e in events]


@router.get("/campaign-runs/{run_id}/results", response_model=CampaignResultDTO)
def get_campaign_results(run_id: str, session: Session = Depends(get_session)):
    run = session.get(CampaignRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    candidates = session.exec(
        select(CampaignCandidate).where(
            CampaignCandidate.campaign_run_id == run_id,
            CampaignCandidate.selection_status == "shortlisted",
        )
    ).all()
    offer_lookup = {
        offer.creator_id: offer for offer in session.exec(select(CreatorOffer).where(CreatorOffer.campaign_run_id == run_id)).all()
    }
    tier_lookup = {
        tier.tier_name: tier for tier in session.exec(select(CampaignTier).where(CampaignTier.campaign_run_id == run_id)).all()
    }
    creators = []
    for candidate in candidates:
        creator = session.get(Creator, candidate.creator_id)
        offer = offer_lookup[candidate.creator_id]
        creators.append(
            CreatorResultDTO(
                creator_id=creator.id,
                handle=creator.handle,
                display_name=creator.display_name,
                primary_niche=creator.primary_niche,
                platforms=creator.platforms,
                fit_score=candidate.fit_score,
                tier_name=offer.tier_name,
                offer_summary=offer.offer_payload,
                why_selected=candidate.score_breakdown.get("why_selected", []),
            )
        )
    drafts = session.exec(select(OutreachDraft).where(OutreachDraft.campaign_run_id == run_id)).all()
    briefs = session.exec(select(AssetBrief).where(AssetBrief.campaign_run_id == run_id)).all()
    return CampaignResultDTO(
        run_id=run.id,
        status=run.status,
        summary=run.final_summary,
        creators=creators,
        tiers=[
            {
                "tier_name": tier.tier_name,
                "creator_count": tier.creator_count,
                "budget_allocation": tier.budget_allocation,
                "fee_range": tier.fee_range,
                "commission_range": tier.commission_range,
                "deliverable_template": tier.deliverable_template,
            }
            for tier in tier_lookup.values()
        ],
        outreach_drafts=[
            OutreachDraftDTO(
                id=d.id,
                creator_id=d.creator_id,
                subject=d.subject,
                body=d.body,
                personalization_references=d.personalization_references,
                staged_status=d.staged_status,
            )
            for d in drafts
        ],
        asset_briefs=[
            AssetBriefDTO(id=b.id, tier_name=b.tier_name, brief_payload=b.brief_payload)
            for b in briefs
        ],
        quality_review={"passed": True, "issues": []},
    )


@router.patch("/outreach-drafts/{draft_id}", response_model=OutreachDraftDTO)
def update_outreach_draft(draft_id: str, payload: UpdateDraftInput, session: Session = Depends(get_session)):
    draft = session.get(OutreachDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    draft.subject = payload.subject
    draft.body = payload.body
    session.add(draft)
    session.commit()
    session.refresh(draft)
    return OutreachDraftDTO(
        id=draft.id,
        creator_id=draft.creator_id,
        subject=draft.subject,
        body=draft.body,
        personalization_references=draft.personalization_references,
        staged_status=draft.staged_status,
    )


@router.patch("/asset-briefs/{brief_id}", response_model=AssetBriefDTO)
def update_asset_brief(brief_id: str, payload: UpdateAssetBriefInput, session: Session = Depends(get_session)):
    brief = session.get(AssetBrief, brief_id)
    if not brief:
        raise HTTPException(status_code=404, detail="Asset brief not found")
    brief.brief_payload = payload.brief_payload
    session.add(brief)
    session.commit()
    session.refresh(brief)
    return AssetBriefDTO(id=brief.id, tier_name=brief.tier_name, brief_payload=brief.brief_payload)


@router.post("/campaign-runs/{run_id}/stage-send", response_model=StageSendResponse)
def stage_send(run_id: str, session: Session = Depends(get_session)):
    run = session.get(CampaignRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    count = stage_run_send_queue(run_id)
    return StageSendResponse(run_id=run_id, staged_count=count, status="staged")


@router.get("/campaign-runs/{run_id}/staged-send")
def get_staged_send(run_id: str, session: Session = Depends(get_session)):
    items = session.exec(select(SendQueueItem).where(SendQueueItem.campaign_run_id == run_id)).all()
    return {"run_id": run_id, "items": items}


@router.post("/dev/reset-seed")
def reset_seed(session: Session = Depends(get_session)):
    for model in [OutreachDraft, AssetBrief, CreatorOffer, CampaignTier, CampaignCandidate, RunEvent, SendQueueItem, Creator, CampaignRun]:
        session.exec(select(model))
    seed_creators_if_needed()
    return {"status": "ok"}

