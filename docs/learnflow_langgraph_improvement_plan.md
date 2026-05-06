# LearnFlow Agent LangGraph Improvement Plan

This document is intended for Codex to execute feature improvements step by step after it has already understood the current LearnFlow Agent codebase.

The goal is to evolve the existing implementation from a mostly linear AI-generation MVP into a more agentic, stateful, branch-aware learning workflow where LangGraph meaningfully handles:

- state passing
- conditional routing
- evidence sufficiency checks
- supplementary retrieval
- validation and retry
- graceful failure
- grounding metadata
- mastery-based next actions

Do not implement everything in one large rewrite. Follow the steps in order.

---

## Implementation Assumption

Codex has already reviewed the current repository structure, existing backend/frontend flow, LangGraph entry points, API contracts, Workbench behavior, and tests. This document only describes the ordered feature-improvement tasks to implement.

---

## Global Implementation Rules

Follow these rules throughout all improvement tasks:

1. Do not break the existing 9-step Workbench demo.
2. Do not remove existing API functionality.
3. Do not move all logic into route handlers.
4. Keep LangGraph nodes small, explicit, and testable.
5. Prefer incremental changes over large rewrites.
6. Preserve existing response fields unless a schema change is necessary.
7. If adding fields to backend models or API responses, update frontend types and docs.
8. If database schema changes are needed, add proper migration files.
9. Add tests for new workflow behavior.
10. If the current codebase structure differs from this document, adapt with minimal reasonable changes.

---
---

# LF-IMPROV-01 — Define Lesson Workflow State Contract

## Goal

Create a clear state object for the enhanced lesson-generation LangGraph workflow.

This state will allow LangGraph to pass structured information between nodes instead of relying on hidden local variables.

## Suggested State Fields

```python
class LessonWorkflowState(TypedDict, total=False):
    knowledge_base_id: str
    learning_goal_id: str
    learning_path_id: str
    path_node_id: str

    node_title: str
    node_description: str
    node_concepts: list[str]
    node_prerequisites: list[str]

    primary_queries: list[str]
    supplementary_queries: list[str]

    primary_chunks: list[dict]
    supplementary_chunks: list[dict]
    selected_chunks: list[dict]

    evidence_result: dict
    grounding_result: dict

    lesson_draft: dict
    lesson_final: dict

    validation_errors: list[str]
    retry_count: int
    max_retries: int

    used_supplementary_retrieval: bool
    final_status: str
    gap_report: dict
```

Adapt naming to the existing code style.

## Tasks

1. Add or update the workflow state definition.
2. Ensure it includes enough fields for:
   - retrieval
   - evidence evaluation
   - routing
   - generation
   - validation
   - retry
   - gap report
   - persistence
3. Avoid storing heavyweight objects if the project usually passes typed DTOs.
4. Keep the state serializable where possible.

## Acceptance Criteria

- Lesson workflow has an explicit state contract.
- State includes retry and validation fields.
- State includes evidence and grounding metadata.
- Existing lesson generation still works after introducing the state.

---

# LF-IMPROV-02 — Add Evidence Sufficiency Evaluator

## Goal

Before generating a lesson, determine whether retrieved chunks are sufficient to support the lesson content.

This addresses the current weakness where the system can generate a lesson even when the uploaded source material is too thin.

## Desired Output Shape

Use an internal structure similar to:

```json
{
  "is_sufficient": true,
  "coverage_score": 0.82,
  "covered_concepts": ["agent definition", "goal-directed behavior"],
  "missing_concepts": ["hybrid architecture"],
  "weak_concepts": ["reactive vs deliberative"],
  "reason": "Most required concepts are covered by retrieved chunks.",
  "recommended_action": "generate_lesson"
}
```

Recommended action values:

```text
generate_lesson
supplementary_retrieval
gap_report
```

## Suggested Heuristics

Start with rule-based evaluation. Do not overcomplicate this initially.

Possible signals:

1. Number of retrieved chunks
2. Top retrieval score
3. Average retrieval score
4. Whether each node concept appears in chunk text or metadata
5. Whether each concept has at least weak textual support
6. Whether selected chunks include enough citation metadata

Suggested default thresholds:

```text
minimum chunks for sufficient: 3
minimum top score: 0.60
minimum average score: 0.40
minimum concept coverage for sufficient: 0.60
minimum concept coverage for partial: 0.30
```

Adjust thresholds to fit existing retrieval score behavior.

## Routing Logic

```text
if coverage is strong:
    recommended_action = "generate_lesson"

elif coverage is partial:
    recommended_action = "supplementary_retrieval"

else:
    recommended_action = "gap_report"
```

## Tasks

1. Implement an evidence sufficiency evaluator.
2. Keep it testable as a pure function or small service.
3. Return covered, weak, and missing concepts.
4. Attach the result to workflow state.
5. Do not call an LLM for this in the first implementation unless the existing project already has an evaluator pattern.

## Acceptance Criteria

- Evaluator can classify evidence as sufficient, partial, or insufficient.
- Evaluator returns missing concepts.
- Evaluator works even if retrieval returns zero chunks.
- Unit tests cover sufficient, partial, and insufficient cases.

---

# LF-IMPROV-03 — Add Multi-Query Retrieval Builder

## Goal

Improve lesson retrieval by generating multiple retrieval queries from the learning path node instead of relying only on the node title.

## Example

Given path node:

```text
Title: Foundations of Agent Systems
Concepts:
- agent definition
- reactive vs deliberative
- goal-directed behavior
- environment interaction
```

Build queries such as:

```text
Foundations of Agent Systems
agent definition
reactive vs deliberative
goal-directed behavior
environment interaction
agent definition in agent systems
reactive agent architecture
deliberative agent architecture
hybrid agent architecture
```

## Tasks

1. Implement a deterministic query builder.
2. Use:
   - node title
   - node description
   - node concepts
   - prerequisites if useful
3. Avoid excessive query count.
4. Suggested maximum:
   - 5 to 8 queries for primary retrieval
   - 5 to 8 queries for supplementary retrieval
5. Deduplicate queries.
6. Keep query generation rule-based for now.

## Acceptance Criteria

- Lesson retrieval uses multiple queries.
- Queries include concept-level terms.
- Duplicate queries are removed.
- Existing single-query behavior can be preserved as fallback.

---

# LF-IMPROV-04 — Add Supplementary Retrieval

## Goal

When primary retrieval is only partially sufficient, perform supplementary retrieval using missing and weak concepts.

## Workflow

```text
primary retrieval
-> evidence evaluation
-> if partial:
       build supplementary queries from missing/weak concepts
       retrieve more chunks
       merge chunks
       deduplicate chunks
       re-evaluate evidence
```

## Tasks

1. Add supplementary query builder.
2. Retrieve chunks for missing and weak concepts.
3. Merge primary and supplementary chunks.
4. Deduplicate by chunk ID.
5. Preserve citation metadata.
6. Re-run evidence evaluator.
7. Mark `used_supplementary_retrieval = true`.

## Acceptance Criteria

- Partial evidence triggers supplementary retrieval.
- Supplementary retrieval can improve coverage.
- Duplicate chunks are removed.
- Workflow state records whether supplementary retrieval was used.
- If evidence is still insufficient after supplementary retrieval, route to gap report.

---

# LF-IMPROV-05 — Add LangGraph Conditional Routing for Lesson Generation

## Goal

Refactor lesson generation into a LangGraph workflow with meaningful conditional routing.

## Desired Graph Shape

```text
load_path_node
-> build_primary_queries
-> retrieve_primary_chunks
-> evaluate_evidence_coverage
-> route_by_coverage
    -> generate_lesson
    -> retrieve_supplementary_chunks
    -> create_gap_report

retrieve_supplementary_chunks
-> re_evaluate_evidence_coverage
-> route_after_supplementary
    -> generate_lesson
    -> create_gap_report

generate_lesson
-> validate_lesson
-> route_by_validation
    -> persist_lesson
    -> repair_lesson
    -> graceful_failure

repair_lesson
-> validate_lesson
-> route_by_validation
```

## Required Routes

1. `generate_lesson`
2. `supplementary_retrieval`
3. `gap_report`
4. `repair_lesson`
5. `graceful_failure`
6. `persist_lesson`

## Tasks

1. Create or update the LangGraph workflow for lesson generation.
2. Add conditional edges based on `evidence_result.recommended_action`.
3. Add conditional edges based on lesson validation result.
4. Preserve existing API endpoint behavior where possible.
5. Ensure the endpoint can return a normal lesson or a gap report response.

## Acceptance Criteria

- Lesson generation is no longer a purely linear flow.
- Evidence result controls graph routing.
- Validation result controls retry/repair routing.
- Insufficient evidence produces a useful gap report.
- Existing happy path still works.

---

# LF-IMPROV-06 — Create Gap Report Response

## Goal

When evidence is insufficient, do not force-generate a lesson. Return a useful gap report explaining what is missing.

## Gap Report Shape

Use a structure similar to:

```json
{
  "status": "gap_report",
  "title": "Insufficient source material",
  "summary": "The selected knowledge base does not contain enough information to generate a grounded lesson for this node.",
  "missing_concepts": ["reactive architecture", "hybrid architecture"],
  "weak_concepts": ["environment interaction"],
  "recommended_materials": [
    "Upload material explaining agent architectures.",
    "Add notes about reactive and deliberative agents.",
    "Include examples of hybrid agent design."
  ],
  "can_generate_partial_lesson": false
}
```

## Tasks

1. Implement gap report creation.
2. Include:
   - missing concepts
   - weak concepts
   - reason
   - recommended next actions
3. Ensure frontend can display gap report.
4. Avoid saving a normal lesson record if the result is only a gap report, unless the existing data model supports a draft/status field.

## Acceptance Criteria

- Insufficient evidence returns gap report instead of unsupported lesson.
- API response is readable.
- Frontend displays missing concepts and recommendations.
- Existing successful lesson generation still persists normal lesson records.

---

# LF-IMPROV-07 — Add Lesson Validation

## Goal

Validate model-generated lesson output before saving it.

## Validation Rules

At minimum validate:

1. title exists
2. summary exists
3. body exists
4. citations exist
5. citation references correspond to retrieved chunks
6. body is not too short
7. content does not obviously ignore the retrieved source material

## Suggested Output

```json
{
  "is_valid": false,
  "errors": [
    "Missing citations",
    "Lesson body is too short"
  ],
  "warnings": [
    "Only one concept has strong evidence"
  ]
}
```

## Tasks

1. Add validator as a pure function or service.
2. Attach validation errors to workflow state.
3. Route invalid lesson to repair if retry count allows.
4. Route to graceful failure if max retry exceeded.

## Acceptance Criteria

- Invalid lesson is not blindly persisted.
- Missing citations are detected.
- Citation IDs are checked against retrieved chunks.
- Tests cover valid and invalid lessons.

---

# LF-IMPROV-08 — Add Retry and Repair Flow

## Goal

When generated lesson output is invalid, attempt repair or regeneration before failing.

## Rules

1. Max retries: 2 or 3.
2. Retry count must be tracked in workflow state.
3. Each retry should include validation errors as feedback.
4. Never retry forever.
5. If retry fails, return graceful failure.

## Suggested Flow

```text
generate_lesson
-> validate_lesson
-> invalid
-> repair_lesson
-> validate_lesson
-> if valid: persist
-> if invalid and retry_count < max: repair again
-> if invalid and retry_count >= max: graceful_failure
```

## Tasks

1. Implement repair node.
2. Pass validation errors into the repair prompt.
3. Track retry count.
4. Preserve citations if possible.
5. Return readable failure after max retries.

## Acceptance Criteria

- Invalid lesson can be repaired.
- Retry count is visible in response metadata.
- Max retry is enforced.
- Graceful failure does not produce HTTP 500 unless there is a real system error.

---

# LF-IMPROV-09 — Add Grounding Score Metadata

## Goal

Expose how well a generated lesson is supported by retrieved evidence.

## Suggested Shape

```json
{
  "grounding_score": 78,
  "coverage_score": 0.72,
  "citation_count": 4,
  "covered_concepts": ["agent definition", "goal-directed behavior"],
  "missing_concepts": ["hybrid architecture"],
  "weak_concepts": ["reactive vs deliberative"],
  "unsupported_claims": []
}
```

## Tasks

1. Reuse evidence evaluation result where possible.
2. Add citation count.
3. Add coverage score.
4. Add missing and weak concepts.
5. Attach grounding metadata to:
   - lesson API response
   - persisted lesson metadata if convenient
   - frontend Workbench display

## Acceptance Criteria

- Lesson response includes grounding metadata.
- Frontend displays grounding score.
- Missing/weak concepts are visible.
- If persistence is delayed, at least API response must include metadata.

---

# LF-IMPROV-10 — Update Workbench Lesson UI

## Goal

Expose the new workflow behavior in the existing Workbench without building a new page.

## Display Fields

Add a compact section under lesson generation output:

```text
Evidence Coverage
- Status: sufficient / partial / insufficient
- Coverage score: 0.72
- Used supplementary retrieval: yes / no
- Covered concepts
- Weak concepts
- Missing concepts
- Grounding score
- Retry count
- Validation warnings
```

If gap report is returned, display:

```text
Lesson could not be generated from current source material.

Missing concepts:
- ...
Recommended materials:
- ...
```

## Tasks

1. Update frontend response types.
2. Update lesson generation UI.
3. Ensure old successful lesson display still works.
4. Ensure gap report display works.
5. Keep UI minimal.

## Acceptance Criteria

- Existing 9-step demo remains usable.
- Lesson page shows evidence status.
- Gap report is readable.
- Type-check passes.

---

# LF-IMPROV-11 — Add Mastery-Based Next Actions

## Goal

After quiz attempt submission, provide recommended next actions based on low mastery concepts.

This is a lightweight first step toward adaptive learning.

## Suggested Output Shape

```json
{
  "recommended_next_actions": [
    {
      "type": "revisit_lesson",
      "reason": "Low mastery on agent definition and environment interaction."
    },
    {
      "type": "generate_practice_quiz",
      "reason": "Several foundational concepts were answered incorrectly."
    },
    {
      "type": "upload_more_materials",
      "reason": "Some concepts remain weakly supported by current source material."
    }
  ]
}
```

## Suggested Rules

```text
if average mastery for node concepts >= 0.8:
    recommend continue_to_next_node

elif average mastery >= 0.5:
    recommend generate_practice_quiz

else:
    recommend revisit_lesson or generate_remedial_lesson
```

## Tasks

1. Add a small service to analyze concept mastery after quiz attempt.
2. Return recommended next actions in quiz attempt response.
3. Display next actions in Workbench.
4. Do not implement full adaptive path restructuring yet.

## Acceptance Criteria

- Quiz response includes recommended next actions.
- Low mastery produces remedial recommendations.
- High mastery recommends moving to the next node.
- Existing mastery update still works.

---

# LF-IMPROV-12 — Add Backend Tests

## Goal

Protect new workflow behavior with tests.

## Required Test Cases

1. Evidence sufficient -> route to lesson generation.
2. Evidence partial -> supplementary retrieval -> lesson generation.
3. Evidence insufficient -> gap report.
4. Empty retrieval -> gap report.
5. Lesson missing citation -> validation failure.
6. Invalid lesson -> repair attempt.
7. Retry exceeds max -> graceful failure.
8. Grounding metadata exists in successful response.
9. Existing happy path still passes.
10. Mastery low -> recommended remedial action.

## Tasks

1. Add unit tests for evidence evaluator.
2. Add unit tests for query builder.
3. Add unit tests for lesson validator.
4. Add workflow-level tests with mocked retrieval/model calls.
5. Update existing tests if response shape changes.

## Acceptance Criteria

- Backend test suite passes.
- New logic is not only tested through the UI.
- Model calls are mocked where appropriate.
- Tests do not require live provider keys unless explicitly marked integration.

---

# LF-IMPROV-13 — Update Documentation

## Goal

Update project documentation so the enhanced LangGraph usage is easy to explain in a portfolio review.

## Docs to Update

At minimum update one or more of:

- README
- docs/AGENT_WORKFLOWS.md
- docs/API_CONTRACT.md
- docs/frontend-guide.md
- docs/workbench-current-state.md if a new run is captured

## Required Documentation Content

Explain:

1. Lesson generation now uses conditional LangGraph routing.
2. Evidence sufficiency is checked before generation.
3. Supplementary retrieval is used when initial evidence is partial.
4. Gap report is returned when source material is insufficient.
5. Lesson validation and repair reduce invalid model outputs.
6. Grounding score indicates how well a lesson is supported by retrieved chunks.
7. Mastery-based next actions are a first step toward adaptive learning.

## Acceptance Criteria

- README or workflow docs describe new graph behavior.
- API docs describe new response fields.
- Frontend docs mention the new Workbench display.
- Limitations are honestly documented.

---

# LF-IMPROV-14 — Optional: Workflow Trace Metadata

## Goal

Add trace-like metadata to show how the workflow executed.

This can become a later portfolio feature.

## Suggested Output Shape

```json
{
  "workflow_trace": [
    {
      "node": "retrieve_primary_chunks",
      "status": "success",
      "summary": "Retrieved 5 chunks"
    },
    {
      "node": "evaluate_evidence_coverage",
      "status": "warning",
      "summary": "Coverage score 0.42; supplementary retrieval required"
    },
    {
      "node": "retrieve_supplementary_chunks",
      "status": "success",
      "summary": "Retrieved 3 additional chunks"
    },
    {
      "node": "generate_lesson",
      "status": "success",
      "summary": "Generated lesson with 4 citations"
    }
  ]
}
```

## Tasks

1. Add optional workflow trace list to state.
2. Append compact node results.
3. Return trace metadata in API response.
4. Optionally display it in Workbench.

## Acceptance Criteria

- Trace is useful but not overly verbose.
- Trace does not expose sensitive prompt contents.
- Trace helps explain why a route was taken.

---

# Recommended Execution Order

Codex should implement in this order:

```text
LF-IMPROV-01
LF-IMPROV-02
LF-IMPROV-03
LF-IMPROV-04
LF-IMPROV-05
LF-IMPROV-06
LF-IMPROV-07
LF-IMPROV-08
LF-IMPROV-09
LF-IMPROV-10
LF-IMPROV-12
LF-IMPROV-13
LF-IMPROV-11
LF-IMPROV-14
```

Reason:

1. First add state and evidence evaluation.
2. Then add retrieval improvements.
3. Then wire them through LangGraph routing.
4. Then add validation and repair.
5. Then expose metadata in frontend.
6. Then test and document.
7. Finally add mastery recommendations and optional trace.

---

# Suggested First Codex Task

If executing in smaller batches, start with only this:

```text
Please implement LF-IMPROV-01 through LF-IMPROV-06 first.

Do not implement retry, grounding UI, mastery recommendations, or workflow trace yet.

Focus only on:
- defining lesson workflow state
- evidence sufficiency evaluator
- multi-query retrieval builder
- supplementary retrieval
- LangGraph conditional routing
- gap report response

Keep the existing 9-step Workbench demo working.
Add tests for evidence sufficient / partial / insufficient behavior.
```

---

# Suggested Second Codex Task

After the first batch is stable:

```text
Please implement LF-IMPROV-07 through LF-IMPROV-10 and LF-IMPROV-12.

Focus on:
- lesson validation
- retry / repair flow
- grounding score metadata
- Workbench display
- backend tests

Do not add mastery-based recommendations yet.
```

---

# Suggested Third Codex Task

After the second batch is stable:

```text
Please implement LF-IMPROV-11 and LF-IMPROV-13.

Focus on:
- mastery-based recommended next actions
- documentation updates
```

---

# Suggested Optional Final Task

```text
Please implement LF-IMPROV-14.

Add compact workflow trace metadata to the lesson workflow and optionally expose it in the Workbench.
Do not expose raw prompts or sensitive provider details.
```

---

# Final Expected Outcome

After these improvements, LearnFlow Agent should be able to demonstrate that LangGraph is used for real workflow orchestration:

```text
Lesson generation is no longer just retrieval plus generation.

It becomes:

load node
-> build queries
-> retrieve evidence
-> evaluate sufficiency
-> branch
-> supplement if needed
-> produce gap report if unsupported
-> generate when grounded
-> validate
-> retry/repair if needed
-> persist
-> expose grounding metadata
```

This makes the project stronger as a portfolio piece because it shows:

- agentic RAG
- grounded generation
- explicit workflow orchestration
- reliable structured output handling
- user-facing transparency when materials are insufficient
- early adaptive learning behavior
