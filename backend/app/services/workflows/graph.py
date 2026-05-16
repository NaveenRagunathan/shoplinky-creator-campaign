from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from langgraph.graph import END, StateGraph
from sqlmodel import Session, select

from app.core.config import get_settings
from app.db.session import engine
from app.models import (
    AssetBrief,
    CampaignCandidate,
    CampaignRun,
    CampaignTier,
    Creator,
    CreatorOffer,
    CreatorRecentPost,
    OutreachDraft,
    RunEvent,
    SendQueueItem,
)
from app.schemas.campaign import CampaignBriefInput
from app.services.agents.anthropic_client import AnthropicJSONClient
from app.services.workflows.state import WorkflowState


SYSTEM_JSON = (
    "You are an expert campaign operations AI. "
    "Return valid JSON only. Do not wrap in markdown. "
    "Never invent creator facts outside the supplied records."
)


def _normalize_recommended_tier(raw_tier: str | None) -> str:
    if not raw_tier:
        return "mid"
    value = raw_tier.strip().lower()
    mapping = {
        "micro": "micro",
        "mid": "mid",
        "macro": "macro",
        "tier 1": "macro",
        "tier 2": "mid",
        "tier 3": "micro",
        "top tier": "macro",
        "upper tier": "macro",
        "middle tier": "mid",
        "entry tier": "micro",
    }
    return mapping.get(value, "mid")


def _event(session: Session, run_id: str, node: str, status: str, message: str, metrics: dict | None = None) -> None:
    session.add(
        RunEvent(
            campaign_run_id=run_id,
            node_name=node,
            status=status,
            message=message,
            metrics=metrics or {},
            completed_at=datetime.utcnow(),
        )
    )
    run = session.get(CampaignRun, run_id)
    if run:
        run.updated_at = datetime.utcnow()
        run.status = "running" if status not in {"failed", "completed"} else status
        session.add(run)
    session.commit()


def _creator_dict(session: Session, creator_id: str) -> dict[str, Any]:
    creator = session.get(Creator, creator_id)
    posts = session.exec(select(CreatorRecentPost).where(CreatorRecentPost.creator_id == creator_id)).all()
    return {
        "id": creator.id,
        "handle": creator.handle,
        "display_name": creator.display_name,
        "primary_niche": creator.primary_niche,
        "secondary_niches": creator.secondary_niches,
        "platforms": creator.platforms,
        "tone_tags": creator.tone_tags,
        "pricing": {"min": creator.avg_fee_min, "max": creator.avg_fee_max},
        "commission_preference": creator.commission_preference,
        "response_speed_score": creator.response_speed_score,
        "audience_summary": creator.audience_summary,
        "promo_history_summary": creator.promo_history_summary,
        "profile_bio": creator.profile_bio,
        "availability_score": creator.availability_score,
        "conversion_propensity_score": creator.conversion_propensity_score,
        "recent_posts": [
            {
                "platform": p.platform,
                "content_summary": p.content_summary,
                "theme_tags": p.theme_tags,
                "product_categories": p.product_categories,
                "engagement_score": p.engagement_score,
            }
            for p in posts
        ],
    }


def _normalize_brief_node(state: WorkflowState) -> WorkflowState:
    brief = state["brief"]
    normalized = {
        **brief,
        "shortlist_size": get_settings().shortlist_size,
        "candidate_pool_size": get_settings().candidate_pool_size,
        "budget_band": "high" if brief["budget"] >= 15000 else "mid" if brief["budget"] >= 7500 else "lean",
    }
    with Session(engine) as session:
        run = session.get(CampaignRun, state["run_id"])
        run.normalized_brief = normalized
        session.add(run)
        _event(session, state["run_id"], "brief_normalization", "completed", "Campaign brief normalized.")
    state["normalized_brief"] = normalized
    return state


def _candidate_retrieval_node(state: WorkflowState) -> WorkflowState:
    brief = state["normalized_brief"]
    target_niches = set(n.lower() for n in brief["target_niches"])
    platforms = set(p.lower() for p in brief["platforms"])
    with Session(engine) as session:
        creators = session.exec(select(Creator)).all()
        ranked: list[tuple[str, float]] = []
        for creator in creators:
            score = 0.0
            if creator.primary_niche.lower() in target_niches:
                score += 3.0
            score += len(target_niches.intersection({n.lower() for n in creator.secondary_niches})) * 1.2
            creator_platforms = {name.lower() for name in creator.platforms.keys()}
            score += len(platforms.intersection(creator_platforms)) * 1.5
            score += creator.response_speed_score + creator.availability_score + creator.conversion_propensity_score
            ranked.append((creator.id, score))
        ranked.sort(key=lambda item: item[1], reverse=True)
        candidate_ids = [creator_id for creator_id, _ in ranked[: brief["candidate_pool_size"]]]
        _event(session, state["run_id"], "candidate_retrieval", "completed", "Candidate pool retrieved.", {"count": len(candidate_ids)})
    state["candidate_ids"] = candidate_ids
    return state


def _candidate_scoring_node(state: WorkflowState) -> WorkflowState:
    brief = state["normalized_brief"]
    with Session(engine) as session:
        creators = [_creator_dict(session, creator_id) for creator_id in state["candidate_ids"]]
    llm = AnthropicJSONClient()
    prompt = json_dump(
        {
            "campaign": brief,
            "creators": creators,
            "task": (
                "Score each creator for the campaign and return JSON: "
                "{scores:[{creator_id, fit_score, why_selected:[...], recommended_tier}]}. "
                "Use at most 2 short why_selected reasons per creator. "
                "recommended_tier must be exactly one of: micro, mid, macro."
            ),
        }
    )
    result = llm.generate_json(SYSTEM_JSON, prompt)
    scored = []
    for item in result["scores"]:
        normalized_item = {
            **item,
            "recommended_tier": _normalize_recommended_tier(item.get("recommended_tier")),
        }
        scored.append(normalized_item)
    with Session(engine) as session:
        for item in scored:
            session.add(
                CampaignCandidate(
                    campaign_run_id=state["run_id"],
                    creator_id=item["creator_id"],
                    retrieval_score=item["fit_score"],
                    fit_score=item["fit_score"],
                    score_breakdown={"why_selected": item["why_selected"], "recommended_tier": item["recommended_tier"]},
                    selection_status="scored",
                )
            )
        _event(session, state["run_id"], "candidate_scoring", "completed", "Candidates scored with LLM.", {"count": len(scored)})
        session.commit()
    state["scored_candidates"] = scored
    return state


def _shortlist_selection_node(state: WorkflowState) -> WorkflowState:
    shortlisted = sorted(state["scored_candidates"], key=lambda item: item["fit_score"], reverse=True)[: state["normalized_brief"]["shortlist_size"]]
    with Session(engine) as session:
        for item in shortlisted:
            candidate = session.exec(
                select(CampaignCandidate).where(
                    CampaignCandidate.campaign_run_id == state["run_id"],
                    CampaignCandidate.creator_id == item["creator_id"],
                )
            ).first()
            if candidate:
                candidate.selection_status = "shortlisted"
                session.add(candidate)
        _event(session, state["run_id"], "shortlist_selection", "completed", "Shortlist assembled.", {"count": len(shortlisted)})
        session.commit()
    state["shortlisted"] = shortlisted
    return state


def _tier_planning_node(state: WorkflowState) -> WorkflowState:
    counts = defaultdict(int)
    for item in state["shortlisted"]:
        counts[item["recommended_tier"]] += 1
    budget = state["normalized_brief"]["budget"]
    split = {"micro": 0.35, "mid": 0.4, "macro": 0.25}
    tiers = []
    with Session(engine) as session:
        for tier_name in ["micro", "mid", "macro"]:
            allocation = int(budget * split[tier_name])
            fee_range = {
                "micro": {"min": 250, "max": 600},
                "mid": {"min": 900, "max": 2400},
                "macro": {"min": 3000, "max": 6000},
            }[tier_name]
            tier = {
                "tier_name": tier_name,
                "creator_count": counts[tier_name],
                "budget_allocation": allocation,
                "fee_range": fee_range,
                "commission_range": {"min": 8, "max": 18},
                "deliverable_template": {"videos": 2 if tier_name == "micro" else 4 if tier_name == "mid" else 8},
            }
            tiers.append(tier)
            session.add(
                CampaignTier(
                    campaign_run_id=state["run_id"],
                    tier_name=tier_name,
                    creator_count=tier["creator_count"],
                    budget_allocation=allocation,
                    fee_range=fee_range,
                    commission_range=tier["commission_range"],
                    deliverable_template=tier["deliverable_template"],
                )
            )
        _event(session, state["run_id"], "tier_planning", "completed", "Tier strategy built.")
        session.commit()
    state["tiers"] = tiers
    return state


def _offer_planning_node(state: WorkflowState) -> WorkflowState:
    tier_lookup = {tier["tier_name"]: tier for tier in state["tiers"]}
    offers = []
    with Session(engine) as session:
        for item in state["shortlisted"]:
            tier = tier_lookup[item["recommended_tier"]]
            creator = session.get(Creator, item["creator_id"])
            offer = {
                "creator_id": creator.id,
                "tier_name": item["recommended_tier"],
                "flat_fee": min(max(creator.avg_fee_min, tier["fee_range"]["min"]), tier["fee_range"]["max"]),
                "commission_percent": 10 if item["recommended_tier"] == "micro" else 12 if item["recommended_tier"] == "mid" else 15,
                "deliverables": tier["deliverable_template"],
            }
            offers.append(offer)
            session.add(
                CreatorOffer(
                    campaign_run_id=state["run_id"],
                    creator_id=creator.id,
                    tier_name=item["recommended_tier"],
                    offer_payload=offer,
                    rationale_payload={"fit_score": item["fit_score"]},
                )
            )
        _event(session, state["run_id"], "offer_planning", "completed", "Offers prepared.", {"count": len(offers)})
        session.commit()
    state["offers"] = offers
    return state


def _outreach_generation_node(state: WorkflowState) -> WorkflowState:
    llm = AnthropicJSONClient()
    with Session(engine) as session:
        creator_records = [_creator_dict(session, item["creator_id"]) for item in state["shortlisted"]]
    prompt = json_dump(
        {
            "campaign": state["normalized_brief"],
            "creators": creator_records,
            "offers": state["offers"],
            "task": (
                "Return JSON: {drafts:[{creator_id, subject, body, personalization_references:[...] }]} "
                "Each draft must reference only provided creator facts. "
                "Keep each subject under 10 words, each body under 120 words, and use at most 2 personalization references."
            ),
        }
    )
    result = llm.generate_json(SYSTEM_JSON, prompt)
    drafts = result["drafts"]
    with Session(engine) as session:
        for item in drafts:
            session.add(
                OutreachDraft(
                    campaign_run_id=state["run_id"],
                    creator_id=item["creator_id"],
                    subject=item["subject"],
                    body=item["body"],
                    personalization_references=item["personalization_references"],
                    review_flags=[],
                )
            )
        _event(session, state["run_id"], "outreach_generation", "completed", "Outreach drafts generated.", {"count": len(drafts)})
        session.commit()
    state["outreach_drafts"] = drafts
    return state


def _asset_brief_generation_node(state: WorkflowState) -> WorkflowState:
    llm = AnthropicJSONClient()
    prompt = json_dump(
        {
            "campaign": state["normalized_brief"],
            "tiers": state["tiers"],
            "task": "Return JSON: {briefs:[{tier_name, brief_payload:{summary, deliverables, dos, donts, timeline, approval_notes}}]}",
        }
    )
    result = llm.generate_json(SYSTEM_JSON, prompt)
    briefs = result["briefs"]
    with Session(engine) as session:
        for item in briefs:
            session.add(
                AssetBrief(
                    campaign_run_id=state["run_id"],
                    tier_name=item["tier_name"],
                    brief_payload=item["brief_payload"],
                )
            )
        _event(session, state["run_id"], "asset_brief_generation", "completed", "Tier briefs generated.", {"count": len(briefs)})
        session.commit()
    state["asset_briefs"] = briefs
    return state


def _quality_review_node(state: WorkflowState) -> WorkflowState:
    references = {item["creator_id"]: item["personalization_references"] for item in state["outreach_drafts"]}
    issues: list[str] = []
    offer_map = {offer["creator_id"]: offer for offer in state["offers"]}
    for item in state["shortlisted"]:
        if item["creator_id"] not in references:
            issues.append(f"Missing outreach draft for {item['creator_id']}")
        if item["creator_id"] not in offer_map:
            issues.append(f"Missing offer for {item['creator_id']}")
    review = {"passed": not issues, "issues": issues}
    with Session(engine) as session:
        _event(session, state["run_id"], "quality_review", "completed", "Quality review complete.", {"issues": len(issues)})
    state["quality_review"] = review
    return state


def _package_assembly_node(state: WorkflowState) -> WorkflowState:
    summary = {
        "brand_name": state["normalized_brief"]["brand_name"],
        "product_name": state["normalized_brief"]["product_name"],
        "shortlisted_creators": len(state["shortlisted"]),
        "budget": state["normalized_brief"]["budget"],
    }
    with Session(engine) as session:
        run = session.get(CampaignRun, state["run_id"])
        run.final_summary = summary
        run.status = "completed"
        session.add(run)
        _event(session, state["run_id"], "package_assembly", "completed", "Campaign package assembled.")
        session.commit()
    state["summary"] = summary
    return state


def run_campaign_workflow(run_id: str, brief: CampaignBriefInput) -> None:
    try:
        workflow = StateGraph(WorkflowState)
        workflow.add_node("brief_normalization", _normalize_brief_node)
        workflow.add_node("candidate_retrieval", _candidate_retrieval_node)
        workflow.add_node("candidate_scoring", _candidate_scoring_node)
        workflow.add_node("shortlist_selection", _shortlist_selection_node)
        workflow.add_node("tier_planning", _tier_planning_node)
        workflow.add_node("offer_planning", _offer_planning_node)
        workflow.add_node("outreach_generation", _outreach_generation_node)
        workflow.add_node("asset_brief_generation", _asset_brief_generation_node)
        workflow.add_node("quality_review", _quality_review_node)
        workflow.add_node("package_assembly", _package_assembly_node)
        workflow.set_entry_point("brief_normalization")
        workflow.add_edge("brief_normalization", "candidate_retrieval")
        workflow.add_edge("candidate_retrieval", "candidate_scoring")
        workflow.add_edge("candidate_scoring", "shortlist_selection")
        workflow.add_edge("shortlist_selection", "tier_planning")
        workflow.add_edge("tier_planning", "offer_planning")
        workflow.add_edge("offer_planning", "outreach_generation")
        workflow.add_edge("outreach_generation", "asset_brief_generation")
        workflow.add_edge("asset_brief_generation", "quality_review")
        workflow.add_edge("quality_review", "package_assembly")
        workflow.add_edge("package_assembly", END)
        graph = workflow.compile()
        graph.invoke({"run_id": run_id, "brief": brief.model_dump()})
    except Exception as exc:
        with Session(engine) as session:
            run = session.get(CampaignRun, run_id)
            if run:
                run.status = "failed"
                run.error_payload = {"message": str(exc)}
                run.updated_at = datetime.utcnow()
                session.add(run)
                _event(session, run_id, "workflow", "failed", f"Workflow failed: {exc}")
                session.commit()


def stage_run_send_queue(run_id: str) -> int:
    with Session(engine) as session:
        drafts = session.exec(select(OutreachDraft).where(OutreachDraft.campaign_run_id == run_id)).all()
        count = 0
        for draft in drafts:
            if draft.staged_status == "staged":
                continue
            draft.staged_status = "staged"
            session.add(draft)
            session.add(
                SendQueueItem(
                    campaign_run_id=run_id,
                    creator_id=draft.creator_id,
                    payload_snapshot={"subject": draft.subject, "body": draft.body},
                )
            )
            count += 1
        _event(session, run_id, "stage_for_send", "completed", "Drafts moved to staged outbound queue.", {"count": count})
        session.commit()
        return count


def json_dump(payload: dict[str, Any]) -> str:
    import json

    return json.dumps(payload, indent=2)
