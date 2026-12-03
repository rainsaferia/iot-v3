"use client";

import { useCallback, useState } from "react";

export interface SSEProgressStep {
  event: string;
  label: string;
  timestamp: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function useSSEExecution() {
  const [steps, setSteps] = useState<SSEProgressStep[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);

  const pushStep = useCallback((event: string, label: string) => {
    setSteps((prev) => [
      ...prev,
      { event, label, timestamp: new Date().toLocaleTimeString() },
    ]);
  }, []);

  const clearSteps = useCallback(() => setSteps([]), []);

  const subscribeExecution = useCallback(
    async (executionId: string, token: string, workspaceId: string) => {
      setIsStreaming(true);
      try {
        const res = await fetch(
          `${API_BASE}/api/v1/ai/executions/${executionId}/stream`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              "X-Workspace-Id": workspaceId,
            },
          }
        );
        if (!res.ok || !res.body) {
          pushStep("execution.failed", "Unable to open SSE execution stream.");
          return;
        }
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() || "";
          for (const block of blocks) {
            const eventLine = block.split("\n").find((l) => l.startsWith("event:"));
            const dataLine = block.split("\n").find((l) => l.startsWith("data:"));
            if (!eventLine || !dataLine) continue;
            const eventName = eventLine.replace("event:", "").trim();
            const rawJson = dataLine.replace("data:", "").trim();
            pushStep(eventName, `${eventName}: ${rawJson.slice(0, 100)}`);
          }
        }
      } catch (err) {
        pushStep("execution.failed", String(err));
      } finally {
        setIsStreaming(false);
      }
    },
    [pushStep]
  );

  return { steps, isStreaming, pushStep, clearSteps, subscribeExecution };
}
