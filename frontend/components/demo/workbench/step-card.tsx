import type { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle
} from "@/components/ui/card";

type StepCardProps = {
  step: number;
  title: string;
  description: string;
  prerequisites: string;
  blockedReason?: string | null;
  unblockHint?: string | null;
  children: ReactNode;
};

export function StepCard({
  step,
  title,
  description,
  prerequisites,
  blockedReason,
  unblockHint,
  children
}: StepCardProps) {
  return (
    <Card className="border-[var(--color-border)] shadow-[var(--shadow-soft)] transition-all duration-[var(--motion-medium)] ease-out hover:-translate-y-[1px] hover:shadow-[var(--shadow-lift)]">
      <CardHeader className="space-y-3 border-b border-[var(--color-border)] bg-[var(--color-surface-subtle)] pb-3">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="secondary" className="font-semibold">
            Step {step}
          </Badge>
          <CardTitle className="text-lg text-[var(--color-text-primary)]">{title}</CardTitle>
        </div>
        <CardDescription className="text-[var(--color-text-secondary)]">
          {description}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4 p-5 pt-5">
        <p className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-subtle)] px-3 py-2 text-xs text-[var(--color-text-secondary)]">
          Prerequisites: {prerequisites}
        </p>
        {blockedReason ? (
          <div className="space-y-2 rounded-lg border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] px-3 py-2 text-xs text-[var(--color-warning-text)]">
            <p>
              <span className="font-semibold">Action blocked:</span> {blockedReason}
            </p>
            {unblockHint ? (
              <p>
                <span className="font-semibold">How to unblock:</span> {unblockHint}
              </p>
            ) : null}
          </div>
        ) : null}
        {children}
      </CardContent>
    </Card>
  );
}
