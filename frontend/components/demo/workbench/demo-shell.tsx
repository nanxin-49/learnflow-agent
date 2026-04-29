import type { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type DemoShellProps = {
  contextPanel: ReactNode;
  progressPanel: ReactNode;
  blockerPanel?: ReactNode;
  children: ReactNode;
};

export function DemoShell({
  contextPanel,
  progressPanel,
  blockerPanel,
  children
}: DemoShellProps) {
  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_top,_#dbecee_0%,_#f2f7f7_36%,_#f8fbfb_100%)]">
      <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        <header className="rounded-2xl border border-[var(--color-border)] bg-white/95 p-6 shadow-[var(--shadow-soft)] backdrop-blur">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <Badge variant="secondary">Release Candidate 0</Badge>
            <Badge variant="success">Local Demo</Badge>
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-[var(--color-text-primary)]">
            LearnFlow Agent Demo Workbench
          </h1>
          <p className="mt-3 max-w-3xl text-sm leading-6 text-[var(--color-text-secondary)]">
            Complete the 9-step flow from knowledge ingestion to quiz attempt. Each step
            shows prerequisites, status, and failure guidance.
          </p>
        </header>

        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
          <section className="space-y-4">{children}</section>
          <aside className="space-y-4 lg:sticky lg:top-4 lg:h-fit">
            {contextPanel}
            {blockerPanel}
            <Card className="border-[var(--color-border)] shadow-[var(--shadow-soft)]">
              <CardHeader className="pb-3">
                <CardTitle className="text-base">Flow Progress</CardTitle>
              </CardHeader>
              <CardContent className="pt-0">{progressPanel}</CardContent>
            </Card>
          </aside>
        </div>
      </div>
    </main>
  );
}
