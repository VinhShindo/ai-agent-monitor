import { api } from '@/lib/api';
import type { AgentProfile } from './student.service';

export interface LecturerProfile {
  id: number;
  lecturer_code: string;
  full_name: string;
  email: string;
  phone: string | null;
  department: string | null;
  title: string | null;
  specialization: string | null;
  is_advisor: boolean;
}

export interface LecturerNotification {
  id: number;
  sender_name: string;
  title: string;
  content: string;
  notification_type: string;
  is_read: boolean;
  created_at: string;
}

export interface LecturerDashboard {
  full_name: string;
  department: string | null;
  title: string | null;
  total_sections: number;
  total_students: number;
  pending_attendance: number;
  pending_grades: number;
}

export interface CourseSection {
  id: number;
  code: string;
  course_id: number;
  term_id: number;
  lecturer_id: number;
  max_students: number;
  current_students: number;
  room: string | null;
  day_of_week: number | null;
  start_period: number | null;
  end_period: number | null;
  shift: string | null;
  status: string;
  course: {
    id: number;
    code: string;
    name: string;
    credits: number;
  } | null;
}

export interface SectionStudent {
  student_id: number;
  student_code: string;
  full_name: string;
  email: string;
  class_code: string | null;
}

export interface AttendanceRecord {
  student_id: number;
  student_code: string;
  full_name: string;
  status: string;
  note: string | null;
}

export interface SectionGrade {
  enrollment_id: number;
  student_code: string;
  full_name: string;
  attendance_score: number | null;
  midterm1_score: number | null;
  midterm2_score: number | null;
  final_score: number | null;
  total_score_10: number | null;
  letter_grade: string | null;
}

export interface GradeUpdate {
  enrollment_id: number;
  attendance_score?: number;
  midterm1_score?: number;
  midterm2_score?: number;
  midterm3_score?: number;
  final_score?: number;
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

// LecturerNotification is defined above as an alias

export interface ChatResponse {
  response: string;
  session_id: number;
  agent_type?: string;
  agent_profile?: AgentProfile | null;
  system_profile?: AgentProfile | null;
  routing_mode?: 'auto' | 'locked';
  suggestions: string[] | null;
}

export interface AlertSettings {
  auto_alert_enabled: boolean;
  auto_alert_threshold: number;
  alert_send_email: boolean;
  alert_send_notification: boolean;
  reminder_grade_deadline: boolean;
  reminder_class_schedule: boolean;
  auto_alert_frequency: 'daily' | 'weekly';
}

export const lecturerService = {
  async getDashboard(): Promise<LecturerDashboard> {
    return api.get<LecturerDashboard>('/lecturers/dashboard');
  },

  async getSections(termId?: number): Promise<CourseSection[]> {
    return api.get<CourseSection[]>('/lecturers/sections', { term_id: termId });
  },

  async getSectionStudents(sectionId: number): Promise<SectionStudent[]> {
    return api.get<SectionStudent[]>(`/lecturers/sections/${sectionId}/students`);
  },

  async getAttendance(sectionId: number, sessionDate?: string): Promise<AttendanceRecord[]> {
    return api.get<AttendanceRecord[]>(`/lecturers/attendance/${sectionId}`, { session_date: sessionDate });
  },

  async createAttendance(data: {
    section_id: number;
    session_date: string;
    session_number: number;
    attendances: Array<{ student_id: number; status: string; note?: string }>;
  }): Promise<{
    message: string;
    auto_alerted_absent?: number;
    auto_notifications_created?: number;
    auto_emails_sent?: number;
    auto_email_candidates?: number;
    auto_email_failed?: number;
    auto_missing_email?: number;
  }> {
    return api.post('/lecturers/attendance', data);
  },

  async getGrades(sectionId: number): Promise<SectionGrade[]> {
    return api.get<SectionGrade[]>(`/lecturers/grades/${sectionId}`);
  },

  async updateGrades(grades: GradeUpdate[]): Promise<{ message: string; notifications_created?: number; emails_sent?: number }> {
    return api.put('/lecturers/grades', { grades });
  },

  async getDocuments(): Promise<Document[]> {
    return api.get<Document[]>('/lecturers/documents');
  },

  async uploadDocument(data: {
    title: string;
    description?: string;
    category: string;
    course_id?: number;
    major_id?: number;
    is_public: boolean;
    tags?: string[];
  }): Promise<Document> {
    return api.post<Document>('/lecturers/documents', data);
  },

  async getNotifications(): Promise<Notification[]> {
    return api.get<Notification[]>('/lecturers/notifications');
  },

  async sendNotification(data: {
    recipient_ids: number[];
    title: string;
    content: string;
    notification_type: string;
  }): Promise<{ message: string }> {
    return api.post('/lecturers/notifications', data);
  },

  async chatWithAI(message: string, preferredAgent?: string, sessionId?: number): Promise<ChatResponse> {
    return api.post<ChatResponse>('/lecturers/ai-assistant/chat', {
      message,
      preferred_agent: preferredAgent,
      session_id: sessionId,
    });
  },

  async getProfile(): Promise<LecturerProfile> {
    return api.get<LecturerProfile>('/lecturers/profile');
  },

  async updateProfile(data: Partial<{
    email: string;
    phone: string;
    department: string;
    title: string;
    specialization: string;
  }>): Promise<{ message: string }> {
    return api.put<{ message: string }>('/lecturers/profile', data);
  },

  // ─── Alert / Auto-Alert ─────────────────────────────────
  async alertStudents(data: {
    enrollment_ids: number[];
    section_id: number;
    send_email?: boolean;
    send_notification?: boolean;
    custom_message?: string;
    risk_context?: Record<string, { riskScore: number; factors: string[] }>;
  }): Promise<{ message: string; notified: number; emails_sent: number; notifications_created: number; failed_count: number }> {
    return api.post('/lecturers/alert-students', data);
  },

  async getAlertSettings(): Promise<AlertSettings> {
    return api.get<AlertSettings>('/lecturers/alert-settings');
  },

  async updateAlertSettings(settings: AlertSettings): Promise<AlertSettings & { message: string }> {
    return api.put('/lecturers/alert-settings', settings);
  },
};
