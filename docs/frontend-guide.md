# Frontend Guide (Demo Workbench)

This guide explains where to safely modify the LearnFlow web demo UI at `http://localhost:3000`.

## 1. Frontend Architecture Map

- App entry:
  - `frontend/app/page.tsx`
- Main demo container:
  - `frontend/components/demo/mvp-demo-workbench.tsx`
- Workbench UI building blocks:
  - `frontend/components/demo/workbench/demo-shell.tsx`
  - `frontend/components/demo/workbench/step-card.tsx`
  - `frontend/components/demo/workbench/context-summary.tsx`
  - `frontend/components/demo/workbench/flow-progress.tsx`
  - `frontend/components/demo/workbench/learning-path-visualization.tsx`
  - `frontend/components/demo/workbench/ui-state.tsx`
- API client and types:
  - `frontend/lib/api/client.ts`
- API same-origin proxy:
  - `frontend/app/api/learnflow/[...path]/route.ts`
- Cross-step state store:
  - `frontend/lib/store/demo-store.ts`

## 2. Where Each Demo Step Lives

All 9 steps are rendered in:

- `frontend/components/demo/mvp-demo-workbench.tsx`

Step mapping:

1. Create knowledge base
2. Upload/select document
3. Process document
4. Embed document
5. Ask QA
6. Create learning goal
7. Generate learning path + select node
8. Generate lesson
9. Generate quiz + submit attempt

## 3. Button Disabled Logic (Most Important)

Central step gating is computed in:

- `const gate = useMemo(...)` in `mvp-demo-workbench.tsx`

Each gate item contains:

- `blockedReason`
- `unblockHint`

If a button appears unavailable, inspect:

1. `docStatus` derivation (`selectedDocument.status`, process/embed mutation result, pending state)
2. `gate.*.blockedReason` conditions for that step
3. StepCard props (`blockedReason`, `unblockHint`) for visual feedback

## 4. Document Status and Refresh Behavior

Document statuses drive Steps 3-5:

- `uploaded`
- `processing`
- `parsed`
- `embedding`
- `embedded`
- `failed`

Manual refresh action for status sync:

- `refreshDocumentStatus` in `mvp-demo-workbench.tsx`

This forces documents query invalidation/refetch for stale UI situations.

## 5. Visual System and Styling

- Global styles:
  - `frontend/app/globals.css`
- Reusable UI primitives (shadcn-style):
  - `frontend/components/ui/*`

Current visual layout:

- Shell with sticky side panel (`demo-shell.tsx`)
- Step cards with prerequisites + blocked hints (`step-card.tsx`)
- Learning path course-style cards (`learning-path-visualization.tsx`)

## 6. Visual Editing Map

Use this map to change style safely without breaking workflow behavior.

- Theme tokens and motion:
  - `frontend/app/globals.css`
  - Includes color tokens (`--color-*`), shadows (`--shadow-*`), radii, and motion durations.
- Core primitive appearance:
  - `frontend/components/ui/button.tsx` (button hierarchy, hover/focus/disabled behavior)
  - `frontend/components/ui/card.tsx` (surface and border baseline)
  - `frontend/components/ui/alert.tsx` (state panel color system)
  - `frontend/components/ui/badge.tsx` (status chips and semantic tags)
- Workbench layout and hierarchy:
  - `frontend/components/demo/workbench/demo-shell.tsx` (hero/header, two-column layout, sticky side panel)
  - `frontend/components/demo/workbench/step-card.tsx` (step container density and block feedback)
  - `frontend/components/demo/workbench/flow-progress.tsx` (progress rhythm and current-step emphasis)
- Learning path visualization:
  - `frontend/components/demo/workbench/learning-path-visualization.tsx`
  - Safe to adjust spacing, connector styles, node card emphasis, and chip arrangement.
- Result panel readability:
  - `frontend/components/demo/mvp-demo-workbench.tsx`
  - QA/lesson/quiz result blocks are local to each step section.

Safe style edits:

1. Adjust colors, spacing, radius, and subtle transitions.
2. Add non-blocking helper text.
3. Improve typography hierarchy and panel grouping.

Avoid in style-only passes:

1. Editing API payload shapes.
2. Rewiring step gate conditions without explicit behavior intent.
3. Removing blocked reason/unblock hint visibility.

## 7. Safe Change Checklist

Before editing:

1. Keep API paths unchanged unless backend contract changed.
2. Keep `/api/learnflow/*` proxy usage.
3. Keep IDs in Zustand store as the source for downstream steps.

After editing:

1. Run `cd frontend && npm run lint`
2. Run `cd frontend && npm run type-check`
3. Run `cd frontend && npm run build`
4. Manual browser flow: Step 1 -> Step 9

## 8. Troubleshooting Matrix

- Symptom: Step 4/5 stays disabled after action
  - Check `docStatus` value in document badge and use `Refresh Document Status`.
- Symptom: QA/Lesson/Quiz fails with `401` or `invalid_api_key`
  - Update keys in `backend/.env` (`LLM_API_KEY`, `EMBEDDING_API_KEY`) and restart backend.
- Symptom: Frontend cannot call backend
  - Check `NEXT_PUBLIC_API_URL` and backend health `http://localhost:8000/health`.

## 9. What Not To Do

- Do not move business logic into route handlers on frontend.
- Do not bypass typed API client with ad-hoc fetch in components.
- Do not add secrets to frontend env (`NEXT_PUBLIC_*` is public).
- Do not change backend payload fields without updating backend schemas and tests.
