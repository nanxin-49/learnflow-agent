import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { LearningPathNode } from "@/lib/api/client";

function statusVariant(status: string) {
  const normalized = status.toLowerCase();
  if (normalized === "completed" || normalized === "done" || normalized === "mastered") {
    return "success" as const;
  }
  if (normalized === "failed") {
    return "destructive" as const;
  }
  if (normalized === "processing" || normalized === "embedding" || normalized === "in_progress") {
    return "warning" as const;
  }
  return "secondary" as const;
}

function normalizeList(input: unknown[]): string[] {
  return input
    .map((item) => {
      if (typeof item === "string") {
        return item.trim();
      }
      if (item === null || item === undefined) {
        return "";
      }
      return String(item).trim();
    })
    .filter((item) => item.length > 0);
}

type LearningPathVisualizationProps = {
  nodes: LearningPathNode[];
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string) => void;
};

export function LearningPathVisualization({
  nodes,
  selectedNodeId,
  onSelectNode
}: LearningPathVisualizationProps) {
  if (nodes.length === 0) {
    return null;
  }

  const completedCount = nodes.filter((node) =>
    ["completed", "done", "mastered"].includes((node.status ?? "").toLowerCase())
  ).length;
  const selectedIndex = nodes.findIndex((node) => node.id === selectedNodeId);

  return (
    <div className="space-y-3">
      <div className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-subtle)] px-3 py-2 text-xs text-[var(--color-text-secondary)]">
        <span className="font-medium">Path progress:</span> {completedCount}/{nodes.length} completed
        {" | "}
        <span className="font-medium">Selected node:</span>{" "}
        {selectedIndex >= 0 ? `${selectedIndex + 1}/${nodes.length}` : "none"}
      </div>

      <div className="space-y-3 border-l-2 border-[var(--color-border)] pl-4">
        {nodes.map((node) => {
          const isSelected = node.id === selectedNodeId;
          const prerequisites = normalizeList(node.prerequisites);
          const concepts = normalizeList(node.key_concepts);

          return (
            <div
              key={node.id}
              className={`relative rounded-lg border p-4 transition-all duration-[var(--motion-medium)] ease-out ${
                isSelected
                  ? "border-[var(--color-primary)] bg-[var(--color-primary)] text-white shadow-[var(--shadow-soft)]"
                  : "border-[var(--color-border)] bg-white text-[var(--color-text-primary)] hover:-translate-y-[1px] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-soft)]"
              }`}
            >
              <span
                className={`absolute -left-[22px] top-5 h-3 w-3 rounded-full border ${
                  isSelected
                    ? "border-[var(--color-primary)] bg-[var(--color-primary)]"
                    : "border-[var(--color-border-strong)] bg-white"
                }`}
              />
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <Badge variant={isSelected ? "secondary" : "default"}>Node {node.order_index}</Badge>
                <Badge variant={statusVariant(node.status)}>{node.status}</Badge>
                {node.difficulty ? <Badge variant="warning">{node.difficulty}</Badge> : null}
                {typeof node.estimated_minutes === "number" ? (
                  <Badge variant={isSelected ? "secondary" : "default"}>
                    {node.estimated_minutes} min
                  </Badge>
                ) : null}
                {isSelected ? <Badge variant="success">Selected</Badge> : null}
              </div>

              <h4 className="text-sm font-semibold">{node.title}</h4>
              <p className={`mt-1 text-sm ${isSelected ? "text-[#dcfce7]" : "text-[var(--color-text-secondary)]"}`}>
                {node.description || "No objective description provided yet."}
              </p>

              {(prerequisites.length > 0 || concepts.length > 0) ? (
                <div className="mt-3 space-y-2">
                  {prerequisites.length > 0 ? (
                    <div className="space-y-1">
                      <p className={`text-xs font-medium ${isSelected ? "text-[#ccfbf1]" : "text-[var(--color-text-muted)]"}`}>
                        Prerequisites
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {prerequisites.map((item) => (
                          <Badge key={`${node.id}-pre-${item}`} variant={isSelected ? "secondary" : "outline"}>
                            {item}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  ) : null}
                  {concepts.length > 0 ? (
                    <div className="space-y-1">
                      <p className={`text-xs font-medium ${isSelected ? "text-[#ccfbf1]" : "text-[var(--color-text-muted)]"}`}>
                        Concepts
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {concepts.map((item) => (
                          <Badge key={`${node.id}-concept-${item}`} variant={isSelected ? "secondary" : "outline"}>
                            {item}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </div>
              ) : null}

              <div className="mt-3">
                <Button
                  size="sm"
                  variant={isSelected ? "secondary" : "outline"}
                  onClick={() => onSelectNode(node.id)}
                >
                  {isSelected ? "Selected Node" : "Select Node"}
                </Button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
