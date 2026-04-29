"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";

import {
  ApiError,
  type DocumentEmbedResult,
  type DocumentProcessResult,
  type QAResponse,
  type QuizAttemptResult,
  type QuizGenerateResult,
  apiClient
} from "@/lib/api/client";
import { useDemoStore } from "@/lib/store/demo-store";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { DemoShell } from "@/components/demo/workbench/demo-shell";
import { ContextSummary } from "@/components/demo/workbench/context-summary";
import { FlowProgress } from "@/components/demo/workbench/flow-progress";
import { StepCard } from "@/components/demo/workbench/step-card";
import { StatePanel } from "@/components/demo/workbench/ui-state";
import { LearningPathVisualization } from "@/components/demo/workbench/learning-path-visualization";

const SAMPLE_DOC_FILENAME = "learnflow-demo-sample.md";
const SAMPLE_DOC_CONTENT = `# LearnFlow Demo Sample

LangGraph helps orchestrate deterministic multi-step agent workflows.
LearnFlow Agent focuses on knowledge-base driven personalized learning.
The demo flow should move from ingestion to QA, lesson, and quiz evaluation.
`;

function mapErrorMessage(error: unknown) {
  let text = "Unexpected error";
  let status: number | null = null;

  if (error instanceof ApiError) {
    text = error.message;
    status = error.status;
  } else if (error instanceof Error) {
    text = error.message;
  }

  const lower = text.toLowerCase();
  const isProviderKeyError =
    status === 401 ||
    lower.includes("invalid_api_key") ||
    lower.includes("incorrect api key") ||
    lower.includes("llm api request failed with http 401") ||
    lower.includes("embedding api request failed with http 401");
  if (isProviderKeyError) {
    return `${text}

Action needed:
1) Update provider keys in backend/.env (LLM_API_KEY or OPENAI_API_KEY; EMBEDDING_API_KEY or DASHSCOPE_API_KEY).
2) Restart backend after updating keys.
3) Re-run the failed step.`;
  }

  const isBackendDown =
    lower.includes("failed to fetch") ||
    lower.includes("networkerror") ||
    lower.includes("connection refused");
  if (isBackendDown) {
    return `${text}

Action needed:
1) Start services with .\\scripts\\dev-oneclick.ps1
2) Confirm backend health at http://localhost:8000/health`;
  }

  return text;
}

function statusVariant(status: string) {
  const normalized = status.toLowerCase();
  if (
    normalized === "embedded" ||
    normalized === "parsed" ||
    normalized === "uploaded" ||
    normalized === "completed"
  ) {
    return "success" as const;
  }
  if (normalized === "failed") {
    return "destructive" as const;
  }
  if (
    normalized === "processing" ||
    normalized === "embedding" ||
    normalized === "in_progress"
  ) {
    return "warning" as const;
  }
  return "secondary" as const;
}

type StepGate = {
  blockedReason: string | null;
  unblockHint: string | null;
};

function toUnblockHint(reason: string | null): string | null {
  if (!reason) {
    return null;
  }
  const lower = reason.toLowerCase();
  if (lower.includes("knowledge base")) {
    return "Use Step 1 to create or select an active knowledge base.";
  }
  if (lower.includes("document")) {
    return "Select a document in Step 2 and refresh status if needed.";
  }
  if (lower.includes("process")) {
    return "Run Step 3 and wait until document status becomes parsed.";
  }
  if (lower.includes("embed")) {
    return "Run Step 4 and wait until document status becomes embedded.";
  }
  if (lower.includes("question")) {
    return "Type a question in Step 5 and try again.";
  }
  if (lower.includes("learning goal")) {
    return "Run Step 6 to create a learning goal first.";
  }
  if (lower.includes("path node")) {
    return "Generate a path in Step 7, then select one node card.";
  }
  if (lower.includes("lesson")) {
    return "Generate a lesson in Step 8 before creating quiz.";
  }
  if (lower.includes("answer all questions")) {
    return "Choose an option for each quiz question in Step 9.";
  }
  return "Complete the prerequisite of the previous step, then retry.";
}

export function MVPDemoWorkbench() {
  const queryClient = useQueryClient();
  const {
    knowledgeBaseId,
    documentId,
    learningGoalId,
    learningPathId,
    learningPathNodeId,
    lessonId,
    quizId,
    setKnowledgeBaseId,
    setDocumentId,
    setLearningGoalId,
    setLearningPathId,
    setLearningPathNodeId,
    setLessonId,
    setQuizId
  } = useDemoStore();

  const [kbForm, setKbForm] = useState({
    name: "Agent Development KB",
    description: "Knowledge base for end-to-end demo",
    topic: "AI Agents"
  });
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [qaQuestion, setQaQuestion] = useState("What is LearnFlow Agent focused on?");
  const [qaTopK, setQaTopK] = useState(5);
  const [qaResult, setQaResult] = useState<QAResponse | null>(null);

  const [goalForm, setGoalForm] = useState({
    goal_text: "Learn Agent development in 4 weeks",
    target_level: "intermediate",
    duration_days: 28,
    background: "Python and FastAPI experience"
  });

  const [processResult, setProcessResult] = useState<DocumentProcessResult | null>(null);
  const [embedResult, setEmbedResult] = useState<DocumentEmbedResult | null>(null);
  const [quizResult, setQuizResult] = useState<QuizGenerateResult | null>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<string, string>>({});
  const [attemptResult, setAttemptResult] = useState<QuizAttemptResult | null>(null);

  const knowledgeBasesQuery = useQuery({
    queryKey: ["knowledge-bases"],
    queryFn: apiClient.listKnowledgeBases
  });

  const documentsQuery = useQuery({
    queryKey: ["documents", knowledgeBaseId],
    queryFn: () => apiClient.listDocuments(knowledgeBaseId as string),
    enabled: Boolean(knowledgeBaseId)
  });

  const learningPathQuery = useQuery({
    queryKey: ["learning-path", learningPathId],
    queryFn: () => apiClient.getLearningPath(learningPathId as string),
    enabled: Boolean(learningPathId)
  });

  const lessonQuery = useQuery({
    queryKey: ["lesson", lessonId],
    queryFn: () => apiClient.getLesson(lessonId as string),
    enabled: Boolean(lessonId)
  });

  const createKnowledgeBaseMutation = useMutation({
    mutationFn: apiClient.createKnowledgeBase,
    onSuccess: async (created) => {
      setKnowledgeBaseId(created.id);
      await queryClient.invalidateQueries({ queryKey: ["knowledge-bases"] });
    }
  });

  const uploadDocumentMutation = useMutation({
    mutationFn: ({ kbId, file }: { kbId: string; file: File }) =>
      apiClient.uploadDocument(kbId, file),
    onSuccess: async (uploaded) => {
      setDocumentId(uploaded.document_id);
      setProcessResult(null);
      setEmbedResult(null);
      setQaResult(null);
      await queryClient.invalidateQueries({
        queryKey: ["documents", knowledgeBaseId]
      });
    }
  });

  const processDocumentMutation = useMutation({
    mutationFn: (id: string) => apiClient.processDocument(id),
    onSuccess: async (result) => {
      setProcessResult(result);
      await queryClient.invalidateQueries({
        queryKey: ["documents", knowledgeBaseId]
      });
    }
  });

  const embedDocumentMutation = useMutation({
    mutationFn: (id: string) => apiClient.embedDocument(id),
    onSuccess: async (result) => {
      setEmbedResult(result);
      await queryClient.invalidateQueries({
        queryKey: ["documents", knowledgeBaseId]
      });
    }
  });

  const askQuestionMutation = useMutation({
    mutationFn: apiClient.askQuestion,
    onSuccess: (result) => setQaResult(result)
  });

  const createLearningGoalMutation = useMutation({
    mutationFn: ({ kbId, payload }: { kbId: string; payload: typeof goalForm }) =>
      apiClient.createLearningGoal(kbId, payload),
    onSuccess: (goal) => setLearningGoalId(goal.id)
  });

  const generatePathMutation = useMutation({
    mutationFn: (goalId: string) => apiClient.generateLearningPath(goalId),
    onSuccess: async (result) => {
      setLearningPathId(result.learning_path_id);
      const firstNode = result.nodes
        .slice()
        .sort((a, b) => a.order_index - b.order_index)[0];
      setLearningPathNodeId(firstNode?.id ?? null);
      await queryClient.invalidateQueries({
        queryKey: ["learning-path", result.learning_path_id]
      });
    }
  });

  const generateLessonMutation = useMutation({
    mutationFn: (nodeId: string) => apiClient.generateLesson(nodeId, 5),
    onSuccess: async (result) => {
      setLessonId(result.lesson_id);
      await queryClient.invalidateQueries({
        queryKey: ["lesson", result.lesson_id]
      });
    }
  });

  const generateQuizMutation = useMutation({
    mutationFn: (id: string) => apiClient.generateQuiz(id, 5),
    onSuccess: (result) => {
      setQuizId(result.quiz_id);
      setQuizResult(result);
      const initialAnswers: Record<string, string> = {};
      for (const item of result.questions) {
        const firstOption = item.options[0];
        if (typeof firstOption === "string") {
          initialAnswers[item.id] = firstOption;
        }
      }
      setQuizAnswers(initialAnswers);
      setAttemptResult(null);
    }
  });

  const submitAttemptMutation = useMutation({
    mutationFn: ({
      currentQuizId,
      answers
    }: {
      currentQuizId: string;
      answers: Record<string, string>;
    }) => apiClient.submitQuizAttempt(currentQuizId, answers),
    onSuccess: (result) => setAttemptResult(result)
  });

  useEffect(() => {
    setQaResult(null);
    setProcessResult(null);
    setEmbedResult(null);
    setQuizResult(null);
    setQuizAnswers({});
    setAttemptResult(null);
    setSelectedFile(null);
  }, [knowledgeBaseId]);

  useEffect(() => {
    setQaResult(null);
    setProcessResult(null);
    setEmbedResult(null);
  }, [documentId]);

  useEffect(() => {
    setQuizResult(null);
    setQuizAnswers({});
    setAttemptResult(null);
  }, [lessonId]);

  const selectedDocument = useMemo(
    () => documentsQuery.data?.find((item) => item.document_id === documentId) ?? null,
    [documentsQuery.data, documentId]
  );

  const pathNodes = useMemo(
    () =>
      learningPathQuery.data?.nodes
        ?.slice()
        .sort((a, b) => a.order_index - b.order_index) ?? [],
    [learningPathQuery.data?.nodes]
  );

  const activeLesson = lessonQuery.data;
  const docStatus = useMemo(() => {
    const selectedStatus = selectedDocument?.status?.toLowerCase() ?? "";
    const processStatus =
      processResult?.document_id === documentId ? processResult.status.toLowerCase() : "";
    const embedStatus =
      embedResult?.document_id === documentId ? embedResult.status.toLowerCase() : "";

    if (embedDocumentMutation.isPending) {
      return "embedding";
    }
    if (processDocumentMutation.isPending) {
      return "processing";
    }
    if (["embedded", "embedding"].includes(embedStatus)) {
      return embedStatus;
    }
    if (["parsed", "processing", "failed"].includes(processStatus)) {
      return processStatus;
    }
    return selectedStatus;
  }, [
    selectedDocument?.status,
    processResult,
    embedResult,
    documentId,
    processDocumentMutation.isPending,
    embedDocumentMutation.isPending
  ]);

  const gate = useMemo(() => {
    const uploadBlocked = !knowledgeBaseId
      ? "Select a knowledge base first."
      : !selectedFile
        ? "Choose a file or use the sample document."
        : null;
    const sampleUploadBlocked = !knowledgeBaseId ? "Select a knowledge base first." : null;
    const processBlocked = !documentId ? "Select a document first." : null;
    const embedBlocked = !documentId
      ? "Select a document first."
      : docStatus && !["parsed", "embedded", "embedding"].includes(docStatus)
        ? `Document status is "${docStatus}". Process document first.`
        : null;
    const qaBlocked = !knowledgeBaseId
      ? "Select a knowledge base first."
      : !documentId
        ? "Select and embed a document first."
        : docStatus !== "embedded"
          ? `Document status is "${docStatus || "unknown"}". Embed document first.`
          : qaQuestion.trim().length === 0
            ? "Enter a question."
            : null;
    const goalBlocked = !knowledgeBaseId
      ? "Select a knowledge base first."
      : goalForm.goal_text.trim().length === 0
        ? "Goal text is required."
        : null;
    const pathBlocked = !learningGoalId ? "Create a learning goal first." : null;
    const lessonBlocked = !learningPathNodeId ? "Select a learning path node first." : null;
    const quizBlocked = !lessonId ? "Generate a lesson first." : null;

    return {
      upload: { blockedReason: uploadBlocked, unblockHint: toUnblockHint(uploadBlocked) },
      sampleUpload: {
        blockedReason: sampleUploadBlocked,
        unblockHint: toUnblockHint(sampleUploadBlocked)
      },
      process: { blockedReason: processBlocked, unblockHint: toUnblockHint(processBlocked) },
      embed: { blockedReason: embedBlocked, unblockHint: toUnblockHint(embedBlocked) },
      qa: { blockedReason: qaBlocked, unblockHint: toUnblockHint(qaBlocked) },
      goal: { blockedReason: goalBlocked, unblockHint: toUnblockHint(goalBlocked) },
      path: { blockedReason: pathBlocked, unblockHint: toUnblockHint(pathBlocked) },
      lesson: { blockedReason: lessonBlocked, unblockHint: toUnblockHint(lessonBlocked) },
      quiz: { blockedReason: quizBlocked, unblockHint: toUnblockHint(quizBlocked) }
    } satisfies Record<string, StepGate>;
  }, [
    knowledgeBaseId,
    selectedFile,
    documentId,
    docStatus,
    qaQuestion,
    goalForm.goal_text,
    learningGoalId,
    learningPathNodeId,
    lessonId
  ]);

  const missingAnswers = quizResult
    ? quizResult.questions.filter((item) => !String(quizAnswers[item.id] ?? "").trim())
        .length
    : 0;
  const submitDisabledReason = !quizId
    ? "Generate a quiz first."
    : missingAnswers > 0
      ? `Answer all questions (${missingAnswers} remaining).`
      : null;

  const stepCompletion = {
    one: Boolean(knowledgeBaseId),
    two: Boolean(documentId),
    three: ["parsed", "embedded", "embedding"].includes(docStatus),
    four: docStatus === "embedded",
    five: Boolean(qaResult),
    six: Boolean(learningGoalId),
    seven: Boolean(learningPathId),
    eight: Boolean(lessonId),
    nine: Boolean(attemptResult)
  };

  const firstIncompleteStep =
    !stepCompletion.one
      ? 1
      : !stepCompletion.two
        ? 2
        : !stepCompletion.three
          ? 3
          : !stepCompletion.four
            ? 4
            : !stepCompletion.five
              ? 5
              : !stepCompletion.six
                ? 6
                : !stepCompletion.seven
                  ? 7
                  : !stepCompletion.eight
                    ? 8
                    : !stepCompletion.nine
                      ? 9
                      : 9;

  const progressSteps = [
    { step: 1, label: "Create KB", complete: stepCompletion.one },
    { step: 2, label: "Upload Doc", complete: stepCompletion.two },
    { step: 3, label: "Process", complete: stepCompletion.three },
    { step: 4, label: "Embed", complete: stepCompletion.four },
    { step: 5, label: "QA", complete: stepCompletion.five },
    { step: 6, label: "Learning Goal", complete: stepCompletion.six },
    { step: 7, label: "Learning Path", complete: stepCompletion.seven },
    { step: 8, label: "Lesson", complete: stepCompletion.eight },
    { step: 9, label: "Quiz Attempt", complete: stepCompletion.nine }
  ].map((item) => ({ ...item, active: item.step === firstIncompleteStep }));

  const currentBlockerReason =
    firstIncompleteStep === 2
      ? gate.upload.blockedReason
      : firstIncompleteStep === 3
        ? gate.process.blockedReason
        : firstIncompleteStep === 4
          ? gate.embed.blockedReason
          : firstIncompleteStep === 5
            ? gate.qa.blockedReason
            : firstIncompleteStep === 6
              ? gate.goal.blockedReason
              : firstIncompleteStep === 7
                ? gate.path.blockedReason
                : firstIncompleteStep === 8
                  ? gate.lesson.blockedReason
                  : firstIncompleteStep === 9
                    ? submitDisabledReason
                    : null;

  const uploadSampleDocument = () => {
    const sampleFile = new File([SAMPLE_DOC_CONTENT], SAMPLE_DOC_FILENAME, {
      type: "text/markdown"
    });
    uploadDocumentMutation.mutate({
      kbId: knowledgeBaseId as string,
      file: sampleFile
    });
  };

  const refreshDocumentStatus = async () => {
    if (!knowledgeBaseId) {
      return;
    }
    await queryClient.invalidateQueries({ queryKey: ["documents", knowledgeBaseId] });
    await documentsQuery.refetch();
  };

  return (
    <DemoShell
      contextPanel={
        <ContextSummary
          knowledgeBaseId={knowledgeBaseId}
          documentId={documentId}
          learningGoalId={learningGoalId}
          learningPathId={learningPathId}
          learningPathNodeId={learningPathNodeId}
          lessonId={lessonId}
          quizId={quizId}
        />
      }
      blockerPanel={
        currentBlockerReason ? (
          <StatePanel tone="warning">
            <span className="font-semibold">Current blocker:</span> {currentBlockerReason}
          </StatePanel>
        ) : (
          <StatePanel tone="success">
            All prerequisites are satisfied for the current step.
          </StatePanel>
        )
      }
      progressPanel={<FlowProgress steps={progressSteps} />}
    >
      <div className="rounded-xl border border-[var(--color-border)] bg-white px-4 py-3 text-sm text-[var(--color-text-secondary)] shadow-[var(--shadow-soft)]">
        <p className="font-medium text-[var(--color-text-primary)]">Ingestion Flow</p>
        <p className="mt-1">
          Steps 1-4 prepare your knowledge for retrieval and QA. If a status looks stale,
          use the refresh action to sync the latest document state.
        </p>
      </div>
      <StepCard
        step={1}
        title="Create Knowledge Base"
        description="Create a KB and set it as the active workspace."
        prerequisites="None"
        blockedReason={kbForm.name.trim().length === 0 ? "Knowledge base name is required." : null}
        unblockHint="Type a name, then click Create Knowledge Base."
      >
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="space-y-1">
            <Label htmlFor="kb-name">Name</Label>
            <Input
              id="kb-name"
              value={kbForm.name}
              onChange={(event) =>
                setKbForm((current) => ({ ...current, name: event.target.value }))
              }
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="kb-topic">Topic</Label>
            <Input
              id="kb-topic"
              value={kbForm.topic}
              onChange={(event) =>
                setKbForm((current) => ({ ...current, topic: event.target.value }))
              }
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="kb-description">Description</Label>
            <Input
              id="kb-description"
              value={kbForm.description}
              onChange={(event) =>
                setKbForm((current) => ({
                  ...current,
                  description: event.target.value
                }))
              }
            />
          </div>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <Button
            onClick={() =>
              createKnowledgeBaseMutation.mutate({
                name: kbForm.name.trim(),
                description: kbForm.description.trim(),
                topic: kbForm.topic.trim()
              })
            }
            disabled={createKnowledgeBaseMutation.isPending || kbForm.name.trim().length === 0}
          >
            {createKnowledgeBaseMutation.isPending ? "Creating..." : "Create Knowledge Base"}
          </Button>
          <div className="min-w-[260px] flex-1">
            <Label htmlFor="kb-select">Active Knowledge Base</Label>
            <Select
              id="kb-select"
              value={knowledgeBaseId ?? ""}
              onChange={(event) => setKnowledgeBaseId(event.target.value || null)}
            >
              <option value="">Select a knowledge base</option>
              {knowledgeBasesQuery.data?.map((kb) => (
                <option key={kb.id} value={kb.id}>
                  {kb.name}
                </option>
              ))}
            </Select>
          </div>
        </div>
        {knowledgeBasesQuery.isLoading ? <StatePanel tone="loading">Loading knowledge bases...</StatePanel> : null}
        {createKnowledgeBaseMutation.data ? (
          <StatePanel tone="success">
            Knowledge base created: {createKnowledgeBaseMutation.data.name} ({createKnowledgeBaseMutation.data.id})
          </StatePanel>
        ) : null}
        {createKnowledgeBaseMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(createKnowledgeBaseMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <StepCard
        step={2}
        title="Upload Document"
        description="Upload a source file into the selected knowledge base."
        prerequisites="Active knowledge base"
        blockedReason={gate.upload.blockedReason}
        unblockHint={gate.upload.unblockHint}
      >
        <div className="space-y-2">
          <Label htmlFor="doc-file">File (.txt, .md, .pdf)</Label>
          <Input
            id="doc-file"
            type="file"
            accept=".txt,.md,.markdown,.pdf,text/plain,text/markdown,application/pdf"
            onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
          />
          <p className="text-xs text-[var(--color-text-muted)]">
            Quick sample: {SAMPLE_DOC_FILENAME} (also at
            {" "}frontend/public/demo/learnflow-demo-sample.md)
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <Button
            onClick={() =>
              uploadDocumentMutation.mutate({
                kbId: knowledgeBaseId as string,
                file: selectedFile as File
              })
            }
            disabled={Boolean(gate.upload.blockedReason) || uploadDocumentMutation.isPending}
          >
            {uploadDocumentMutation.isPending ? "Uploading..." : "Upload Selected File"}
          </Button>
          <Button
            variant="secondary"
            onClick={uploadSampleDocument}
            disabled={Boolean(gate.sampleUpload.blockedReason) || uploadDocumentMutation.isPending}
          >
            {uploadDocumentMutation.isPending ? "Uploading..." : "Upload Sample Document"}
          </Button>
          <Button
            variant="outline"
            onClick={refreshDocumentStatus}
            disabled={!knowledgeBaseId || documentsQuery.isFetching}
          >
            {documentsQuery.isFetching ? "Refreshing..." : "Refresh Document Status"}
          </Button>
          <div className="min-w-[260px] flex-1">
            <Label htmlFor="doc-select">Active Document</Label>
            <Select
              id="doc-select"
              value={documentId ?? ""}
              onChange={(event) => setDocumentId(event.target.value || null)}
              disabled={!knowledgeBaseId}
            >
              <option value="">Select a document</option>
              {documentsQuery.data?.map((doc) => (
                <option key={doc.document_id} value={doc.document_id}>
                  {doc.filename} ({doc.status})
                </option>
              ))}
            </Select>
          </div>
        </div>
        {documentsQuery.isLoading ? <StatePanel tone="loading">Loading documents...</StatePanel> : null}
        {!documentsQuery.isLoading && knowledgeBaseId && (documentsQuery.data?.length ?? 0) === 0 ? (
          <StatePanel tone="warning">No documents yet. Upload a file to continue.</StatePanel>
        ) : null}
        {selectedDocument ? (
          <StatePanel>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium">{selectedDocument.filename}</span>
              <Badge variant={statusVariant(docStatus || selectedDocument.status)}>
                {docStatus || selectedDocument.status}
              </Badge>
              <span className="text-xs text-[var(--color-text-muted)]">
                size={selectedDocument.size} bytes
              </span>
            </div>
          </StatePanel>
        ) : null}
        {uploadDocumentMutation.data ? (
          <StatePanel tone="success">
            Document uploaded: {uploadDocumentMutation.data.filename} ({uploadDocumentMutation.data.document_id})
          </StatePanel>
        ) : null}
        {uploadDocumentMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(uploadDocumentMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <StepCard
        step={3}
        title="Process Document"
        description="Parse and chunk the active document."
        prerequisites="Active document"
        blockedReason={gate.process.blockedReason}
        unblockHint={gate.process.unblockHint}
      >
        <div className="flex flex-wrap items-center gap-2">
          <Button
            onClick={() => processDocumentMutation.mutate(documentId as string)}
            disabled={Boolean(gate.process.blockedReason) || processDocumentMutation.isPending}
          >
            {processDocumentMutation.isPending ? "Processing..." : "Process Document"}
          </Button>
          <Button
            variant="outline"
            onClick={refreshDocumentStatus}
            disabled={!knowledgeBaseId || documentsQuery.isFetching}
          >
            {documentsQuery.isFetching ? "Refreshing..." : "Refresh Status"}
          </Button>
        </div>
        {processResult && processResult.document_id === documentId ? (
          <StatePanel tone={processResult.status === "failed" ? "error" : "success"}>
            Status: {processResult.status}, chunks: {processResult.chunk_count}
            {processResult.error_message ? `, error: ${processResult.error_message}` : ""}
          </StatePanel>
        ) : null}
        {processDocumentMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(processDocumentMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <StepCard
        step={4}
        title="Generate Embeddings"
        description="Embed parsed chunks for retrieval."
        prerequisites="Processed document (status parsed)"
        blockedReason={gate.embed.blockedReason}
        unblockHint={gate.embed.unblockHint}
      >
        <div className="flex flex-wrap items-center gap-2">
          <Button
            onClick={() => embedDocumentMutation.mutate(documentId as string)}
            disabled={Boolean(gate.embed.blockedReason) || embedDocumentMutation.isPending}
          >
            {embedDocumentMutation.isPending ? "Embedding..." : "Embed Document"}
          </Button>
          <Button
            variant="outline"
            onClick={refreshDocumentStatus}
            disabled={!knowledgeBaseId || documentsQuery.isFetching}
          >
            {documentsQuery.isFetching ? "Refreshing..." : "Refresh Status"}
          </Button>
        </div>
        {embedResult && embedResult.document_id === documentId ? (
          <StatePanel tone={embedResult.status === "failed" ? "error" : "success"}>
            Status: {embedResult.status}, embedded: {embedResult.embedded_chunk_count}/
            {embedResult.total_chunks}, skipped: {embedResult.skipped_chunk_count}
            {embedResult.error_message ? `, error: ${embedResult.error_message}` : ""}
          </StatePanel>
        ) : null}
        {embedDocumentMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(embedDocumentMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <StepCard
        step={5}
        title="Ask QA"
        description="Ask grounded questions against selected knowledge."
        prerequisites="Embedded active document and active knowledge base"
        blockedReason={gate.qa.blockedReason}
        unblockHint={gate.qa.unblockHint}
      >
        <div className="grid gap-3 sm:grid-cols-[1fr_120px]">
          <div className="space-y-1">
            <Label htmlFor="qa-question">Question</Label>
            <Textarea
              id="qa-question"
              value={qaQuestion}
              onChange={(event) => setQaQuestion(event.target.value)}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="qa-topk">Top K</Label>
            <Input
              id="qa-topk"
              type="number"
              min={1}
              max={50}
              value={qaTopK}
              onChange={(event) =>
                setQaTopK(Math.max(1, Number(event.target.value || 1)))
              }
            />
          </div>
        </div>
        <Button
          onClick={() =>
            askQuestionMutation.mutate({
              question: qaQuestion.trim(),
              top_k: qaTopK,
              knowledge_base_id: knowledgeBaseId ?? undefined,
              document_id: documentId ?? undefined
            })
          }
          disabled={Boolean(gate.qa.blockedReason) || askQuestionMutation.isPending}
        >
          {askQuestionMutation.isPending ? "Asking..." : "Ask QA"}
        </Button>
        {qaResult ? (
          <div className="space-y-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-subtle)] p-3">
            <h4 className="text-sm font-semibold text-[var(--color-text-primary)]">Answer</h4>
            <p className="whitespace-pre-wrap text-sm text-[var(--color-text-secondary)]">{qaResult.answer}</p>
            <h4 className="pt-1 text-sm font-semibold text-[var(--color-text-primary)]">Sources</h4>
            {qaResult.sources.length === 0 ? (
              <p className="text-sm text-[var(--color-text-muted)]">
                No source entries returned. Try increasing Top K or embedding another document.
              </p>
            ) : (
              <ul className="list-disc space-y-1 pl-5 text-sm text-[var(--color-text-secondary)]">
                {qaResult.sources.map((source) => (
                  <li key={source.chunk_id}>
                    doc={source.document_id}, chunk={source.chunk_index}, score=
                    {source.score.toFixed(4)}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}
        {askQuestionMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(askQuestionMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <div className="rounded-xl border border-[var(--color-border)] bg-white px-4 py-3 text-sm text-[var(--color-text-secondary)] shadow-[var(--shadow-soft)]">
        <p className="font-medium text-[var(--color-text-primary)]">Learning Design Flow</p>
        <p className="mt-1">
          Steps 6-8 turn retrieved knowledge into a goal-driven learning path and lesson.
        </p>
      </div>
      <StepCard
        step={6}
        title="Create Learning Goal"
        description="Define the target outcome for path generation."
        prerequisites="Active knowledge base"
        blockedReason={gate.goal.blockedReason}
        unblockHint={gate.goal.unblockHint}
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1 sm:col-span-2">
            <Label htmlFor="goal-text">Goal</Label>
            <Textarea
              id="goal-text"
              value={goalForm.goal_text}
              onChange={(event) =>
                setGoalForm((current) => ({
                  ...current,
                  goal_text: event.target.value
                }))
              }
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="goal-level">Target level</Label>
            <Input
              id="goal-level"
              value={goalForm.target_level}
              onChange={(event) =>
                setGoalForm((current) => ({
                  ...current,
                  target_level: event.target.value
                }))
              }
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="goal-duration">Duration days</Label>
            <Input
              id="goal-duration"
              type="number"
              min={1}
              value={goalForm.duration_days}
              onChange={(event) =>
                setGoalForm((current) => ({
                  ...current,
                  duration_days: Number(event.target.value || 1)
                }))
              }
            />
          </div>
          <div className="space-y-1 sm:col-span-2">
            <Label htmlFor="goal-background">Background</Label>
            <Textarea
              id="goal-background"
              value={goalForm.background}
              onChange={(event) =>
                setGoalForm((current) => ({
                  ...current,
                  background: event.target.value
                }))
              }
            />
          </div>
        </div>
        <Button
          onClick={() =>
            createLearningGoalMutation.mutate({
              kbId: knowledgeBaseId as string,
              payload: goalForm
            })
          }
          disabled={Boolean(gate.goal.blockedReason) || createLearningGoalMutation.isPending}
        >
          {createLearningGoalMutation.isPending ? "Creating..." : "Create Learning Goal"}
        </Button>
        {createLearningGoalMutation.data ? (
          <StatePanel tone="success">
            Learning goal created: {createLearningGoalMutation.data.id}
          </StatePanel>
        ) : null}
        {createLearningGoalMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(createLearningGoalMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <StepCard
        step={7}
        title="Generate Learning Path"
        description="Generate path and select a node for lesson generation."
        prerequisites="Learning goal created"
        blockedReason={gate.path.blockedReason}
        unblockHint={gate.path.unblockHint}
      >
        <div className="flex flex-wrap items-end gap-2">
          <Button
            onClick={() => generatePathMutation.mutate(learningGoalId as string)}
            disabled={Boolean(gate.path.blockedReason) || generatePathMutation.isPending}
          >
            {generatePathMutation.isPending ? "Generating..." : "Generate Learning Path"}
          </Button>
          <div className="min-w-[260px] flex-1">
            <Label htmlFor="node-select">Active path node (fallback selector)</Label>
            <Select
              id="node-select"
              value={learningPathNodeId ?? ""}
              onChange={(event) => setLearningPathNodeId(event.target.value || null)}
              disabled={pathNodes.length === 0}
            >
              <option value="">Select a path node</option>
              {pathNodes.map((node) => (
                <option key={node.id} value={node.id}>
                  {node.order_index}. {node.title}
                </option>
              ))}
            </Select>
          </div>
        </div>

        {pathNodes.length > 0 ? (
          <LearningPathVisualization
            nodes={pathNodes}
            selectedNodeId={learningPathNodeId}
            onSelectNode={setLearningPathNodeId}
          />
        ) : (
          <StatePanel tone="warning">
            No path nodes yet. Generate a learning path to continue.
          </StatePanel>
        )}

        {generatePathMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(generatePathMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <StepCard
        step={8}
        title="Generate Lesson"
        description="Generate lesson content with citations from selected node."
        prerequisites="Selected learning path node"
        blockedReason={gate.lesson.blockedReason}
        unblockHint={gate.lesson.unblockHint}
      >
        <Button
          onClick={() => generateLessonMutation.mutate(learningPathNodeId as string)}
          disabled={Boolean(gate.lesson.blockedReason) || generateLessonMutation.isPending}
        >
          {generateLessonMutation.isPending ? "Generating..." : "Generate Lesson"}
        </Button>
        {generateLessonMutation.data ? (
          <StatePanel tone="success">
            Lesson generated: {generateLessonMutation.data.lesson_id}
          </StatePanel>
        ) : null}
        {activeLesson ? (
          <div className="space-y-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-subtle)] p-3">
            <h4 className="text-sm font-semibold text-[var(--color-text-primary)]">{activeLesson.title}</h4>
            {activeLesson.summary ? (
              <p className="text-sm text-[var(--color-text-secondary)]">{activeLesson.summary}</p>
            ) : null}
            <article className="max-w-none rounded-md border border-[var(--color-border)] bg-white p-3 text-sm">
              <ReactMarkdown>{activeLesson.content_markdown}</ReactMarkdown>
            </article>
            <div>
              <h5 className="text-sm font-semibold text-[var(--color-text-primary)]">Citations</h5>
              {activeLesson.citations.length === 0 ? (
                <p className="text-sm text-[var(--color-text-muted)]">No citations returned for this lesson.</p>
              ) : (
                <ul className="list-disc pl-5 text-sm text-[var(--color-text-secondary)]">
                  {activeLesson.citations.map((citation) => (
                    <li key={citation.chunk_id}>
                      doc={citation.document_id}, chunk={citation.chunk_index}, score=
                      {citation.score.toFixed(4)}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        ) : null}
        {generateLessonMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(generateLessonMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>

      <div className="rounded-xl border border-[var(--color-border)] bg-white px-4 py-3 text-sm text-[var(--color-text-secondary)] shadow-[var(--shadow-soft)]">
        <p className="font-medium text-[var(--color-text-primary)]">Assessment Flow</p>
        <p className="mt-1">
          Step 9 evaluates understanding from generated lesson material.
        </p>
      </div>
      <StepCard
        step={9}
        title="Generate Quiz and Submit Attempt"
        description="Generate quiz from lesson and submit answers for score and mastery updates."
        prerequisites="Generated lesson"
        blockedReason={gate.quiz.blockedReason}
        unblockHint={gate.quiz.unblockHint}
      >
        <div className="flex flex-wrap items-center gap-2">
          <Button
            onClick={() => generateQuizMutation.mutate(lessonId as string)}
            disabled={Boolean(gate.quiz.blockedReason) || generateQuizMutation.isPending}
          >
            {generateQuizMutation.isPending ? "Generating..." : "Generate Quiz"}
          </Button>
          {quizId ? <Badge variant="success">Quiz ID: {quizId}</Badge> : null}
        </div>

        {quizResult ? (
          <div className="space-y-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-subtle)] p-3">
            <h4 className="text-sm font-semibold text-[var(--color-text-primary)]">{quizResult.title}</h4>
            {quizResult.questions.map((question, index) => {
              const options = question.options.map((item) => String(item));
              return (
                <div
                  key={question.id}
                  className="space-y-1 rounded-md border border-[var(--color-border)] bg-white p-3"
                >
                  <p className="text-sm font-medium text-[var(--color-text-primary)]">
                    {index + 1}. {question.question}
                  </p>
                  <Select
                    value={quizAnswers[question.id] ?? ""}
                    onChange={(event) =>
                      setQuizAnswers((current) => ({
                        ...current,
                        [question.id]: event.target.value
                      }))
                    }
                  >
                    <option value="">Select answer</option>
                    {options.map((option) => (
                      <option key={`${question.id}-${option}`} value={option}>
                        {option}
                      </option>
                    ))}
                  </Select>
                </div>
              );
            })}
            <Button
              onClick={() =>
                submitAttemptMutation.mutate({
                  currentQuizId: quizId as string,
                  answers: quizAnswers
                })
              }
              disabled={Boolean(submitDisabledReason) || submitAttemptMutation.isPending}
            >
              {submitAttemptMutation.isPending ? "Submitting..." : "Submit Quiz Attempt"}
            </Button>
            {submitDisabledReason ? (
              <p className="text-xs text-[var(--color-warning-text)]">{submitDisabledReason}</p>
            ) : null}
          </div>
        ) : null}

        {attemptResult ? (
          <StatePanel tone="success">
            Score: {attemptResult.score.toFixed(4)} | Feedback:{" "}
            {JSON.stringify(attemptResult.feedback)} | Updated mastery:{" "}
            {attemptResult.updated_mastery
              .map((item) => `${item.concept}=${item.mastery_score}`)
              .join(", ")}
          </StatePanel>
        ) : null}
        {generateQuizMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(generateQuizMutation.error)}
            </p>
          </StatePanel>
        ) : null}
        {submitAttemptMutation.error ? (
          <StatePanel tone="error">
            <p className="whitespace-pre-wrap">
              {mapErrorMessage(submitAttemptMutation.error)}
            </p>
          </StatePanel>
        ) : null}
      </StepCard>
    </DemoShell>
  );
}
