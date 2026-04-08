import { api } from '@/lib/api';

export interface AdvisorDashboard {
  full_name: string;
  total_classes: number;
  total_students: number;
  warning_students: number;
  pending_sessions: number;
}

export interface ClassAdmin {
  id: number;
  code: string;
  name: string;
  cohort_id: number;
  major_id: number;
  advisor_id: number;
}

export interface AdvisedStudent {
  id: number;
  student_code: string;
  full_name: string;
  email: string;
  class_code: string | null;
  gpa_10: number | null;
  gpa_4: number | null;
  credits_earned: number;
  academic_status: string;
}

export interface StudentDetail {
  profile: {
    id: number;
    user_id: number;
    student_code: string;
    full_name: string;
    email: string;
    phone: string | null;
    class_code: string | null;
    cohort: string;
    major: string;
    gpa_10: number | null;
    gpa_4: number | null;
    credits_earned: number;
    academic_status: string;
  };
  grades_count: number;
  enrollments_count: number;
}

export interface AdvisingSession {
  id: number;
  student_id: number;
  student_code: string | null;
  student_name: string | null;
  advisor_id: number;
  advisor_name: string;
  session_type: string;
  topic: string;
  summary: string | null;
  status: string;
  created_at: string;
  closed_at: string | null;
}

export interface RiskAnalysis {
  analysis: string;
  risk_students: Array<{
    student_code: string;
    full_name: string;
    risk_level: string;
    reasons: string[];
  }>;
  recommendations: string[];
}

export const advisorService = {
  async getDashboard(): Promise<AdvisorDashboard> {
    return api.get<AdvisorDashboard>('/advisors/dashboard');
  },

  async getClasses(): Promise<ClassAdmin[]> {
    return api.get<ClassAdmin[]>('/advisors/classes');
  },

  async getStudents(classId?: number): Promise<AdvisedStudent[]> {
    return api.get<AdvisedStudent[]>('/advisors/students', { class_id: classId });
  },

  async getStudentDetail(studentId: number): Promise<StudentDetail> {
    return api.get<StudentDetail>(`/advisors/students/${studentId}`);
  },

  async createAdvisingSession(data: {
    student_id: number;
    topic: string;
    summary?: string;
  }): Promise<AdvisingSession> {
    return api.post<AdvisingSession>('/advisors/advising-sessions', data);
  },

  async getAdvisingHistory(studentId?: number): Promise<AdvisingSession[]> {
    return api.get<AdvisingSession[]>('/advisors/advising-history', { student_id: studentId });
  },

  async sendNotification(data: {
    recipient_ids: number[];
    title: string;
    content: string;
    notification_type: string;
  }): Promise<{ message: string }> {
    return api.post('/advisors/notifications', data);
  },

  async analyzeRisk(data: {
    student_id?: number;
    class_id?: number;
  }): Promise<RiskAnalysis> {
    return api.post<RiskAnalysis>('/advisors/ai-support/analyze', data);
  },
};
