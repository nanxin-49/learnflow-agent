export type UUID = string;

export type KnowledgeBase = {
  id: UUID;
  name: string;
  description: string | null;
  topic: string | null;
  created_at: string;
  updated_at: string;
};

export type DocumentMetadata = {
  document_id: UUID;
  filename: string;
  status: string;
  size: number;
  content_type: string | null;
  created_at: string;
};

export type DocumentProcessResult = {
  document_id: UUID;
  status: string;
  chunk_count: number;
  error_message: string | null;
};

export type DocumentEmbedResult = {
  document_id: UUID;
  status: string;
  total_chunks: number;
  embedded_chunk_count: number;
  skipped_chunk_count: number;
  error_message: string | null;
};

export type QASource = {
  document_id: UUID;
  chunk_id: UUID;
  chunk_index: number;
  score: number;
  title: string | null;
  filename: string | null;
};

export type QARetrievedChunk = {
  chunk_id: UUID;
  document_id: UUID;
  chunk_index: number;
  content: string;
  distance: number;
  metadata: Record<string, unknown>;
};

export type QAResponse = {
  answer: string;
  sources: QASource[];
  retrieved_chunks: QARetrievedChunk[];
};

export type LearningGoal = {
  id: UUID;
  knowledge_base_id: UUID;
  goal_text: string;
  target_level: string | null;
  duration_days: number | null;
  background: string | null;
  created_at: string;
};

export type LearningPathNode = {
  id: UUID;
  learning_path_id: UUID;
  title: string;
  description: string | null;
  order_index: number;
  difficulty: string | null;
  estimated_minutes: number | null;
  prerequisites: unknown[];
  key_concepts: unknown[];
  status: string;
  created_at?: string;
  updated_at?: string;
};

export type LearningPathGenerateResult = {
  learning_path_id: UUID;
  title: string;
  description: string | null;
  status: string;
  nodes: LearningPathNode[];
};

export type LearningPath = {
  id: UUID;
  knowledge_base_id: UUID;
  learning_goal_id: UUID;
  title: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  nodes: LearningPathNode[];
};

export type LessonCitation = {
  document_id: UUID;
  chunk_id: UUID;
  chunk_index: number;
  score: number;
};

export type LessonGenerateResult = {
  lesson_id: UUID;
  title: string;
  content_markdown: string;
  summary: string | null;
  examples: unknown[];
  citations: LessonCitation[];
};

export type Lesson = {
  id: UUID;
  learning_path_node_id: UUID;
  title: string;
  content_markdown: string;
  summary: string | null;
  examples: unknown[];
  citations: LessonCitation[];
  created_at: string;
  updated_at: string;
};

export type QuizQuestion = {
  id: UUID;
  type: string;
  question: string;
  options: unknown[];
  concepts: unknown[];
};

export type QuizGenerateResult = {
  quiz_id: UUID;
  title: string;
  questions: QuizQuestion[];
};

export type QuizAttemptResult = {
  attempt_id: UUID;
  score: number;
  feedback: Record<string, unknown>;
  updated_mastery: { concept: string; mastery_score: number }[];
};

const API_PREFIX = "/api/learnflow";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function readErrorMessage(response: Response): Promise<string> {
  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    const payload = (await response.json()) as
      | { detail?: unknown }
      | Record<string, unknown>;
    if (typeof payload?.detail === "string") {
      return payload.detail;
    }
    if (payload?.detail !== undefined) {
      return JSON.stringify(payload.detail);
    }
    return JSON.stringify(payload);
  }
  const text = await response.text();
  return text || `Request failed with status ${response.status}`;
}

type RequestOptions = Omit<RequestInit, "body"> & {
  body?: unknown;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers(options.headers);
  let body: BodyInit | undefined;

  if (options.body instanceof FormData) {
    body = options.body;
  } else if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(options.body);
  }

  const response = await fetch(`${API_PREFIX}${path}`, {
    ...options,
    headers,
    body
  });

  if (!response.ok) {
    const message = await readErrorMessage(response);
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

function withQuery(path: string, params: Record<string, string | number | undefined>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `${path}?${query}` : path;
}

export const apiClient = {
  listKnowledgeBases: () => request<KnowledgeBase[]>("/api/knowledge-bases"),
  createKnowledgeBase: (payload: {
    name: string;
    description?: string;
    topic?: string;
  }) =>
    request<KnowledgeBase>("/api/knowledge-bases", {
      method: "POST",
      body: payload
    }),

  listDocuments: (knowledgeBaseId: UUID) =>
    request<DocumentMetadata[]>(`/api/knowledge-bases/${knowledgeBaseId}/documents`),
  uploadDocument: (knowledgeBaseId: UUID, file: File) => {
    const form = new FormData();
    form.set("file", file);
    return request<DocumentMetadata>(
      `/api/knowledge-bases/${knowledgeBaseId}/documents/upload`,
      {
        method: "POST",
        body: form
      }
    );
  },
  processDocument: (documentId: UUID) =>
    request<DocumentProcessResult>(`/api/documents/${documentId}/process`, {
      method: "POST"
    }),
  embedDocument: (documentId: UUID) =>
    request<DocumentEmbedResult>(`/api/documents/${documentId}/embed`, {
      method: "POST"
    }),

  askQuestion: (payload: {
    question: string;
    top_k: number;
    knowledge_base_id?: UUID;
    document_id?: UUID;
  }) =>
    request<QAResponse>("/api/qa", {
      method: "POST",
      body: payload
    }),

  createLearningGoal: (
    knowledgeBaseId: UUID,
    payload: {
      goal_text: string;
      target_level?: string;
      duration_days?: number;
      background?: string;
    }
  ) =>
    request<LearningGoal>(`/api/knowledge-bases/${knowledgeBaseId}/learning-goals`, {
      method: "POST",
      body: payload
    }),
  generateLearningPath: (learningGoalId: UUID) =>
    request<LearningPathGenerateResult>(`/api/learning-goals/${learningGoalId}/generate-path`, {
      method: "POST"
    }),
  getLearningPath: (learningPathId: UUID) =>
    request<LearningPath>(`/api/learning-paths/${learningPathId}`),

  generateLesson: (nodeId: UUID, topK?: number) =>
    request<LessonGenerateResult>(
      withQuery(`/api/learning-path-nodes/${nodeId}/generate-lesson`, {
        top_k: topK
      }),
      { method: "POST" }
    ),
  getLesson: (lessonId: UUID) => request<Lesson>(`/api/lessons/${lessonId}`),

  generateQuiz: (lessonId: UUID, questionCount?: number) =>
    request<QuizGenerateResult>(
      withQuery(`/api/lessons/${lessonId}/generate-quiz`, {
        question_count: questionCount
      }),
      { method: "POST" }
    ),
  submitQuizAttempt: (quizId: UUID, answers: Record<string, string>) =>
    request<QuizAttemptResult>(`/api/quizzes/${quizId}/attempts`, {
      method: "POST",
      body: { answers }
    })
};
