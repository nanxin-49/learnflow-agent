import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

type ContextSummaryProps = {
  knowledgeBaseId: string | null;
  documentId: string | null;
  learningGoalId: string | null;
  learningPathId: string | null;
  learningPathNodeId: string | null;
  lessonId: string | null;
  quizId: string | null;
};

function toShortId(id: string | null) {
  if (!id) {
    return "Not selected";
  }
  if (id.length <= 12) {
    return id;
  }
  return `${id.slice(0, 8)}...${id.slice(-4)}`;
}

function ContextItem({ label, value }: { label: string; value: string | null }) {
  const selected = Boolean(value);
  return (
    <div className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-subtle)] p-3">
      <p className="mb-1 text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
        {label}
      </p>
      <div className="flex items-center gap-2">
        <Badge variant={selected ? "success" : "secondary"}>
          {selected ? "Selected" : "Empty"}
        </Badge>
        <span className="font-mono text-xs text-[var(--color-text-secondary)]">{toShortId(value)}</span>
      </div>
    </div>
  );
}

export function ContextSummary(props: ContextSummaryProps) {
  return (
    <Card className="border-[var(--color-border)] shadow-[var(--shadow-soft)]">
      <CardHeader className="pb-3">
        <CardTitle className="text-base">Demo Context</CardTitle>
        <CardDescription>
          Active IDs used by downstream steps. Upstream changes reset dependent state.
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-3 pt-0">
        <ContextItem label="Knowledge Base" value={props.knowledgeBaseId} />
        <ContextItem label="Document" value={props.documentId} />
        <ContextItem label="Learning Goal" value={props.learningGoalId} />
        <ContextItem label="Learning Path" value={props.learningPathId} />
        <ContextItem label="Path Node" value={props.learningPathNodeId} />
        <ContextItem label="Lesson" value={props.lessonId} />
        <ContextItem label="Quiz" value={props.quizId} />
      </CardContent>
    </Card>
  );
}
