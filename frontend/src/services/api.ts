const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getWsBaseUrl(): string {
  if (API_BASE.startsWith("https://")) {
    return API_BASE.replace("https://", "wss://");
  }
  if (API_BASE.startsWith("http://")) {
    return API_BASE.replace("http://", "ws://");
  }
  if (typeof window !== "undefined") {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${window.location.host}`;
  }
  return "ws://localhost:8000";
}

export interface AuthContextHeaders {
  token: string;
  workspaceId: string;
}

async function apiFetch<T>(
  path: string,
  opts: RequestInit & { auth?: AuthContextHeaders } = {}
): Promise<T> {
  const { auth, headers, ...rest } = opts;
  const mergedHeaders: Record<string, string> = {
    "Content-Type": "application/json",
    ...(headers as Record<string, string> | undefined),
  };
  if (auth?.token) {
    mergedHeaders["Authorization"] = `Bearer ${auth.token}`;
  }
  if (auth?.workspaceId) {
    mergedHeaders["X-Workspace-Id"] = auth.workspaceId;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: mergedHeaders,
  });
  let body: Record<string, unknown> | null = null;
  try {
    body = (await res.json()) as Record<string, unknown>;
  } catch {
    body = null;
  }
  if (!res.ok) {
    const errObj = body?.error as { message?: string } | undefined;
    throw new Error(errObj?.message || `Request failed (${res.status})`);
  }
  return (body?.data ?? body) as T;
}

export async function checkBackendHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/health`);
    return res.ok;
  } catch {
    return false;
  }
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export async function loginUser(email: string, password: string): Promise<AuthTokens> {
  return apiFetch<AuthTokens>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function registerUser(
  email: string,
  fullName: string,
  password: string
): Promise<{ id: string; email: string; full_name: string }> {
  return apiFetch("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, full_name: fullName, password }),
  });
}

export async function fetchCurrentUser(
  token: string
): Promise<{ id: string; email: string; full_name: string }> {
  return apiFetch("/api/v1/auth/me", {
    auth: { token, workspaceId: "" },
  });
}

export async function logoutUser(token: string, refreshToken: string): Promise<void> {
  await apiFetch("/api/v1/auth/logout", {
    method: "POST",
    auth: { token, workspaceId: "" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
}

export async function requestWsTicket(
  auth: AuthContextHeaders
): Promise<{ ticket: string; expires_in_seconds: number }> {
  return apiFetch("/api/v1/auth/ws-ticket", {
    method: "POST",
    auth,
  });
}

export interface AIChatExecutionResponse {
  execution_id: string;
  conversation_id: string;
  agent_id: string;
  status: string;
  response?: {
    outcome: string;
    summary: string;
    requires_approval: boolean;
    data?: Record<string, unknown>;
  };
}

export async function submitAIChat(
  auth: AuthContextHeaders,
  message: string,
  context: Record<string, unknown> = {}
): Promise<AIChatExecutionResponse> {
  return apiFetch<AIChatExecutionResponse>("/api/v1/ai/chat", {
    method: "POST",
    auth,
    body: JSON.stringify({ message, context }),
  });
}

export async function approveAction(
  auth: AuthContextHeaders,
  approvalId: string,
  reason?: string
): Promise<{ status: string }> {
  return apiFetch<{ status: string }>(`/api/v1/ai/approvals/${approvalId}/approve`, {
    method: "POST",
    auth,
    body: JSON.stringify({ reason }),
  });
}

export async function rejectAction(
  auth: AuthContextHeaders,
  approvalId: string,
  reason?: string
): Promise<{ status: string }> {
  return apiFetch<{ status: string }>(`/api/v1/ai/approvals/${approvalId}/reject`, {
    method: "POST",
    auth,
    body: JSON.stringify({ reason }),
  });
}

export async function validateDashboard(
  auth: AuthContextHeaders,
  dashboardConfig: Record<string, unknown>
): Promise<{ valid: boolean; errors: string[]; warnings: string[] }> {
  return apiFetch("/api/v1/dashboards/validate", {
    method: "POST",
    auth,
    body: JSON.stringify({ dashboard_config: dashboardConfig }),
  });
}

export interface DeviceRecord {
  id: string;
  device_code: string;
  name: string;
  device_type: string;
  location?: string | null;
  site_zone?: string | null;
  geo_coords?: {
    lat?: number;
    lng?: number;
    floor_x?: number;
    floor_y?: number;
    floor_label?: string;
  } | null;
  status: string;
}

export async function listDevices(
  auth: AuthContextHeaders,
  siteZone?: string
): Promise<DeviceRecord[]> {
  const qs = siteZone ? `?site_zone=${encodeURIComponent(siteZone)}` : "";
  return apiFetch<DeviceRecord[]>(`/api/v1/devices${qs}`, { auth });
}

export async function createDevice(
  auth: AuthContextHeaders,
  payload: {
    device_code: string;
    name: string;
    device_type: string;
    location?: string;
    site_zone?: string;
    geo_coords?: DeviceRecord["geo_coords"];
  }
): Promise<DeviceRecord> {
  return apiFetch<DeviceRecord>("/api/v1/devices", {
    method: "POST",
    auth,
    body: JSON.stringify(payload),
  });
}

export async function updateDeviceSpatial(
  auth: AuthContextHeaders,
  deviceId: string,
  payload: {
    site_zone?: string;
    geo_coords?: DeviceRecord["geo_coords"];
  }
): Promise<DeviceRecord> {
  return apiFetch<DeviceRecord>(`/api/v1/devices/${deviceId}`, {
    method: "PATCH",
    auth,
    body: JSON.stringify(payload),
  });
}

export async function listDataSources(
  auth: AuthContextHeaders
): Promise<Array<{ id: string; source_code: string; name: string; source_type: string; status: string }>> {
  return apiFetch("/api/v1/data-sources", { auth });
}

export async function listAnomalies(
  auth: AuthContextHeaders
): Promise<Array<{ id: string; severity: string; summary: string; status: string }>> {
  return apiFetch("/api/v1/anomalies", { auth });
}

export async function listWorkflows(
  auth: AuthContextHeaders
): Promise<Array<{ id: string; name: string; status: string }>> {
  return apiFetch("/api/v1/workflows", { auth });
}

export async function listReports(
  auth: AuthContextHeaders
): Promise<Array<{ id: string; title: string; format: string; created_at: string }>> {
  return apiFetch("/api/v1/reports", { auth });
}

export async function listApprovals(
  auth: AuthContextHeaders
): Promise<Array<{ id: string; summary: string; risk_level: string; status: string }>> {
  return apiFetch("/api/v1/ai/approvals", { auth });
}

export async function listPrompts(
  auth: AuthContextHeaders
): Promise<Array<{ id: string; prompt_id: string; version: string; status: string }>> {
  return apiFetch("/api/v1/ai/prompts", { auth });
}

export async function listWorkspaces(
  auth: AuthContextHeaders
): Promise<Array<{ id: string; name: string; slug: string }>> {
  return apiFetch("/api/v1/workspaces", { auth });
}

export interface KnowledgeSnippet {
  document_id: string;
  title: string;
  source: string;
  chunk_index: number;
  text: string;
  score: number;
}

export async function ingestKnowledgeDocument(
  auth: AuthContextHeaders,
  payload: { title: string; source: string; content: string }
): Promise<{ document_id: string; title: string; source: string; chunks_indexed: number }> {
  return apiFetch("/api/v1/ai/knowledge/documents", {
    method: "POST",
    auth,
    body: JSON.stringify(payload),
  });
}

export async function searchKnowledge(
  auth: AuthContextHeaders,
  query: string,
  topK = 5
): Promise<KnowledgeSnippet[]> {
  const qs = `q=${encodeURIComponent(query)}&top_k=${topK}`;
  return apiFetch<KnowledgeSnippet[]>(`/api/v1/ai/knowledge/search?${qs}`, { auth });
}
