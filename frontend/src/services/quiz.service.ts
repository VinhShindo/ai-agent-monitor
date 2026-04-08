import { api } from '@/lib/api';

export interface QuizListItem {
  id: number;
  title: string;
  description?: string | null;
  status: 'draft' | 'published' | 'closed';
  time_limit_minutes: number;
  pass_score: number;
  max_attempts: number;
  question_count: number;
  ai_generated: boolean;
  source_document_name?: string | null;
  created_at: string;
  attempt_count?: number;
  my_attempt_count?: number;
  my_best_score?: number | null;
  can_attempt?: boolean;
}

export interface QuizOption {
  key: string;
  text: string;
}

export interface QuizQuestion {
  id: number;
  question_text: string;
  question_type: 'multiple_choice' | 'multi_select' | 'true_false';
  options: QuizOption[];
  order_index: number;
  points: number;
  correct_answers?: string[];
  explanation?: string | null;
}

export interface QuizAttemptStart {
  attempt_id: number;
  quiz_id: number;
  title: string;
  time_limit_minutes: number;
  questions: QuizQuestion[];
  started_at: string;
}

export interface AttemptAnswerReview {
  question_id: number;
  question_text: string;
  selected_answers: string[];
  correct_answers: string[];
  is_correct: boolean;
  explanation?: string | null;
  points_earned: number;
  points_max: number;
}

export interface SubmitResult {
  attempt_id: number;
  score: number;
  correct_count: number;
  total_questions: number;
  passed: boolean;
  time_spent_seconds?: number | null;
  answers_review?: AttemptAnswerReview[];
}

export interface LeaderboardEntry {
  rank: number;
  user_id: number;
  full_name: string;
  student_code?: string | null;
  best_score: number;
  attempts: number;
  best_time_seconds?: number | null;
  submitted_at?: string | null;
  is_me: boolean;
}

export interface GlobalLeaderboardEntry {
  rank: number;
  user_id: number;
  full_name: string;
  student_code?: string | null;
  avg_score: number;
  max_score: number;
  total_attempts: number;
  quizzes_done: number;
  is_me: boolean;
}

export interface GenerateFromFileParams {
  title: string;
  num_questions?: number;
  difficulty?: 'easy' | 'medium' | 'hard';
  time_limit_minutes?: number;
  pass_score?: number;
  max_attempts?: number;
  course_section_id?: number;
  description?: string;
}

export const quizService = {
  // ── Lecturer ──────────────────────────────────────

  async generateFromFile(file: File, params: GenerateFromFileParams): Promise<{ quiz_id: number; question_count: number; message: string }> {
    const form = new FormData();
    form.append('file', file);
    form.append('title', params.title);
    form.append('num_questions', String(params.num_questions ?? 10));
    form.append('difficulty', params.difficulty ?? 'medium');
    form.append('time_limit_minutes', String(params.time_limit_minutes ?? 30));
    form.append('pass_score', String(params.pass_score ?? 50));
    form.append('max_attempts', String(params.max_attempts ?? 3));
    if (params.description) form.append('description', params.description);
    if (params.course_section_id) form.append('course_section_id', String(params.course_section_id));
    return api.postFormData('/quiz/generate-from-file', form);
  },

  async generateFromText(body: {
    text: string;
    title: string;
    num_questions?: number;
    difficulty?: string;
    time_limit_minutes?: number;
    pass_score?: number;
    max_attempts?: number;
    description?: string;
    course_section_id?: number;
  }): Promise<{ quiz_id: number; question_count: number; message: string }> {
    return api.post('/quiz/generate-from-text', body);
  },

  async getMyQuizzes(): Promise<QuizListItem[]> {
    return api.get('/quiz/my-quizzes');
  },

  async getQuizDetailLecturer(quizId: number): Promise<QuizListItem & { questions: QuizQuestion[] }> {
    return api.get(`/quiz/${quizId}/detail-lecturer`);
  },

  async publishQuiz(quizId: number): Promise<{ message: string }> {
    return api.patch(`/quiz/${quizId}/publish`, {});
  },

  async closeQuiz(quizId: number): Promise<{ message: string }> {
    return api.patch(`/quiz/${quizId}/close`, {});
  },

  async deleteQuiz(quizId: number): Promise<{ message: string }> {
    return api.delete(`/quiz/${quizId}`);
  },

  async updateQuizSettings(quizId: number, settings: Partial<QuizListItem>): Promise<{ message: string }> {
    return api.put(`/quiz/${quizId}/settings`, settings);
  },

  // ── Student ───────────────────────────────────────

  async getAvailableQuizzes(): Promise<QuizListItem[]> {
    return api.get('/quiz/available');
  },

  async startQuiz(quizId: number): Promise<QuizAttemptStart> {
    return api.post(`/quiz/${quizId}/start`, {});
  },

  async submitQuiz(
    quizId: number,
    attemptId: number,
    answers: { question_id: number; selected_answers: string[] }[],
    time_spent_seconds?: number,
  ): Promise<SubmitResult> {
    return api.post(`/quiz/${quizId}/submit/${attemptId}`, { answers, time_spent_seconds });
  },

  async getMyAttempts(quizId: number): Promise<{
    attempt_id: number; score: number; correct_count: number;
    total_questions: number; time_spent_seconds?: number; submitted_at?: string;
  }[]> {
    return api.get(`/quiz/${quizId}/my-attempts`);
  },

  async getLeaderboard(quizId: number, limit = 20): Promise<{ quiz_title: string; leaderboard: LeaderboardEntry[] }> {
    return api.get(`/quiz/${quizId}/leaderboard`, { limit });
  },

  async getGlobalLeaderboard(limit = 20): Promise<{ leaderboard: GlobalLeaderboardEntry[] }> {
    return api.get('/quiz/leaderboard/global', { limit });
  },
};
