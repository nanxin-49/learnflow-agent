# API Contract

## Health

### GET /health

Response:

```json
{
  "status": "ok"
}
```

## Knowledge Bases

### POST /api/knowledge-bases

Request:

```json
{
  "name": "Agent Development",
  "description": "Materials for learning AI Agent development",
  "topic": "AI Agents"
}
```

Response:

```json
{
  "id": "uuid",
  "name": "Agent Development",
  "description": "Materials for learning AI Agent development",
  "topic": "AI Agents",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### GET /api/knowledge-bases

Response:

```json
[
  {
    "id": "uuid",
    "name": "Agent Development",
    "description": "Materials for learning AI Agent development",
    "topic": "AI Agents",
    "created_at": "datetime",
    "updated_at": "datetime"
  }
]
```

### GET /api/knowledge-bases/{knowledge_base_id}

Response:

```json
{
  "id": "uuid",
  "name": "Agent Development",
  "description": "Materials for learning AI Agent development",
  "topic": "AI Agents",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### PATCH /api/knowledge-bases/{knowledge_base_id}

Request:

```json
{
  "name": "Updated name",
  "description": "Updated description",
  "topic": "Updated topic"
}
```

### DELETE /api/knowledge-bases/{knowledge_base_id}

Response:

```json
{
  "success": true
}
```

## Sources

### POST /api/knowledge-bases/{knowledge_base_id}/sources/upload

Request:

- multipart/form-data
- field: file

Response:

```json
{
  "id": "uuid",
  "knowledge_base_id": "uuid",
  "type": "pdf",
  "title": "filename.pdf",
  "status": "uploaded",
  "created_at": "datetime"
}
```

### GET /api/knowledge-bases/{knowledge_base_id}/sources

Response:

```json
[
  {
    "id": "uuid",
    "type": "pdf",
    "title": "filename.pdf",
    "status": "indexed",
    "created_at": "datetime"
  }
]
```

### DELETE /api/sources/{source_id}

Response:

```json
{
  "success": true
}
```

## Knowledge Base QA

### POST /api/qa

Request:

```json
{
  "question": "What is LangGraph?",
  "top_k": 5,
  "knowledge_base_id": "uuid",
  "document_id": "uuid | null"
}
```

Response:

```json
{
  "answer": "LangGraph is ... [chunk:...]",
  "sources": [
    {
      "document_id": "uuid",
      "chunk_id": "uuid",
      "chunk_index": 0,
      "score": 0.88,
      "title": "LangGraph Guide",
      "filename": "langgraph.md"
    }
  ],
  "retrieved_chunks": [
    {
      "chunk_id": "uuid",
      "document_id": "uuid",
      "chunk_index": 0,
      "content": "LangGraph is ...",
      "distance": 0.12,
      "metadata": {}
    }
  ]
}
```

## Learning Goals

### POST /api/knowledge-bases/{knowledge_base_id}/learning-goals

Request:

```json
{
  "goal_text": "I want to learn Agent development in 8 weeks",
  "target_level": "intermediate",
  "duration_days": 56,
  "background": "I know Python and FastAPI"
}
```

Response:

```json
{
  "id": "uuid",
  "knowledge_base_id": "uuid",
  "goal_text": "I want to learn Agent development in 8 weeks",
  "target_level": "intermediate",
  "duration_days": 56,
  "background": "I know Python and FastAPI",
  "created_at": "datetime"
}
```

## Learning Paths

### POST /api/learning-goals/{learning_goal_id}/generate-path

Response:

```json
{
  "learning_path_id": "uuid",
  "title": "Agent Development Learning Path",
  "description": "A structured path for learning Agent development",
  "status": "ready",
  "nodes": [
    {
      "id": "uuid",
      "title": "Agent Basics",
      "description": "Understand core concepts of AI Agents",
      "order_index": 1,
      "difficulty": "beginner",
      "estimated_minutes": 45,
      "key_concepts": ["agent", "tool calling", "state"]
    }
  ]
}
```

### GET /api/learning-paths/{learning_path_id}

Response:

```json
{
  "id": "uuid",
  "title": "Agent Development Learning Path",
  "description": "A structured path for learning Agent development",
  "nodes": []
}
```

## Lessons

### POST /api/learning-path-nodes/{node_id}/generate-lesson

Response:

```json
{
  "lesson_id": "uuid",
  "title": "Agent Basics",
  "content_markdown": "...",
  "summary": "...",
  "examples": ["..."],
  "citations": [
    {
      "document_id": "uuid",
      "chunk_id": "uuid",
      "chunk_index": 0,
      "score": 0.87
    }
  ]
}
```

### GET /api/lessons/{lesson_id}

Response:

```json
{
  "id": "uuid",
  "learning_path_node_id": "uuid",
  "title": "Agent Basics",
  "content_markdown": "...",
  "summary": "...",
  "examples": [],
  "citations": [
    {
      "document_id": "uuid",
      "chunk_id": "uuid",
      "chunk_index": 0,
      "score": 0.87
    }
  ],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

## Quizzes

### POST /api/lessons/{lesson_id}/generate-quiz

Response:

```json
{
  "quiz_id": "uuid",
  "title": "Agent Basics Quiz",
  "questions": [
    {
      "id": "uuid",
      "type": "single_choice",
      "question": "What is ...?",
      "options": ["A", "B", "C", "D"],
      "concepts": ["agent"]
    }
  ]
}
```

### POST /api/quizzes/{quiz_id}/attempts

Request:

```json
{
  "answers": {
    "question_id_1": "answer"
  }
}
```

Response:

```json
{
  "attempt_id": "uuid",
  "score": 0.85,
  "feedback": {
    "correct": 4,
    "total": 5,
    "summary": "You answered 4/5 correctly.",
    "items": []
  },
  "updated_mastery": [
    {
      "concept": "tool calling",
      "mastery_score": 0.82
    }
  ]
}
```
