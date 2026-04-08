import { api } from '@/lib/api';

// ─── Types ───────────────────────────────────────────────

export interface SectionStat {
  section_id: number;
  section_code: string;
  course_id: number;
  course_name: string;
  course_code: string;
  term_name: string;
  term_id: number;
  student_count: number;
  max_students: number;
  fill_rate: number;
  grade_distribution: Record<string, number>;
  pass_rate: number | null;
  attendance_rate: number | null;
}

export interface LecturerStats {
  lecturer_id: number;
  total_sections: number;
  total_students: number;
  overall_pass_rate: number | null;
  overall_attendance_rate: number | null;
  sections: SectionStat[];
  terms_available: { id: number; name: string }[];
  selected_term_id: number | null;
}

export interface ClassStat {
  class_id: number;
  class_code: string;
  class_name: string;
  major_name: string;
  cohort_name: string;
  student_count: number;
  avg_gpa: number | null;
  warning_count: number;
  status_breakdown: {
    normal: number;
    warning: number;
    probation: number;
    suspended: number;
  };
}

export interface AdvisorStats {
  advisor_id: number;
  total_classes: number;
  total_students: number;
  academic_status: {
    normal: number;
    warning: number;
    probation: number;
    suspended: number;
  };
  avg_gpa: number | null;
  gpa_risk: { below_1: number; below_2: number };
  enrollment_status: Record<string, number>;
  classes: ClassStat[];
}

export interface StaffStats {
  totals: {
    students: number;
    lecturers: number;
    courses: number;
    sections: number;
    active_terms: number;
  };
  academic_status: {
    normal: number;
    warning: number;
    probation: number;
    suspended: number;
  };
  avg_gpa: number | null;
  gpa_below_2: number;
  section_fill_rate: number | null;
  grade_distribution: Record<string, number>;
  enrollment_status: Record<string, number>;
  by_major: { major_name: string; student_count: number; avg_gpa: number | null }[];
  by_cohort: { cohort_name: string; student_count: number }[];
  finance_summary: {
    total_fee?: number;
    total_debt?: number;
    paid_amount?: number;
    paid_rate?: number;
  } | null;
}

// ─── API calls ───────────────────────────────────────────

export const getLecturerStats = (termId?: number): Promise<LecturerStats> =>
  api.get<LecturerStats>('/analytics/lecturer', termId ? { term_id: termId } : undefined);

export const getAdvisorStats = (): Promise<AdvisorStats> =>
  api.get<AdvisorStats>('/analytics/advisor');

export const getStaffStats = (): Promise<StaffStats> =>
  api.get<StaffStats>('/analytics/staff');
