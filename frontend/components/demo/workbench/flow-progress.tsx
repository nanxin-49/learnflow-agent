import { Badge } from "@/components/ui/badge";

type FlowProgressProps = {
  steps: Array<{
    step: number;
    label: string;
    complete: boolean;
    active: boolean;
  }>;
};

export function FlowProgress({ steps }: FlowProgressProps) {
  const completedCount = steps.filter((item) => item.complete).length;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between text-xs text-[var(--color-text-muted)]">
        <span>Completed</span>
        <span>{completedCount} / {steps.length}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-[var(--color-bg-muted)]">
        <div
          className="h-full bg-[var(--color-primary)] transition-all duration-300 ease-out"
          style={{ width: `${(completedCount / steps.length) * 100}%` }}
        />
      </div>
      <ul className="space-y-2">
        {steps.map((item) => (
          <li
            key={item.step}
            className={`rounded-lg border px-3 py-2 text-xs transition-colors duration-150 ${
              item.active
                ? "border-[var(--color-primary)] bg-[var(--color-primary)] text-white"
                : item.complete
                  ? "border-[var(--color-success-border)] bg-[var(--color-success-bg)] text-[var(--color-success-text)]"
                  : "border-[var(--color-border)] bg-white text-[var(--color-text-secondary)]"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium">
                {item.step}. {item.label}
              </span>
              {item.complete ? <Badge variant="success">Done</Badge> : null}
              {!item.complete && item.active ? <Badge variant="secondary">Current</Badge> : null}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
