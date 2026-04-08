import { api } from '@/lib/api';

export interface AcademicRiskResult {
  risk_probability: number;
  risk_level: string;
  is_alert: boolean;
  recommendation: string;
}

export interface SubjectRiskResult {
  term_id?: number | null;
  subject_name: string;
  fail_probability: number;
  risk_level: string;
  recommendation: string;
}

export interface CareerAdviceResult {
  recommended_major: string;
  probabilities: Record<string, number>;
  analysis: string;
}

export interface FinalExamRoadmapItem {
  week: string;
  focus: string;
  actions: string;
  target: string;
}

export interface FinalExamCourseProjection {
  section_id: number;
  course_code: string;
  course_name: string;
  attendance_score: number;
  midterm_avg: number;
  predicted_final_score: number;
  predicted_total_score: number;
  required_final_for_pass: number | null;
  required_final_for_kha: number | null;
  required_final_for_gioi: number | null;
  confidence: 'actual' | 'medium' | 'low';
  risk_level: 'CAO' | 'TRUNG_BINH' | 'THAP';
  advice: string;
  roadmap: FinalExamRoadmapItem[];
}

export interface FinalExamProjectionResult {
  term_id: number | null;
  summary: string;
  courses: FinalExamCourseProjection[];
}

export interface AcademicPredictionResult {
  student_id: number;
  student_code: string;
  gpa_forecast: number | null;
  academic_risk: AcademicRiskResult | null;
  subject_analysis: SubjectRiskResult[];
  final_exam_projection: FinalExamProjectionResult;
  career_advice: CareerAdviceResult | null;
}

export const academicPredictionService = {
  async getMyPrediction(termId?: number): Promise<AcademicPredictionResult> {
    return api.get<AcademicPredictionResult>('/ai/academic/predictions/me', {
      term_id: termId,
    });
  },

  async getStudentPrediction(studentId: number, termId?: number): Promise<AcademicPredictionResult> {
    return api.get<AcademicPredictionResult>(`/ai/academic/predictions/${studentId}`, {
      term_id: termId,
    });
  },

  async getStudentPredictionByCode(studentCode: string, termId?: number): Promise<AcademicPredictionResult> {
    return api.get<AcademicPredictionResult>(`/ai/academic/predictions/by-code/${encodeURIComponent(studentCode)}`, {
      term_id: termId,
    });
  },
};
