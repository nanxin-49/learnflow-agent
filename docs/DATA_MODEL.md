# Data Model

## Core Tables

### users

Represents app users.

Fields:

- id
- email
- name
- created_at
- updated_at

### knowledge_bases

Represents a learning knowledge base.

Fields:

- id
- user_id
- name
- description
- topic
- created_at
- updated_at

### sources

Represents uploaded or imported learning materials.

Fields:

- id
- knowledge_base_id
- type
- title
- original_filename
- url
- storage_path
- status
- error_message
- created_at
- updated_at

Source types:

- pdf
- markdown
- txt
- docx
- url

### document_chunks

Represents indexed chunks.

Fields:

- id
- knowledge_base_id
- source_id
- content
- embedding
  - pgvector column
  - default dimension: 1024
  - must match `EMBEDDING_DIMENSION` (legacy alias: `EMBEDDING_DIMENSIONS`)
- chunk_index
- page_number
- section_title
- metadata
- created_at

### learning_goals

Represents a user's learning objective.

Fields:

- id
- knowledge_base_id
- goal_text
- target_level
- duration_days
- background
- created_at

### learning_paths

Represents a generated learning path.

Fields:

- id
- knowledge_base_id
- learning_goal_id
- title
- description
- status
- created_at
- updated_at

### learning_path_nodes

Represents one unit in the learning path.

Fields:

- id
- learning_path_id
- parent_id
- title
- description
- order_index
- difficulty
- estimated_minutes
- prerequisites
- key_concepts
- status

### lessons

Represents generated lesson content.

Fields:

- id
- learning_path_node_id
- title
- content_markdown
- summary
- examples
- citations
- created_at
- updated_at

### quizzes

Represents a quiz for a lesson.

Fields:

- id
- lesson_id
- title
- created_at

### quiz_questions

Represents quiz questions.

Fields:

- id
- quiz_id
- type
- question
- options
- correct_answer
- explanation
- concepts

Question types:

- multiple_choice
- short_answer
- true_false

### quiz_attempts

Represents a user's quiz submission.

Fields:

- id
- quiz_id
- user_id
- answers
- score
- feedback
- created_at

### mastery_records

Represents concept-level mastery.

Fields:

- id
- user_id
- knowledge_base_id
- concept
- mastery_score
- last_practiced_at
- next_review_at

### agent_runs

Represents one Agent workflow execution.

Fields:

- id
- user_id
- knowledge_base_id
- workflow_type
- input
- output
- status
- error_message
- started_at
- completed_at
