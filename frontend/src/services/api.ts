const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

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
  const body = await res.json();
  if (!res.ok) {
    throw new Error(body?.error?.message || `Request failed (${res.status})`);
  }
  return body.data as T;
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
