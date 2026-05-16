from __future__ import annotations

from random import Random
from uuid import uuid4

from sqlmodel import Session, select

from app.core.config import get_settings
from app.db.session import engine
from app.models import Creator, CreatorRecentPost


NICHES = {
    "fashion": ["streetwear", "capsule wardrobe", "office fits"],
    "beauty": ["skincare", "makeup tutorials", "clean beauty"],
    "fitness": ["strength training", "running", "home workouts"],
    "outdoor": ["hiking", "trail gear", "camping tips"],
    "parenting": ["toddler routines", "family wellness", "mom hacks"],
    "food": ["easy meals", "high-protein recipes", "cafe guides"],
    "lifestyle": ["daily routines", "apartment edits", "productivity"],
    "tech accessories": ["desk setups", "mobile gear", "creator tools"],
}

TONES = [
    "authentic",
    "playful",
    "educational",
    "minimal",
    "premium",
    "eco-conscious",
    "high-energy",
    "calm",
]
PLATFORMS = ["TikTok", "Instagram", "YouTube"]
GEOS = ["US", "UK", "Canada", "Australia", "Germany", "India"]
FIRST_NAMES = [
    "Maya", "Ava", "Noah", "Lena", "Zoe", "Mia", "Aria", "Ethan", "Theo", "Ivy",
    "Nina", "Olive", "Jules", "Sage", "Kai", "Tara", "Nora", "Jade", "Milan", "Rhea",
]


def _creator_record(rng: Random, index: int) -> tuple[Creator, list[CreatorRecentPost]]:
    niche = list(NICHES.keys())[index % len(NICHES)]
    sub = NICHES[niche]
    name = f"{FIRST_NAMES[index % len(FIRST_NAMES)]} {chr(65 + (index % 26))}."
    handle_root = name.lower().replace(" ", "").replace(".", "")
    platforms = {}
    total_base = rng.randint(8_000, 350_000)
    for platform in rng.sample(PLATFORMS, k=rng.randint(1, 3)):
        followers = max(3_000, int(total_base * rng.uniform(0.4, 1.1)))
        platforms[platform] = {
            "followers": followers,
            "engagement_rate": round(rng.uniform(1.4, 8.5), 2),
        }

    creator = Creator(
        id=f"creator-{index+1}",
        handle=f"@{handle_root}{index+1}",
        display_name=name,
        primary_niche=niche,
        secondary_niches=rng.sample(sub, k=min(2, len(sub))),
        platforms=platforms,
        geo_regions=rng.sample(GEOS, k=rng.randint(1, 2)),
        tone_tags=rng.sample(TONES, k=3),
        brand_fit_tags=[niche, *rng.sample(["UGC", "affiliate", "storytelling", "conversion"], k=2)],
        avg_fee_min=rng.randint(150, 1500),
        avg_fee_max=rng.randint(1500, 6000),
        commission_preference=rng.choice(["flat+affiliate", "affiliate-heavy", "flat-fee-first"]),
        response_speed_score=round(rng.uniform(0.3, 0.98), 2),
        audience_summary=f"{niche} creator with strong traction around {', '.join(rng.sample(sub, k=2))}.",
        promo_history_summary=f"Past campaigns in {niche}, wellness, and direct-response affiliate launches.",
        profile_bio=f"Creator focused on {', '.join(rng.sample(sub, k=2))} for a {rng.choice(['loyal', 'high-intent', 'community-led'])} audience.",
        availability_score=round(rng.uniform(0.35, 0.97), 2),
        conversion_propensity_score=round(rng.uniform(0.4, 0.94), 2),
        brand_safety_flags=[],
    )

    posts: list[CreatorRecentPost] = []
    for post_idx in range(6):
        theme = rng.choice(sub)
        platform = rng.choice(list(platforms.keys()))
        posts.append(
            CreatorRecentPost(
                id=str(uuid4()),
                creator_id=creator.id,
                platform=platform,
                post_date=f"2026-0{rng.randint(1,5)}-{rng.randint(10,28)}",
                post_type=rng.choice(["short_video", "carousel", "story", "long_video"]),
                content_summary=f"{theme} post featuring {rng.choice(['routine breakdowns', 'product comparisons', 'creator commentary', 'day-in-the-life storytelling'])}.",
                theme_tags=[theme, niche],
                product_categories=[niche, rng.choice(["apparel", "supplements", "skincare", "gear", "home"])],
                engagement_score=round(rng.uniform(0.25, 0.99), 2),
                safety_flags=[],
            )
        )
    return creator, posts


def seed_creators_if_needed() -> None:
    settings = get_settings()
    with Session(engine) as session:
        existing = session.exec(select(Creator)).first()
        if existing:
            return
        rng = Random(24)
        creators: list[Creator] = []
        posts: list[CreatorRecentPost] = []
        for idx in range(settings.seed_size):
            creator, creator_posts = _creator_record(rng, idx)
            creators.append(creator)
            posts.extend(creator_posts)
        session.add_all(creators)
        session.add_all(posts)
        session.commit()

