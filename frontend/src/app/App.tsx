import { useEffect, useRef, useState } from "react";
import { CampaignForm } from "../features/campaign/CampaignForm";
import { ProgressView } from "../features/progress/ProgressView";
import { ResultsWorkbench } from "../features/results/ResultsWorkbench";
import { createCampaignRun, getCampaignEvents, getCampaignResult, getCampaignRun, stageSend } from "../lib/api";
import type { CampaignResult, CampaignStatus, RunEvent } from "../lib/types";

export function App() {
  const [runId, setRunId] = useState<string | null>(null);
  const [status, setStatus] = useState<CampaignStatus>("idle");
  const [result, setResult] = useState<CampaignResult | null>(null);
  const [stagedCount, setStagedCount] = useState<number | null>(null);
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isStaging, setIsStaging] = useState(false);
  const pollRef = useRef<number | null>(null);
  const requestVersionRef = useRef(0);

  const hasRenderableResult = (payload: CampaignResult | null) =>
    Boolean(
      payload &&
      typeof payload.summary?.brand_name === "string" &&
      typeof payload.summary?.product_name === "string" &&
      (payload.creators?.length ?? 0) > 0
    );

  const stopPolling = () => {
    if (pollRef.current !== null) {
      window.clearTimeout(pollRef.current);
      pollRef.current = null;
    }
  };

  const pollRun = async (currentRunId: string, version: number) => {
    try {
      const [current, currentEvents] = await Promise.all([
        getCampaignRun(currentRunId),
        getCampaignEvents(currentRunId)
      ]);

      if (requestVersionRef.current !== version) return;

      setStatus(current.status as CampaignStatus);
      setEvents(currentEvents);

      if (current.status === "completed") {
        const completedResult = await getCampaignResult(currentRunId);
        if (requestVersionRef.current !== version) return;
        if (hasRenderableResult(completedResult)) {
          setResult(completedResult);
          stopPolling();
          return;
        }
      }

      if (current.status === "failed") {
        stopPolling();
        setSubmitError("The workflow failed before packaging results. Check the backend logs and rerun the campaign.");
        return;
      }

      pollRef.current = window.setTimeout(() => {
        void pollRun(currentRunId, version);
      }, 2000);
    } catch {
      if (requestVersionRef.current !== version) return;
      stopPolling();
      setSubmitError("The app lost contact with the backend while polling the run.");
    }
  };

  const handleSubmit = async (payload: Record<string, unknown>) => {
    stopPolling();
    requestVersionRef.current += 1;
    setStatus("pending");
    setRunId(null);
    setSubmitError(null);
    setResult(null);
    setEvents([]);
    setStagedCount(null);
    setIsStaging(false);

    try {
      const run = await createCampaignRun(payload);
      setRunId(run.id);
      void pollRun(run.id, requestVersionRef.current);
    } catch {
      setStatus("failed");
      setSubmitError(
        "The frontend could not reach the API. In local dev, confirm the backend is running on localhost:8000. In production, set VITE_API_BASE_URL to the public backend /api URL."
      );
    }
  };

  const handleStage = async () => {
    if (!runId || !result) return;
    try {
      setIsStaging(true);
      const response = await stageSend(runId);
      setStagedCount(response.staged_count);
    } catch {
      setSubmitError("Failed to stage the outbound queue.");
    } finally {
      setIsStaging(false);
    }
  };

  useEffect(() => {
    if (status !== "completed" || !runId || hasRenderableResult(result)) return;
    pollRef.current = window.setTimeout(() => {
      void pollRun(runId, requestVersionRef.current);
    }, 1200);
  }, [runId, status, result]);

  return (
    <div className="app-shell">
      <header className="hero-shell">
        <nav className="top-nav">
          <div className="brand-mark">Shoplinky</div>
          <div className="nav-links">
            <span>For Brands</span>
            <span>For Creators</span>
            <span>For Agencies</span>
          </div>
          <button className="ghost-button">Campaign Lab</button>
        </nav>
        <section className="hero-copy">
          <p className="eyebrow">Agentic campaign generation</p>
          <h1>
            Build creator campaigns.
            <br />
            <span>Skip the manual grind.</span>
          </h1>
          <p className="lede">
            Real orchestration, real LLM generation, grounded creator data, and a reviewable outbound package.
          </p>
        </section>
      </header>

      <main className="main-grid">
        <CampaignForm onSubmit={handleSubmit} />
        {submitError ? <div className="error-banner">{submitError}</div> : null}
        <ProgressView status={status} events={events} />
        {hasRenderableResult(result) ? (
          <ResultsWorkbench
            result={result as CampaignResult}
            onStage={handleStage}
            isStaging={isStaging}
            stagedCount={stagedCount}
          />
        ) : null}
      </main>
    </div>
  );
}
