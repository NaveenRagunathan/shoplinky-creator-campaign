function getApiBase() {
  const envBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
  if (envBase) return envBase;
  if (import.meta.env.DEV) return "http://localhost:8000/api";
  throw new Error("Missing VITE_API_BASE_URL for deployed frontend.");
}

const API_BASE = getApiBase();

export async function createCampaignRun(payload: Record<string, unknown>) {
  const response = await fetch(`${API_BASE}/campaign-runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) throw new Error("Failed to create campaign run");
  return response.json();
}

export async function getCampaignEvents(runId: string) {
  const response = await fetch(`${API_BASE}/campaign-runs/${runId}/events`);
  if (!response.ok) throw new Error("Failed to fetch campaign events");
  return response.json();
}

export async function getCampaignRun(runId: string) {
  const response = await fetch(`${API_BASE}/campaign-runs/${runId}`);
  if (!response.ok) throw new Error("Failed to fetch campaign run");
  return response.json();
}

export async function getCampaignResult(runId: string) {
  const response = await fetch(`${API_BASE}/campaign-runs/${runId}/results`);
  if (!response.ok) throw new Error("Failed to fetch campaign result");
  return response.json();
}

export async function stageSend(runId: string) {
  const response = await fetch(`${API_BASE}/campaign-runs/${runId}/stage-send`, {
    method: "POST"
  });
  if (!response.ok) throw new Error("Failed to stage send");
  return response.json();
}
