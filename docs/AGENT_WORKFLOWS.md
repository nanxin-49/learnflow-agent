# Agent Workflows

## Goal

Use LangGraph to implement explicit, inspectable Agent workflows.

## Workflow 1: Knowledge Base QA

### Input

```json
{
  "knowledge_base_id": "uuid",
  "question": "string"
}
```

### Steps

1. Validate knowledge base
2. Retrieve chunks
3. Rerank chunks
4. Generate answer
5. Attach citations
6. Save AgentRun

### Output

```json
{
  "answer": "string",
  "citations": [],
  "used_sources": []
}
```

## Workflow 2: Learning Path Generation

### Input

```json
{
  "knowledge_base_id": "uuid",
  "goal": "I want to learn Agent development in 8 weeks",
  "background": "I know Python and FastAPI",
  "duration_days": 56
}
```

### Steps

1. Analyze learning goal
2. Retrieve representative content
3. Extract concepts
4. Identify prerequisites
5. Cluster concepts into modules
6. Order modules by difficulty
7. Generate learning path nodes
8. Save learning path

### Output

```json
{
  "learning_path_id": "uuid",
  "title": "Agent Development Learning Path",
  "nodes": []
}
```

## Workflow 3: Lesson Generation

### Input

```json
{
  "learning_path_node_id": "uuid"
}
```

### Steps

1. Load node
2. Retrieve relevant chunks
3. Generate explanation
4. Generate examples
5. Generate summary
6. Attach citations
7. Save lesson

## Workflow 4: Quiz Generation

### Input

```json
{
  "lesson_id": "uuid"
}
```

### Steps

1. Load lesson
2. Extract key concepts
3. Generate questions
4. Generate answer keys
5. Save quiz

## Workflow 5: Answer Evaluation

### Input

```json
{
  "quiz_id": "uuid",
  "answers": {}
}
```

### Steps

1. Load quiz and correct answers
2. Evaluate user answers
3. Generate feedback
4. Update mastery records
5. Recommend next step