# Shoplinky Campaign Generator

> Turn a campaign brief into a reviewable creator marketing package — shortlist, budget split, outreach drafts, and tier briefs — in one automated workflow run.

---

## What It Does

Most creator campaign planning is manual: someone pulls a list of influencers, drafts outreach, guesses at budget splits, and writes briefs for each tier. This prototype replaces that grind with an agent-driven orchestration pipeline.

Submit a brief. The system scores creators, selects a shortlist, allocates budget by tier, drafts outreach, generates creative briefs, runs a quality check, and assembles the final package for review.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                        BROWSER                          │
│                                                         │
│   CampaignForm  ──submit──>  App.tsx                    │
│   ProgressView  <──poll───   (polling loop, 2s)         │
│   ResultsWorkbench <──────   (renders final package)    │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP (REST)
                       │ localhost:8000/api
┌──────────────────────▼──────────────────────────────────┐
│                    FastAPI Backend                       │
│                                                         │
│   POST /campaign-runs  ──────>  BackgroundTask          │
│   GET  /campaign-runs/{id}                              │
│   GET  /campaign-runs/{id}/events                       │
│   GET  /campaign-runs/{id}/results                      │
│   PATCH /outreach-drafts/{id}                           │
│   PATCH /asset-briefs/{id}                              │
│   POST /campaign-runs/{id}/stage-send                   │
│                                                         │
└──────────────────────┬──────────────────────────────────┘
                       │
         ┌─────────────▼─────────────┐
         │     LangGraph Workflow    │
         │   (StateGraph, 10 nodes)  │
         └─────────────┬─────────────┘
               ┌───────┴────────┐
               │                │
    ┌──────────▼──────┐  ┌──────▼──────────┐
    │  Anthropic API  │  │  SQLite via      │
    │  (JSON mode)    │  │  SQLModel        │
    └─────────────────┘  └─────────────────┘
```

---

## Orchestration Pipeline

The workflow is a directed acyclic graph with ten sequential nodes. Each node writes a `RunEvent` to the database so the frontend can poll live progress.

```
  Campaign Brief Input
         │
         ▼
  ┌─────────────────────┐
  │  1. Brief           │  Normalizes inputs, computes budget_band
  │     Normalization   │  (lean / mid / high)
  └──────────┬──────────┘
             │
             ▼
  ┌─────────────────────┐
  │  2. Candidate       │  Scores all creators in DB by niche,
  │     Retrieval       │  platform, and behavioral signals.
  └──────────┬──────────┘  Pulls top N as candidate pool.
             │
             ▼
  ┌─────────────────────┐
  │  3. Candidate       │  Sends creator profiles + campaign brief
  │     Scoring         │  to the LLM. Returns fit_score and
  └──────────┬──────────┘  recommended_tier per creator.
             │
             ▼
  ┌─────────────────────┐
  │  4. Shortlist       │  Sorts scored candidates by fit_score,
  │     Selection       │  picks top shortlist_size creators.
  └──────────┬──────────┘
             │
             ▼
  ┌─────────────────────┐
  │  5. Tier Planning   │  Buckets shortlisted creators into
  │                     │  micro / mid / macro tiers.
  └──────────┬──────────┘  Allocates budget by tier split.
             │
             ▼
  ┌─────────────────────┐
  │  6. Offer Planning  │  Calculates flat fee + commission %
  │                     │  per creator based on tier fee range
  └──────────┬──────────┘  and creator's own avg_fee range.
             │
             ▼
  ┌─────────────────────┐
  │  7. Outreach        │  LLM drafts a personalized subject +
  │     Generation      │  body per creator. References only
  └──────────┬──────────┘  supplied creator facts.
             │
             ▼
  ┌─────────────────────┐
  │  8. Asset Brief     │  LLM writes per-tier creative briefs:
  │     Generation      │  summary, deliverables, dos/don'ts,
  └──────────┬──────────┘  timeline, approval notes.
             │
             ▼
  ┌─────────────────────┐
  │  9. Quality Review  │  Checks every shortlisted creator has
  │                     │  both an outreach draft and an offer.
  └──────────┬──────────┘  Surfaces any gaps as review flags.
             │
             ▼
  ┌─────────────────────┐
  │ 10. Package         │  Writes final summary, marks run as
  │     Assembly        │  "completed". Frontend renders package.
  └─────────────────────┘
```

---

## Budget & Tier Model

```
Total campaign budget
        │
        ├── Micro tier  ─── 35% of budget  ─── $250–$600 flat fee   ─── 10% commission ─── 2 videos
        ├── Mid tier    ─── 40% of budget  ─── $900–$2,400 flat fee ─── 12% commission ─── 4 videos
        └── Macro tier  ─── 25% of budget  ─── $3,000–$6,000 flat   ─── 15% commission ─── 8 videos
```

Budget band thresholds:

| Band   | Budget range      |
|--------|-------------------|
| `lean` | under $7,500      |
| `mid`  | $7,500 – $14,999  |
| `high` | $15,000 and above |

---

## Creator Scoring (Retrieval Pass)

Before the LLM sees any creators, a deterministic retrieval pass ranks the full database and narrows to a candidate pool:

| Signal                        | Points         |
|-------------------------------|----------------|
| Primary niche matches brief   | +3.0 per match |
| Secondary niche matches brief | +1.2 per match |
| Platform overlap with brief   | +1.5 per match |
| Response speed score          | additive float |
| Availability score            | additive float |
| Conversion propensity score   | additive float |

Top `candidate_pool_size` creators pass to the LLM scoring step.

---

## Tech Stack

### Backend

| Layer          | Technology                          |
|----------------|-------------------------------------|
| API framework  | FastAPI 0.115+                      |
| Orchestration  | LangGraph 0.2+                      |
| LLM client     | Anthropic SDK 0.51+                 |
| ORM            | SQLModel (SQLAlchemy + Pydantic)    |
| Database       | SQLite (demo) / upgradeable         |
| Validation     | Pydantic 2.8+                       |
| Server         | Uvicorn                             |
| Python version | 3.11+                               |

### Frontend

| Layer          | Technology                          |
|----------------|-------------------------------------|
| Framework      | React 18 + TypeScript               |
| Build tool     | Vite                                |
| Forms          | react-hook-form + Zod               |
| API client     | Fetch (native)                      |

---

## Data Models

```
CampaignRun
  id, status, created_at, updated_at
  raw_brief, normalized_brief, final_summary
  runtime_metrics, error_payload

Creator
  id, handle, display_name
  primary_niche, secondary_niches[]
  platforms{}, geo_regions[], tone_tags[], brand_fit_tags[]
  avg_fee_min, avg_fee_max, commission_preference
  response_speed_score, availability_score, conversion_propensity_score
  audience_summary, promo_history_summary, profile_bio

CreatorRecentPost
  creator_id → Creator
  platform, post_type, content_summary
  theme_tags[], product_categories[]
  engagement_score, safety_flags[]

CampaignCandidate
  campaign_run_id → CampaignRun
  creator_id → Creator
  retrieval_score, fit_score
  score_breakdown{why_selected[], recommended_tier}
  selection_status (candidate | shortlisted)

CampaignTier
  campaign_run_id, tier_name (micro|mid|macro)
  creator_count, budget_allocation
  fee_range{min,max}, commission_range{min,max}
  deliverable_template{videos}

CreatorOffer
  campaign_run_id, creator_id, tier_name
  offer_payload{flat_fee, commission_percent, deliverables}
  rationale_payload{fit_score}

OutreachDraft
  campaign_run_id, creator_id
  subject, body
  personalization_references[]
  staged_status (draft | staged)

AssetBrief
  campaign_run_id, tier_name
  brief_payload{summary, deliverables, dos, donts, timeline, approval_notes}

RunEvent
  campaign_run_id, node_name, status
  message, metrics{}, completed_at

SendQueueItem
  campaign_run_id, creator_id
  payload_snapshot{subject, body}
  status (staged)
```

---

## API Reference

| Method  | Endpoint                                  | Description                                         |
|---------|-------------------------------------------|-----------------------------------------------------|
| `POST`  | `/api/campaign-runs`                      | Submit a brief, start the workflow in background    |
| `GET`   | `/api/campaign-runs/{id}`                 | Poll run status (`pending`, `running`, `completed`, `failed`) |
| `GET`   | `/api/campaign-runs/{id}/events`          | Fetch all workflow node events for live progress    |
| `GET`   | `/api/campaign-runs/{id}/results`         | Fetch the completed campaign package                |
| `PATCH` | `/api/outreach-drafts/{id}`               | Edit a draft subject or body before handoff         |
| `PATCH` | `/api/asset-briefs/{id}`                  | Edit a tier creative brief                          |
| `POST`  | `/api/campaign-runs/{id}/stage-send`      | Move approved drafts to the outbound send queue     |
| `GET`   | `/api/campaign-runs/{id}/staged-send`     | List items in the staged outbound queue             |

### Campaign Brief Input

```json
{
  "brand_name": "Patagonia",
  "product_name": "Fall Activewear",
  "campaign_goal": "Awareness and affiliate sales",
  "budget": 20000,
  "platforms": ["TikTok", "Instagram"],
  "target_niches": ["fitness", "outdoor"],
  "geographies": ["US", "Canada"],
  "tone": "authentic, eco-conscious, outdoor-focused",
  "deliverables": "short videos, story frames, lifestyle product mentions",
  "campaign_window": "4 weeks"
}
```

---

## Project Structure

```
shoplinky/
├── backend/
│   ├── app/
│   │   ├── main.py                        # FastAPI app boot, CORS, DB init, seed
│   │   ├── api/
│   │   │   └── routes.py                  # All REST endpoints
│   │   ├── models/
│   │   │   └── entities.py                # SQLModel table definitions
│   │   ├── schemas/
│   │   │   └── campaign.py                # Pydantic input/output DTOs
│   │   ├── db/
│   │   │   └── session.py                 # SQLite engine + session factory
│   │   ├── core/
│   │   │   └── config.py                  # Settings (env vars, shortlist sizes)
│   │   └── services/
│   │       ├── agents/
│   │       │   └── anthropic_client.py    # Anthropic JSON wrapper
│   │       ├── seed/
│   │       │   └── generator.py           # Demo creator dataset seeder
│   │       └── workflows/
│   │           ├── graph.py               # LangGraph 10-node orchestration
│   │           └── state.py               # WorkflowState TypedDict
│   ├── tests/
│   │   ├── test_api.py
│   │   └── test_seed.py
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   └── App.tsx                    # Root: submit, poll, state, render
│   │   ├── features/
│   │   │   ├── campaign/
│   │   │   │   └── CampaignForm.tsx       # Brief input form (react-hook-form + Zod)
│   │   │   ├── progress/
│   │   │   │   └── ProgressView.tsx       # Snake-layout execution flow + progress bar
│   │   │   ├── results/
│   │   │   │   └── ResultsWorkbench.tsx   # Full campaign package render
│   │   │   └── staging/
│   │   │       └── StagingQueue.tsx       # Outbound handoff queue view
│   │   └── lib/
│   │       ├── api.ts                     # Typed fetch helpers
│   │       └── types.ts                   # Shared TypeScript types
│   ├── index.html
│   ├── vite.config.ts
│   └── package.json
├── tests/
│   └── integration/
│       └── test_plan.md
└── render.yaml                            # Render deployment config
```

---

## Local Development

### Prerequisites

- Python 3.11+
- Node.js 18+
- An Anthropic API key

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn app.main:app --reload
```

Backend runs on `http://localhost:8000`. On first start it seeds the creator dataset automatically if the database is empty.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:5173`.

### Environment

Create `backend/.env`:

```bash
ANTHROPIC_API_KEY=your_key_here
ANTHROPIC_MODEL=claude-haiku-4-5-20251001
DATABASE_URL=sqlite:///./shoplinky.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

If `ANTHROPIC_API_KEY` is missing the workflow fails immediately by design. The prototype does not silently fake live model behavior.

For deployed frontends:

```bash
VITE_API_BASE_URL=https://your-backend-domain/api
```

---

## Running the Demo

```
1. Start backend    →  uvicorn app.main:app --reload
2. Start frontend   →  npm run dev
3. Open browser     →  http://localhost:5173
4. Fill the brief form (pre-filled with a Patagonia example)
5. Click "Generate Campaign"
6. Watch the execution flow tick through all 10 steps live
7. Review the assembled package:
     - Recommended creators   (ranked, with fit rationale)
     - Investment mix         (tier breakdown with budget allocation)
     - Outreach preview       (personalized subject + body per creator)
     - Creative direction     (per-tier asset briefs)
8. Click "Prepare Outreach Handoff" to stage drafts for sending
```

---

## What Makes a Strong Result

After the workflow completes, check these four areas:

| Area                  | What to look for                                                         |
|-----------------------|--------------------------------------------------------------------------|
| Recommended creators  | Selected handles match the requested niches and platforms                |
| Investment mix        | Budget split and fee ranges feel proportional to campaign size           |
| Outreach preview      | Messages reference creator-specific context, not generic copy            |
| Creative direction    | Tier briefs are usable by a brand or ops team without heavy editing      |

If all four areas are strong, the prototype is doing its job.

---

## Testing

### Backend unit tests

```bash
cd backend
.venv/bin/pytest -q
```

### Frontend build validation

```bash
cd frontend
npm run build
```

---

## Deployment

This repo is prepared for Render.

`render.yaml` defines a backend web service and a frontend static site.

**Backend service**

| Setting         | Value                                          |
|-----------------|------------------------------------------------|
| Root directory  | `backend`                                      |
| Build command   | `pip install .`                                |
| Start command   | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

**Frontend static site**

| Setting           | Value                      |
|-------------------|----------------------------|
| Root directory    | `frontend`                 |
| Build command     | `npm install && npm run build` |
| Publish directory | `dist`                     |

SQLite is fine for a demo but is not a durable production datastore on ephemeral hosting. Migrate to Postgres before any real workload.

---

## Current Limits

| Limit                          | Detail                                                            |
|--------------------------------|-------------------------------------------------------------------|
| Creator data is synthetic      | Seeded on startup — not a real creator marketplace               |
| Output quality varies          | Generation quality depends on the model response for the brief   |
| Persistence is local/ephemeral | SQLite resets on redeploy unless volume-mounted                  |
| No auth                        | Single-user demo, no workspace isolation                         |
| Workflow is sequential         | Optimized for clarity and observability, not parallel throughput |

All of these are intentional at this stage. The goal is to prove the interaction model and campaign packaging flow first.

---

## What's Next

- Move persistence from SQLite to Postgres
- Replace seeded creators with real marketplace retrieval
- Add auth and saved workspaces per brand team
- Support human-in-the-loop review and editing before outbound handoff
- Add analytics on shortlist quality, offer acceptance, and outreach response rates
- Separate brand-facing output from internal ops tooling more cleanly
