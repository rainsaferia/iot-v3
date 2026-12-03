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

import type { DashboardConfig, WidgetConfig } from "@/schemas/dashboard";
import { WidgetRenderer } from "@/components/widgets/WidgetRenderer";

function SortableWidgetCard({ widget }: { widget: WidgetConfig }) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({
    id: widget.widget_key,
  });

  const style: React.CSSProperties = {
    gridColumn: `span ${widget.position.w} / span ${widget.position.w}`,
    transform: CSS.Transform.toString(transform),
    transition,
    backgroundColor: "#1e293b",
    border: "1px solid #334155",
    borderRadius: "0.75rem",
    padding: "1rem",
    display: "flex",
    flexDirection: "column",
    gap: "0.75rem",
  };

  return (
    <div ref={setNodeRef} style={style}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <div style={{ fontWeight: 600, color: "#f8fafc", fontSize: "0.95rem" }}>
            {widget.title}
          </div>
          <div style={{ fontSize: "0.75rem", color: "#94a3b8" }}>
            {widget.widget_key} • {widget.type}
          </div>
        </div>
        <button
          type="button"
          aria-label={`Drag ${widget.title}`}
          {...attributes}
          {...listeners}
          style={{
            background: "transparent",
            border: "none",
            color: "#94a3b8",
            cursor: "grab",
            padding: "0.25rem",
          }}
        >
          <GripVertical size={16} />
        </button>
      </div>
      <WidgetRenderer widget={widget} />
    </div>
  );
}

export function DashboardGrid({
  config,
  onWidgetsReorder,
}: {
  config: DashboardConfig;
  onWidgetsReorder: (widgets: WidgetConfig[]) => void;
}) {
  const sensors = useSensors(useSensor(PointerSensor));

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
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(12, minmax(0, 1fr))",
            gap: `${config.layout.gap}px`,
          }}
        >
          {config.widgets.map((widget) => (
            <SortableWidgetCard key={widget.widget_key} widget={widget} />
          ))}
        </div>
      </SortableContext>
    </DndContext>
  );
}
