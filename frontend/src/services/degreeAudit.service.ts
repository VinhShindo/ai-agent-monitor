import { api } from '@/lib/api';

export interface CourseGroup {
  group_id: string;
  group_name: string;
  credits_required: number;
  courses: Array<{
    course_id: number;
    course_code: string;
    course_name: string;
    credits: number;
  }>;
}

export interface GraduationRequirements {
  total_credits_required: number;
  gpa_required: number;
  groups: CourseGroup[];
  special_requirements?: {
    [key: string]: any;
  };
}

export interface TranscriptMapping {
  fulfilled_groups: Array<{
    group_id: string;
    group_name: string;
    credits_required: number;
    credits_earned: number;
    courses_completed: Array<{
      course_code: string;
      course_name: string;
      credits: number;
      grade: string;
    }>;
  }>;
  total_credits_earned: number;
  gpa: number;
}

export interface GapAnalysisIssue {
  severity: 'error' | 'warning' | 'info';
  category: string;
  message: string;
  details?: any;
}

export interface GapAnalysis {
  missing_credits: number;
  missing_courses: Array<{
    course_code: string;
    course_name: string;
    credits: number;
    group_name: string;
    reason: string;
  }>;
  issues: GapAnalysisIssue[];
  graduation_eligible: boolean;
  estimated_completion_term: string | null;
}

export interface EligibleCourse {
  course_id: number;
  course_code: string;
  course_name: string;
  credits: number;
  group_name: string;
  priority_score: number;
  prerequisites_met: boolean;
  prerequisite_warnings?: string[];
  recommended_term?: number;
}

export interface PrerequisiteCheck {
  course_id: number;
  course_code: string;
  course_name: string;
  can_register: boolean;
  missing_prerequisites: Array<{
    course_code: string;
    course_name: string;
    reason: string;
  }>;
  warnings: string[];
}

export const degreeAuditService = {
  // Get graduation requirements for student
  async getGraduationRequirements(studentId: number): Promise<GraduationRequirements> {
    return api.get(`/api/degree-audit/${studentId}/requirements`);
  },

  // Map transcript to requirements
  async mapTranscriptToRequirements(studentId: number): Promise<TranscriptMapping> {
    return api.get(`/api/degree-audit/${studentId}/transcript-mapping`);
  },

  // Get gap analysis
  async getGapAnalysis(studentId: number): Promise<GapAnalysis> {
    return api.get(`/api/degree-audit/${studentId}/gap-analysis`);
  },

  // Get eligible courses for registration
  async getEligibleCourses(studentId: number, termId?: number): Promise<EligibleCourse[]> {
    return api.get(`/api/degree-audit/${studentId}/eligible-courses`, {
      term_id: termId,
    });
  },

  // Check prerequisites for specific course
  async checkPrerequisites(studentId: number, courseId: number): Promise<PrerequisiteCheck> {
    return api.get(`/api/degree-audit/${studentId}/check-prerequisites/${courseId}`);
  },

  // Get progress summary
  async getProgressSummary(studentId: number): Promise<{
    total_credits_earned: number;
    total_credits_required: number;
    completion_percentage: number;
    gpa: number;
    academic_standing: string;
    estimated_graduation_term: string | null;
  }> {
    return api.get(`/api/degree-audit/${studentId}/progress`);
  },
};
