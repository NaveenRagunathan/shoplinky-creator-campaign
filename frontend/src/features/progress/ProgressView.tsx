import type { CampaignStatus, RunEvent } from "../../lib/types";

const stages = [
  { key: "brief_normalization", label: "Brief normalization" },
  { key: "candidate_retrieval", label: "Candidate retrieval" },
  { key: "candidate_scoring", label: "Candidate scoring" },
  { key: "shortlist_selection", label: "Shortlist selection" },
  { key: "tier_planning", label: "Tier planning" },
  { key: "offer_planning", label: "Offer planning" },
  { key: "outreach_generation", label: "Outreach generation" },
  { key: "asset_brief_generation", label: "Asset brief generation" },
  { key: "quality_review", label: "Quality review" },
  { key: "package_assembly", label: "Package assembly" }
];
const columns = 3;
const stageOrder = new Map(stages.map((stage, index) => [stage.key, index]));

function getStageState(index: number, events: RunEvent[], status: CampaignStatus) {
  const completedStages = new Set(
    events.filter((event) => event.status === "completed").map((event) => event.node_name)
  );
  const failedStages = new Set(
    events.filter((event) => event.status === "failed").map((event) => event.node_name)
  );
  const completedCount = stages.filter((stage) => completedStages.has(stage.key)).length;
  if (status === "idle") return "waiting";
  if (failedStages.has(stages[index].key)) return "failed";
  if (completedStages.has(stages[index].key)) return "completed";
  
  // The active step should track the completed events count to smoothly animate through the flow,
  // even if the backend signals 'completed' status before all events have been flushed to the UI.
  if (status !== "failed" && index === completedCount) return "active";
  
  return "waiting";
}

export function ProgressView({
  status,
  events
}: {
  status: CampaignStatus;
  events: RunEvent[];
}) {
  const orderedEvents = [...events].sort((left, right) => {
    const leftIndex = stageOrder.get(left.node_name) ?? 999;
    const rightIndex = stageOrder.get(right.node_name) ?? 999;
    return leftIndex - rightIndex;
  });
  const completedCount = stages.filter((stage) =>
    orderedEvents.some((event) => event.node_name === stage.key && event.status === "completed")
  ).length;
  // Use strictly the completed events count for the progress bar to avoid 100% jumping
  const progress = Math.round((completedCount / stages.length) * 100);

  return (
    <section className="panel">
      <div className="panel-header">
        <p className="section-kicker">Runtime</p>
        <h2>Execution flow</h2>
      </div>
      <div className="status-strip">
        <span className={`status-pill status-${status}`}>{status}</span>
        <span>
          {status === "idle" ? "Waiting for a campaign brief." : status === "completed" ? "Campaign package generated." : "Workflow in motion."}
        </span>
      </div>

      <div className="progress-shell">
        <div className="progress-meta">
          <strong>{status === "idle" ? "Ready to run" : `${progress}% complete`}</strong>
          <span>{completedCount} of {stages.length} workflow steps finished</span>
        </div>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${progress}%` }} />
        </div>
      </div>

      <div className="flow-path">
        {stages.map((stage, index) => {
          const event = orderedEvents.find((item) => item.node_name === stage.key);
          const state = getStageState(index, orderedEvents, status);
          const row = Math.floor(index / columns);
          const col = index % columns;
          const isLast = index === stages.length - 1;
          const horizontalClass =
            row % 2 === 0
              ? col < columns - 1 && !isLast
                ? "flow-link-right"
                : !isLast
                  ? "flow-link-down"
                  : ""
              : col > 0 && !isLast
                ? "flow-link-left"
                : !isLast
                  ? "flow-link-down"
                  : "";

          // For the snake layout to connect properly, if the last item is in an odd row
          // (which flows right-to-left visually), it needs to sit under the previous item at the right edge.
          const snakeAlignmentStyle = isLast && row % 2 !== 0 ? { gridColumn: columns } : {};

          return (
            <div className={`flow-step flow-step-${state} ${horizontalClass}`} key={stage.key} style={snakeAlignmentStyle}>
              <div className="flow-connector flow-connector-horizontal" />
              <div className="flow-connector flow-connector-vertical" />
              <div className="flow-node">
                <span className="flow-dot" />
                <span className="flow-index">{String(index + 1).padStart(2, "0")}</span>
              </div>
              <div className="flow-copy">
                <h3>{stage.label}</h3>
                <p>
                  {event?.message ??
                    (status === "idle"
                      ? "Waiting for campaign input."
                      : state === "active"
                        ? "Running now."
                        : "Queued for execution.")}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
