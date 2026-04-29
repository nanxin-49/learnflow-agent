import { create } from "zustand";

type DemoStore = {
  knowledgeBaseId: string | null;
  documentId: string | null;
  learningGoalId: string | null;
  learningPathId: string | null;
  learningPathNodeId: string | null;
  lessonId: string | null;
  quizId: string | null;
  setKnowledgeBaseId: (value: string | null) => void;
  setDocumentId: (value: string | null) => void;
  setLearningGoalId: (value: string | null) => void;
  setLearningPathId: (value: string | null) => void;
  setLearningPathNodeId: (value: string | null) => void;
  setLessonId: (value: string | null) => void;
  setQuizId: (value: string | null) => void;
};

export const useDemoStore = create<DemoStore>((set) => ({
  knowledgeBaseId: null,
  documentId: null,
  learningGoalId: null,
  learningPathId: null,
  learningPathNodeId: null,
  lessonId: null,
  quizId: null,
  setKnowledgeBaseId: (value) =>
    set(() => ({
      knowledgeBaseId: value,
      documentId: null,
      learningGoalId: null,
      learningPathId: null,
      learningPathNodeId: null,
      lessonId: null,
      quizId: null
    })),
  setDocumentId: (value) =>
    set(() => ({
      documentId: value,
      lessonId: null,
      quizId: null
    })),
  setLearningGoalId: (value) =>
    set(() => ({
      learningGoalId: value,
      learningPathId: null,
      learningPathNodeId: null,
      lessonId: null,
      quizId: null
    })),
  setLearningPathId: (value) =>
    set(() => ({
      learningPathId: value,
      learningPathNodeId: null,
      lessonId: null,
      quizId: null
    })),
  setLearningPathNodeId: (value) =>
    set(() => ({
      learningPathNodeId: value,
      lessonId: null,
      quizId: null
    })),
  setLessonId: (value) =>
    set(() => ({
      lessonId: value,
      quizId: null
    })),
  setQuizId: (value) =>
    set(() => ({
      quizId: value
    }))
}));
