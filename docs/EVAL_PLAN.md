# Evaluation Plan

## Goal

Evaluate the quality of the RAG system, Agent workflows, and generated learning artifacts.

## 1. Retrieval Evaluation

Evaluate whether retrieval returns useful chunks for a given user question or learning goal.

Metrics:

- Context relevance
- Context precision
- Context recall
- Source coverage
- Duplicate chunk rate

Test cases:

- Simple fact question
- Concept explanation question
- Comparison question
- Learning path generation request
- Lesson generation request

## 2. Answer Evaluation

Evaluate generated answers from knowledge-base QA.

Metrics:

- Faithfulness
- Answer relevance
- Citation correctness
- Hallucination rate
- Completeness

Rules:

- Answers should be grounded in retrieved chunks.
- Answers should include citations when source evidence exists.
- Answers should say when the knowledge base does not contain enough information.

## 3. Learning Path Evaluation

Evaluate generated learning paths.

Metrics:

- Goal alignment
- Prerequisite ordering
- Difficulty progression
- Coverage of key concepts
- Practical usefulness

Human review checklist:

- Does the path start with foundations?
- Does it avoid jumping into advanced content too early?
- Does it use knowledge from the selected knowledge base?
- Does it produce actionable learning units?

## 4. Lesson Evaluation

Evaluate generated lessons.

Metrics:

- Clarity
- Source grounding
- Example quality
- Appropriate difficulty
- Completeness

Lesson checklist:

- Has a clear learning objective
- Explains the concept simply
- Includes at least one example
- Includes a summary
- Includes citations when possible

## 5. Quiz Evaluation

Evaluate generated quizzes.

Metrics:

- Question relevance
- Answer correctness
- Explanation quality
- Concept coverage
- Difficulty match

Quiz checklist:

- Questions test important concepts
- Correct answers are valid
- Explanations are useful
- Questions are not too vague
- Questions are not unrelated to the lesson

## 6. Agent Workflow Evaluation

Evaluate LangGraph workflows.

Metrics:

- Workflow success rate
- Node failure rate
- Average latency
- Tool call correctness
- Output schema validity

Each workflow should persist an AgentRun record with:

- workflow_type
- input
- output
- status
- error_message
- started_at
- completed_at

## 7. Suggested Tools

Use:

- pytest for unit and API tests
- Ragas for RAG evaluation
- promptfoo for prompt regression tests
- LangSmith or Phoenix for tracing
- OpenTelemetry if self-hosted observability is preferred

## 8. Minimum Evaluation for MVP

Before considering the MVP complete:

1. Add at least 10 QA test cases.
2. Add at least 5 learning path generation test cases.
3. Add at least 5 lesson generation test cases.
4. Add at least 5 quiz generation test cases.
5. Verify all Agent workflows return schema-valid outputs.