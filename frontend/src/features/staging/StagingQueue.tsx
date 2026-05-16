export function StagingQueue({ stagedCount, runId }: { stagedCount: number; runId: string }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <p className="section-kicker">Send Queue</p>
        <h2>Outbound handoff prepared</h2>
      </div>
      <p className="subpanel-intro">
        This is the holding area for approved drafts before a real sending system would deliver them.
      </p>
      <div className="summary-band">
        <div>
          <span>Run</span>
          <strong>{runId}</strong>
        </div>
        <div>
          <span>Queued drafts</span>
          <strong>{stagedCount}</strong>
        </div>
      </div>
    </section>
  );
}
