"use client";

import { useEffect, useRef } from "react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { getWsBaseUrl, requestWsTicket } from "@/services/api";
import { useHmiStore } from "@/store/useHmiStore";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function useLiveTelemetryWS() {
  const {
    token,
    workspaceId,
    activePackId,
    customDevices,
    setWsStatus,
    ingestLiveTelemetry,
  } = useHmiStore();

  const retryCountRef = useRef(0);

  useEffect(() => {
    if (!token || !UUID_RE.test(workspaceId)) {
      setWsStatus("demo");
      return;
    }

    let cancelled = false;
    let socket: WebSocket | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;

    const pack = INDUSTRY_PACKS[activePackId];
    const deviceIds = [
      ...customDevices.map((d) => d.device_code),
      ...pack.devices.map((d) => d.device_code),
    ];

    async function connect() {
      if (cancelled) return;
      setWsStatus("connecting");
      try {
        const { ticket } = await requestWsTicket({ token, workspaceId });
        if (cancelled) return;

        const wsUrl =
          `${getWsBaseUrl()}/api/v1/ws/telemetry` +
          `?token=${encodeURIComponent(ticket)}&workspace_id=${encodeURIComponent(workspaceId)}`;

        socket = new WebSocket(wsUrl);
        socket.onopen = () => {
          if (cancelled) return;
          retryCountRef.current = 0;
          setWsStatus("connected");
          socket?.send(
            JSON.stringify({
              action: "subscribe",
              device_ids: deviceIds,
              include_device_status: true,
            })
          );
        };

        socket.onmessage = (event) => {
          try {
            const msg = JSON.parse(String(event.data));
            if (msg?.event === "telemetry.update" && msg.device_id && msg.metrics) {
              ingestLiveTelemetry({
                device_id: String(msg.device_id),
                timestamp: String(msg.timestamp || new Date().toISOString()),
                metrics: msg.metrics as Record<string, number>,
                units: msg.units as Record<string, string> | undefined,
              });
            }
          } catch {
            // Ignore malformed telemetry frame
          }
        };

        socket.onerror = () => {
          if (!cancelled) setWsStatus("disconnected");
        };

        socket.onclose = () => {
          if (cancelled) return;
          setWsStatus("disconnected");
          const delayMs = Math.min(30_000, 1500 * Math.pow(2, retryCountRef.current));
          retryCountRef.current += 1;
          retryTimer = setTimeout(connect, delayMs);
        };
      } catch {
        if (cancelled) return;
        setWsStatus("disconnected");
        const delayMs = Math.min(30_000, 2000 * Math.pow(2, retryCountRef.current));
        retryCountRef.current += 1;
        retryTimer = setTimeout(connect, delayMs);
      }
    }

    connect();

    return () => {
      cancelled = true;
      if (retryTimer) clearTimeout(retryTimer);
      if (socket && socket.readyState <= WebSocket.OPEN) {
        socket.close();
      }
    };
  }, [token, workspaceId, activePackId, customDevices, setWsStatus, ingestLiveTelemetry]);
}
