"use client";

import React from "react";
import {
  DndContext,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  arrayMove,
  rectSortingStrategy,
  useSortable,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { GripVertical } from "lucide-react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import type { DashboardConfig, WidgetConfig } from "@/schemas/dashboard";
import { useHmiStore } from "@/store/useHmiStore";
import { WidgetRenderer } from "@/components/widgets/WidgetRenderer";

function SortableWidgetCard({
  widget,
  colSpanOverride,
}: {
  widget: WidgetConfig;
  colSpanOverride?: number;
}) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({
    id: widget.widget_key,
  });

  const { activePackId, scrubberIndex, selectedDeviceId, ghostDiff, selectDevice } =
    useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];
  const snapshot = pack.snapshots[scrubberIndex] ?? pack.snapshots[0];
  const isAlertSnapshot = snapshot?.status === "ALERT";

  const devId = widget.data_binding.device_ids[0];
  const isCardAlert =
    isAlertSnapshot &&
    (widget.widget_key === "W-001" ||
      (widget.widget_key === "W-002" &&
        snapshot.secondary >= (pack.devices[1]?.alertThreshold ?? 999)));
  const isSelected = Boolean(devId && selectedDeviceId === devId);
  const isScanning =
    ghostDiff?.status === "scanning" &&
    (widget.widget_key === "W-001" || widget.widget_key === "W-002");

  const span = colSpanOverride ?? widget.position.w;

  const style: React.CSSProperties = {
    gridColumn: `span ${span} / span ${span}`,
    transform: CSS.Transform.toString(transform),
    transition,
    cursor: devId ? "pointer" : "default",
  };

  const classNames = [
    "hmi-card",
    isCardAlert ? "is-alert" : "",
    isSelected ? "is-selected" : "",
    isScanning ? "is-scanning" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <article
      ref={setNodeRef}
      style={style}
      className={classNames}
      onClick={() => {
        if (devId && widget.type !== "device_list") {
          selectDevice(isSelected ? null : devId);
        }
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "8px" }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px", flexWrap: "wrap" }}>
            <span className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-subtle)" }}>
              {widget.widget_key} {devId ? `· ${devId}` : ""}
            </span>
            {widget.widget_key === "W-001" && ghostDiff && (
              <span
                className="font-mono"
                style={{
                  fontSize: "11px",
                  fontWeight: 600,
                  padding: "1px 6px",
                  borderRadius: "4px",
                  background:
                    ghostDiff.status === "committed"
                      ? "var(--hmi-ok-bg)"
                      : "var(--hmi-ai-bg)",
                  color:
                    ghostDiff.status === "committed"
                      ? "var(--hmi-ok)"
                      : "var(--hmi-ai)",
                  border:
                    ghostDiff.status === "committed"
                      ? "1px solid var(--hmi-ok)"
                      : "1px solid var(--hmi-ai-border)",
                }}
              >
                {ghostDiff.status === "committed"
                  ? "ALERT ACTIVE"
                  : `+ ${ghostDiff.thresholdOverlay.label}`}
              </span>
            )}
            {isCardAlert && (
              <span
                className="font-mono"
                style={{
                  fontSize: "11px",
                  fontWeight: 700,
                  padding: "1px 6px",
                  borderRadius: "4px",
                  background: "var(--hmi-alert)",
                  color: "#ffffff",
                }}
              >
                EXCEPTION @ {snapshot.t}
              </span>
            )}
          </div>
          <h2 style={{ margin: "2px 0 0", fontSize: "14px", fontWeight: 700 }}>
            {widget.title}
          </h2>
        </div>

        <button
          type="button"
          aria-label={`Drag ${widget.title}`}
          {...attributes}
          {...listeners}
          onClick={(e) => e.stopPropagation()}
          style={{
            background: "transparent",
            border: "none",
            color: "var(--hmi-ink-subtle)",
            cursor: "grab",
            padding: "4px",
          }}
        >
          <GripVertical size={15} />
        </button>
      </div>

      <WidgetRenderer widget={widget} />
    </article>
  );
}

export function DashboardGrid({
  config,
  onWidgetsReorder,
}: {
  config: DashboardConfig;
  onWidgetsReorder: (widgets: WidgetConfig[]) => void;
}) {
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } })
  );
  const { ghostDiff, approveGhostDiff, rejectGhostDiff } = useHmiStore();
  const showGhostProposal = ghostDiff?.status === "pending";

  function handleDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    if (!over || active.id === over.id) return;
    const oldIdx = config.widgets.findIndex((w) => w.widget_key === active.id);
    const newIdx = config.widgets.findIndex((w) => w.widget_key === over.id);
    if (oldIdx !== -1 && newIdx !== -1) {
      onWidgetsReorder(arrayMove(config.widgets, oldIdx, newIdx));
    }
  }

  return (
    <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
      <SortableContext
        items={config.widgets.map((w) => w.widget_key)}
        strategy={rectSortingStrategy}
      >
        <div
          className="hmi-grid"
          style={{ gap: `${config.layout.gap}px` }}
        >
          {config.widgets.map((widget) => {
            const colOverride =
              showGhostProposal && widget.widget_key === "W-004" ? 7 : undefined;
            return (
              <SortableWidgetCard
                key={widget.widget_key}
                widget={widget}
                colSpanOverride={colOverride}
              />
            );
          })}

          {showGhostProposal && ghostDiff && (
            <article
              className="hmi-ghost-blueprint"
              style={{ gridColumn: "span 5 / span 5" }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                    <span
                      className="font-mono"
                      style={{
                        fontSize: "11px",
                        fontWeight: 700,
                        padding: "2px 6px",
                        borderRadius: "4px",
                        background: "var(--hmi-ai)",
                        color: "#ffffff",
                      }}
                    >
                      + AI PROPOSAL · {ghostDiff.addedWidget.widget_key}
                    </span>
                    <span className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ai)" }}>
                      Schema v1.0 Valid
                    </span>
                  </div>
                  <h2 style={{ margin: "4px 0 0", fontSize: "14px", fontWeight: 700 }}>
                    {ghostDiff.addedWidget.title}
                  </h2>
                </div>
              </div>

              <WidgetRenderer widget={ghostDiff.addedWidget} />

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: "8px",
                  paddingTop: "8px",
                  borderTop: "1px solid var(--hmi-ai-border)",
                }}
              >
                <span className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ai)" }}>
                  Risk: {ghostDiff.riskLevel} · Human Approval
                </span>
                <div style={{ display: "flex", gap: "8px" }}>
                  <button type="button" className="hmi-btn" onClick={rejectGhostDiff}>
                    Tolak
                  </button>
                  <button type="button" className="hmi-btn hmi-btn-ai" onClick={approveGhostDiff}>
                    Approve Widget
                  </button>
                </div>
              </div>
            </article>
          )}
        </div>
      </SortableContext>
    </DndContext>
  );
}
