import type { ReactNode } from "react";
import { Alert } from "@/components/ui/alert";

type StateTone = "loading" | "success" | "error" | "info" | "warning";

type StatePanelProps = {
  tone?: StateTone;
  children: ReactNode;
};

const toneClassName: Record<StateTone, string> = {
  loading: "border-[#93c5fd] bg-[#eff6ff] text-[#1e3a8a]",
  success: "",
  error: "",
  info: "",
  warning: "border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] text-[var(--color-warning-text)]"
};

const toneVariant: Record<StateTone, "default" | "success" | "error"> = {
  loading: "default",
  success: "success",
  error: "error",
  info: "default",
  warning: "default"
};

export function StatePanel({ tone = "info", children }: StatePanelProps) {
  return (
    <Alert
      variant={toneVariant[tone]}
      className={`transition-colors duration-150 ${toneClassName[tone]}`}
    >
      <div className="space-y-1">{children}</div>
    </Alert>
  );
}
