import { api } from '@/lib/api';

export interface StudentProfile {
  id: number;
  student_code: string;
  full_name: string;
  email: string;
  phone: string | null;
  date_of_birth: string | null;
  gender: string | null;
  citizen_id: string | null;
  nationality: string | null;
  ethnicity: string | null;
  address: string | null;
  cohort_code: string;
  major_name: string;
  class_code: string | null;
  current_semester: number;
  total_credits_earned: number;
  gpa_10: number | null;
  gpa_4: number | null;
  academic_status: string;
  enrollment_status: string;
  advisor_name: string | null;
  advisor_email: string | null;
  advisor_phone: string | null;
}

export interface StudentDashboard {
  student_code: string;
  full_name: string;
  gpa_10: number | null;
  gpa_4: number | null;
  total_credits_earned: number;
  total_credits_required: number;
  current_term: string | null;
  enrolled_courses: number;
  pending_tuition: number;
  unread_notifications: number;
  academic_status: string;
}

export interface CurriculumItem {
  semester: number;
  course_code: string;
  course_name: string;
  credits: number;
  is_required: boolean;
  status: string;
  grade: string | null;
  prerequisites: string[];
}

export interface StudyPlanCourse {
  course_code: string;
  course_name: string;
  credits: number;
  status: string;
  is_required: boolean;
}

export interface StudyPlanSemester {
  semester: number;
  courses: StudyPlanCourse[];
}

export interface StudyPlanMilestone {
  label: string;
  deadline?: string | null;
  milestone_type?: string | null;
}

export interface StudyPlanNode {
  id: string;
  title: string;
  semester: string;
  description: string;
  status: string;
  credits?: number | null;
  skills: string[];
  milestones: StudyPlanMilestone[];
  career_roles: string[];
}

export interface StudyPlanDependency {
  source: string;
  target: string;
  label?: string | null;
}

export interface StudyPlanRecommendation {
  focus_area: string;
  summary: string;
  actions: string[];
  priority: 'high' | 'medium' | 'low';
}

export interface CareerPath {
  role: string;
  readiness: string;
  description: string;
  unlocked_after: string[];
  key_skills: string[];
  suggested_actions: string[];
  hiring_trend?: string | null;
}

export interface AIStudyPlan {
  overview: string;
  timeline: StudyPlanNode[];
  dependencies: StudyPlanDependency[];
  recommendations: StudyPlanRecommendation[];
  career_paths: CareerPath[];
}

export interface StudyPlan {
  total_credits_required: number;
  total_credits_earned: number;
  progress_percent: number;
  semesters: StudyPlanSemester[];
  ai_plan?: AIStudyPlan | null;
  ai_plan_generated_at?: string | null;
}

export interface Enrollment {
  id: number;
  section_id: number;
  course_code: string;
  course_name: string;
  credits: number;
  lecturer_name: string | null;
  room: string | null;
  schedule: string | null;
  status: string;
  enrolled_at: string;
}

export interface TimetableItem {
  day_of_week: number;
  start_period: number;
  end_period: number;
  course_code: string;
  course_name: string;
  room: string | null;
  lecturer_name: string | null;
}

export interface ExamScheduleItem {
  course_code: string;
  course_name: string;
  credits: number;
  exam_type: 'midterm' | 'final';
  exam_date: string | null;
  exam_time: string | null;
  exam_room: string | null;
  lecturer_name: string | null;
}

export interface AvailableSectionItem {
  section_id: number;
  section_code: string;
  course_code: string;
  course_name: string;
  credits: number;
  lecturer_name: string | null;
  room: string | null;
  day_of_week: number | null;
  start_period: number | null;
  end_period: number | null;
  schedule_text: string | null;
  current_students: number;
  max_students: number;
  prerequisites: string[];
  prereqs_met: boolean;
  has_conflict: boolean;
}

export interface Grade {
  course_code: string;
  course_name: string;
  credits: number;
  attendance_score: number | null;
  midterm1_score: number | null;
  midterm2_score: number | null;
  final_score: number | null;
  total_score_10: number | null;
  total_score_4: number | null;
  letter_grade: string | null;
  is_passed: boolean | null;
  term: string;
}

export interface Attendance {
  course_code: string;
  course_name: string;
  session_date: string;
  session_number: number;
  status: string;
  note: string | null;
}

export interface FinanceSummary {
  term: string;
  tuition_fee: number;
  discount: number;
  paid_amount: number;
  debt_amount: number;
  payment_deadline: string | null;
  status: string;
}

export interface Transaction {
  id: number;
  amount: number;
  transaction_type: string;
  payment_method: string | null;
  reference_code: string | null;
  note: string | null;
  transaction_date: string;
}

export interface Document {
  id: number;
  title: string;
  description: string | null;
  category: string;
  course_id: number | null;
  major_id: number | null;
  is_public: boolean;
  file_path: string | null;
  file_type: string | null;
  file_size: number | null;
  uploaded_by: number;
  created_at: string;
  tags: string[];
}

export interface Notification {
  id: number;
  sender_name: string;
  title: string;
  content: string;
  notification_type: string;
  is_read: boolean;
  created_at: string;
}

export interface AgentProfile {
  type: string;
  display_name: string;
  title?: string;
  avatar?: string;
  description?: string;
}

export interface Citation {
  document_id: number;
  document_title: string;
  excerpt: string;
  similarity: number;
  metadata?: {
    category?: string;
    file_type?: string;
    page_number?: number;
    [key: string]: any;
  };
}

export interface CitationsData {
  citations: Citation[];
  confidence: 'high' | 'medium' | 'low' | 'none';
}

export interface ChatResponse {
  response: string;
  session_id: number;
  agent_type?: string;
  agent_profile?: AgentProfile | null;
  system_profile?: AgentProfile | null;
  routing_mode?: 'auto' | 'locked';
  suggestions: string[] | null;
  citations?: CitationsData;
  tasks?: Array<{
    id: number;
    task_type: string;
    title: string;
    status: string;
    priority: string;
    created_at: string;
  }> | null;  // Tasks created by agent
}

export interface ChatImageAttachment {
  name: string;
  mime_type: string;
  data_url: string;
}

export interface ChatHistoryMessage {
  role: 'user' | 'assistant';
  content: string;
  agent_type?: string;
  agent_name?: string;
  created_at: string;
  citations?: CitationsData;
}

export interface ChatHistoryResponse {
  session_id: number;
  title?: string | null;
  summary?: string | null;
  messages: ChatHistoryMessage[];
}

export interface ChatConversationItem {
  id: number;
  title: string;
  preview?: string | null;
  summary?: string | null;
  last_activity_at?: string | null;
}

export interface ChatConversationList {
  conversations: ChatConversationItem[];
}

export interface AdvisingSession {
  id: number;
  student_id: number;
  student_code: string;
  student_name: string;
  advisor_id: number | null;
  advisor_name: string | null;
  session_type: string;
  topic: string;
  summary: string | null;
  status: string;
  created_at: string;
  closed_at: string | null;
}

export const studentService = {
  async getProfile(): Promise<StudentProfile> {
    return api.get<StudentProfile>('/students/profile');
  },

  async updateProfile(data: Partial<StudentProfile>): Promise<{ message: string }> {
    return api.put('/students/profile', data);
  },

  async getDashboard(): Promise<StudentDashboard> {
    return api.get<StudentDashboard>('/students/dashboard');
  },

  async getCurriculum(): Promise<CurriculumItem[]> {
    return api.get<CurriculumItem[]>('/students/curriculum');
  },

  async getStudyPlan(options?: { regenerate?: boolean }): Promise<StudyPlan> {
    return api.get<StudyPlan>('/students/study-plan', options?.regenerate ? { regenerate: options.regenerate } : undefined);
  },

  async regenerateStudyPlan(): Promise<StudyPlan> {
    return api.post<StudyPlan>('/students/study-plan/regenerate');
  },

  async getEnrollments(termId?: number): Promise<Enrollment[]> {
    return api.get<Enrollment[]>('/students/enrollments', { term_id: termId });
  },

  async createEnrollment(sectionId: number): Promise<Enrollment> {
    return api.post<Enrollment>('/students/enrollments', { section_id: sectionId });
  },

  async cancelEnrollment(enrollmentId: number): Promise<{ message: string }> {
    return api.delete(`/students/enrollments/${enrollmentId}`);
  },

  async getAvailableSections(): Promise<AvailableSectionItem[]> {
    return api.get<AvailableSectionItem[]>('/students/available-sections');
  },

  async registerSection(sectionId: number): Promise<Enrollment> {
    return api.post<Enrollment>('/students/enrollments', { section_id: sectionId });
  },

  async getTimetable(): Promise<TimetableItem[]> {
    return api.get<TimetableItem[]>('/students/timetable');
  },

  async getExamSchedule(): Promise<ExamScheduleItem[]> {
    return api.get<ExamScheduleItem[]>('/students/exam-schedule');
  },

  async getGrades(termId?: number): Promise<Grade[]> {
    return api.get<Grade[]>('/students/grades', { term_id: termId });
  },

  async getAttendance(sectionId?: number): Promise<Attendance[]> {
    return api.get<Attendance[]>('/students/attendance', { section_id: sectionId });
  },

  async getFinance(): Promise<FinanceSummary> {
    return api.get<FinanceSummary>('/students/finance');
  },

  async getFinanceHistory(): Promise<Transaction[]> {
    return api.get<Transaction[]>('/students/finance/history');
  },

  async getDocuments(category?: string, courseId?: number): Promise<Document[]> {
    return api.get<Document[]>('/students/documents', { category, course_id: courseId });
  },

  async getNotifications(unreadOnly?: boolean): Promise<Notification[]> {
    return api.get<Notification[]>('/students/notifications', { unread_only: unreadOnly });
  },

  async chatWithAI(
    message: string,
    preferredAgent?: string,
    sessionId?: number,
    modelPreference?: string,
    imageAttachments?: ChatImageAttachment[]
  ): Promise<ChatResponse> {
    return api.post<ChatResponse>('/students/ai-advisor/chat', {
      message,
      preferred_agent: preferredAgent,
      session_id: sessionId,
      model_preference: modelPreference || 'fast',  // Default to fast
      image_attachments: imageAttachments && imageAttachments.length ? imageAttachments : undefined,
    });
  },

  async getAIChatHistory(): Promise<ChatHistoryResponse> {
    return api.get<ChatHistoryResponse>('/students/ai-advisor/history');
  },

  async getAIChatHistoryBySession(sessionId: number): Promise<ChatHistoryResponse> {
    return api.get<ChatHistoryResponse>('/students/ai-advisor/history', { session_id: sessionId });
  },

  async getAIConversations(): Promise<ChatConversationList> {
    return api.get<ChatConversationList>('/students/ai-advisor/conversations');
  },

  async createAIConversation(title?: string): Promise<ChatConversationItem> {
    return api.post<ChatConversationItem>('/students/ai-advisor/conversations', { title });
  },

  async renameAIConversation(conversationId: number, title: string): Promise<ChatConversationItem> {
    return api.patch<ChatConversationItem>(`/students/ai-advisor/conversations/${conversationId}`, { title });
  },

  async getAdvisingHistory(): Promise<AdvisingSession[]> {
    return api.get<AdvisingSession[]>('/students/advising-history');
  },

  async sendAdvisingRequest(topic: string): Promise<AdvisingSession> {
    return api.post<AdvisingSession>('/students/advising-sessions', { topic });
  },

  async getAdvisorSchedule(): Promise<{
    advisor_name: string;
    available_slots: Array<{
      schedule_id: number;
      date: string;
      day_name: string;
      start_time: string;
      end_time: string;
      location: string;
      meeting_mode: string;
      slot_duration: number;
      is_booked: boolean;
    }>;
    my_meetings: Array<{
      meeting_id: number;
      date: string | null;
      start_time: string | null;
      end_time: string | null;
      location: string;
      meeting_mode: string;
      status: string;
      topic: string;
      meeting_type: string;
      advisor_notes: string | null;
    }>;
  }> {
    return api.get('/students/advisor-schedule');
  },

  async bookMeeting(data: {
    schedule_id: number;
    slot_date: string;
    topic: string;
    meeting_type?: string;
    student_notes?: string;
  }): Promise<{ message: string; meeting_id: number; date: string; start_time: string; location: string }> {
    return api.post('/students/book-meeting', data);
  },

  async cancelMeeting(meetingId: number): Promise<{ message: string }> {
    return api.delete(`/students/cancel-meeting/${meetingId}`);
  },

  async submitAbsenceRequest(data: {
    enrollment_id: number;
    absence_date: string;
    reason: string;
  }): Promise<{ message: string }> {
    return api.post('/students/absence-request', data);
  },

  // ── Course Feedback ──
  async submitFeedback(data: {
    section_id: number;
    rating: number;
    content_rating?: number;
    teaching_rating?: number;
    comment?: string;
    is_anonymous?: boolean;
  }): Promise<{ message: string }> {
    return api.post('/students/feedback', data);
  },

  async getMyFeedbacks(): Promise<Array<{
    id: number;
    section_id: number;
    section_code: string | null;
    course_name: string | null;
    rating: number;
    content_rating: number | null;
    teaching_rating: number | null;
    comment: string | null;
    is_anonymous: boolean;
    created_at: string;
  }>> {
    return api.get('/students/feedback');
  },

  // ── Direct Messages ──
  async getAdvisorUserId(): Promise<{ advisor_user_id: number; advisor_name: string | null }> {
    return api.get('/students/advisor-user-id');
  },
};

