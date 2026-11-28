import { AnalyzeResponse, FormatConfig, FormatResponse } from "./types";

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (data && typeof data.detail === "string") return data.detail;
  } catch {
    // fallback below
  }
  return `Lỗi máy chủ (mã ${res.status})`;
}

export async function fetchHealth(): Promise<{ status: string; engine: string; ttl_seconds: number }> {
  const res = await fetch("/api/health");
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function analyzeFile(file: File): Promise<AnalyzeResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/analyze", {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function loadSampleDocument(): Promise<AnalyzeResponse> {
  const res = await fetch("/api/sample", { method: "POST" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function formatDocument(jobId: string, config: FormatConfig): Promise<FormatResponse> {
  const res = await fetch("/api/format", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job_id: jobId, config }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function deleteJobNow(jobId: string): Promise<void> {
  await fetch(`/api/jobs/${jobId}`, { method: "DELETE" });
}
