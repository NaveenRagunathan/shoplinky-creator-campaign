export type CampaignStatus = "idle" | "pending" | "running" | "completed" | "failed";

export type RunEvent = {
  node_name: string;
  status: string;
  message: string;
  metrics: Record<string, unknown>;
};

export type CampaignResult = {
  run_id: string;
  status: string;
  summary: Record<string, unknown>;
  creators: Array<{
    creator_id: string;
    handle: string;
    display_name: string;
    primary_niche: string;
    platforms: Record<string, { followers: number; engagement_rate: number }>;
    fit_score: number;
    tier_name: string;
    offer_summary: Record<string, unknown>;
    why_selected: string[];
  }>;
  tiers: Array<Record<string, unknown>>;
  outreach_drafts: Array<{
    id: string;
    creator_id: string;
    subject: string;
    body: string;
    personalization_references: string[];
    staged_status: string;
  }>;
  asset_briefs: Array<{
    id: string;
    tier_name: string;
    brief_payload: Record<string, unknown>;
  }>;
  quality_review: {
    passed: boolean;
    issues: string[];
  };
};
