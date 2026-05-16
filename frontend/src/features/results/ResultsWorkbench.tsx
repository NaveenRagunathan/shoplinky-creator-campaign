import type { CampaignResult } from "../../lib/types";

export function ResultsWorkbench({
  result,
  onStage,
  isStaging,
  stagedCount
}: {
  result: CampaignResult;
  onStage: () => Promise<void>;
  isStaging: boolean;
  stagedCount: number | null;
}) {
  const summary = result.summary ?? {};
  const brandName = String(summary.brand_name ?? "Brand");
  const productName = String(summary.product_name ?? "Product");
  const shortlistCount = Number(summary.shortlisted_creators ?? result.creators.length ?? 0);
  const budget = Number(summary.budget ?? 0);

  return (
    <section className="panel panel-results">
      <div className="results-hero">
        <div>
          <p className="section-kicker">Results</p>
          <h2>{brandName} campaign package</h2>
          <p className="subpanel-intro">
            A brand-facing shortlist, offer mix, and outreach package for {productName}.
          </p>
        </div>
        <div className="results-hero-actions">
          <button className="primary-button" onClick={onStage} disabled={isStaging}>
            {isStaging ? "Preparing Handoff..." : "Prepare Outreach Handoff"}
          </button>
          <p className="hero-note">
            This only marks approved drafts as ready for a downstream sending system.
          </p>
        </div>
      </div>

      <div className="results-overview">
        <article className="overview-tile">
          <span>Brand</span>
          <strong>{brandName}</strong>
        </article>
        <article className="overview-tile">
          <span>Product</span>
          <strong>{productName}</strong>
        </article>
        <article className="overview-tile">
          <span>Shortlist</span>
          <strong>{shortlistCount} creators</strong>
        </article>
        <article className="overview-tile">
          <span>Budget</span>
          <strong>${budget.toLocaleString()}</strong>
        </article>
        <article className="overview-tile">
          <span>Draft package</span>
          <strong>{result.outreach_drafts.length} outbound drafts</strong>
        </article>
        <article className="overview-tile">
          <span>Review</span>
          <strong>{result.quality_review.passed ? "QA passed" : "Needs review"}</strong>
        </article>
      </div>

      {stagedCount !== null ? (
        <div className="success-banner">
          {stagedCount} drafts are now marked ready for outbound handoff.
        </div>
      ) : null}

      <div className="results-grid">
        <div className="subpanel">
          <h3>Recommended creators</h3>
          <p className="subpanel-intro">The strongest creator matches for this campaign, ranked with offer shape and fit rationale.</p>
          <div className="creator-table">
            {result.creators.map((creator) => (
              <article className="creator-row" key={creator.creator_id}>
                <div className="creator-main">
                  <strong>{creator.display_name}</strong>
                  <p>{creator.handle} · {creator.primary_niche}</p>
                  <div className="reason-list">
                    {creator.why_selected.map((reason) => (
                      <span className="mini-tag" key={reason}>{reason}</span>
                    ))}
                  </div>
                </div>
                <div className="creator-side">
                  <span className="tag">{creator.tier_name}</span>
                  <span className="score">{creator.fit_score.toFixed(2)}</span>
                  <p>
                    ${String(creator.offer_summary.flat_fee ?? 0)} flat + {String(creator.offer_summary.commission_percent ?? 0)}%
                  </p>
                </div>
              </article>
            ))}
          </div>
        </div>

        <div className="subpanel">
          <h3>Investment mix</h3>
          <p className="subpanel-intro">How the package spreads spend across reach tiers and expected deliverable weight.</p>
          <div className="tier-stack">
            {result.tiers.map((tier) => (
              <article className="tier-card" key={String(tier.tier_name)}>
                <strong>{String(tier.tier_name)}</strong>
                <p>{String(tier.creator_count)} creators</p>
                <p>${String(tier.budget_allocation)} allocated</p>
                <p>
                  Fee range ${String((tier.fee_range as Record<string, unknown>)?.min ?? 0)} to
                  ${String((tier.fee_range as Record<string, unknown>)?.max ?? 0)}
                </p>
              </article>
            ))}
          </div>
        </div>

        <div className="subpanel full">
          <h3>Outreach preview</h3>
          <p className="subpanel-intro">Sample outbound messages the brand team can review before handoff.</p>
          <div className="draft-grid">
            {result.outreach_drafts.slice(0, 4).map((draft) => (
              <article className="draft-card" key={draft.id}>
                <p className="draft-subject">{draft.subject}</p>
                <p className="draft-body">{draft.body}</p>
                <div className="reason-list">
                  {draft.personalization_references.map((reference) => (
                    <span className="mini-tag" key={reference}>{reference}</span>
                  ))}
                </div>
              </article>
            ))}
          </div>
        </div>

        <div className="subpanel full">
          <h3>Creative direction</h3>
          <p className="subpanel-intro">Briefs by creator tier so the team can align on scope, tone, and approval rules.</p>
          <div className="brief-grid">
            {result.asset_briefs.map((brief) => (
              <article className="tier-card" key={brief.id}>
                <strong>{brief.tier_name}</strong>
                <p>{String(brief.brief_payload.summary ?? "")}</p>
              </article>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
