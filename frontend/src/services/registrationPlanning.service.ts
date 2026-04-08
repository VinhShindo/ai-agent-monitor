import { api } from '@/lib/api';

export interface RegistrationCourse {
  course_id: number;
  course_code: string;
  course_name: string;
  credits: number;
  section_id?: number;
  section_code?: string;
  instructor?: string;
  schedule?: Array<{
    day_of_week: number;
    start_time: string;
    end_time: string;
    room?: string;
  }>;
}

export interface RegistrationOption {
  option_id: string; // 'A', 'B', or 'C'
  option_name: string;
  strategy: string;
  courses: RegistrationCourse[];
  total_credits: number;
  pros: string[];
  cons: string[];
  risks: string[];
  recommendation_score: number;
  estimated_workload: string;
  schedule_quality_score?: number;
}

export interface RegistrationPlanResponse {
  student_id: number;
  student_code: string;
  term_id: number;
  term_name: string;
  options: RegistrationOption[];
  generated_at: string;
  context: {
    current_gpa: number;
    total_credits_earned: number;
    academic_standing: string;
    student_preferences?: any;
  };
}

export interface ScheduleConflictCheck {
  has_conflicts: boolean;
  conflicts: Array<{
    course1: {
      course_code: string;
      course_name: string;
    };
    course2: {
      course_code: string;
      course_name: string;
    };
    conflict_type: 'time_overlap' | 'same_timeslot';
    details: string;
  }>;
}

export interface CourseRecommendation {
  course_id: number;
  course_code: string;
  course_name: string;
  credits: number;
  recommendation_reason: string;
  priority_level: 'high' | 'medium' | 'low';
  fits_criteria: string[];
}

export const registrationPlanningService = {
  // Generate registration options (A/B/C)
  async generateRegistrationOptions(
    studentId: number,
    termId: number,
    preferences?: {
      max_credits?: number;
      preferred_course_ids?: number[];
      avoid_morning_classes?: boolean;
      avoid_friday_classes?: boolean;
      [key: string]: any;
    }
  ): Promise<RegistrationPlanResponse> {
    return api.post(`/api/registration-planning/${studentId}/generate-options`, {
      term_id: termId,
      preferences,
    });
  },

  // Check schedule conflicts
  async checkScheduleConflicts(
    studentId: number,
    courseIds: number[]
  ): Promise<ScheduleConflictCheck> {
    return api.post(`/api/registration-planning/${studentId}/check-conflicts`, {
      course_ids: courseIds,
    });
  },

  // Get course recommendations
  async getCourseRecommendations(
    studentId: number,
    termId: number,
    criteria?: {
      focus_on_required?: boolean;
      target_gpa?: number;
      max_credits?: number;
    }
  ): Promise<CourseRecommendation[]> {
    return api.get(`/api/registration-planning/${studentId}/recommendations`, {
      term_id: termId,
      ...criteria,
    });
  },

  // Save registration draft
  async saveRegistrationDraft(
    studentId: number,
    termId: number,
    courseIds: number[],
    optionId?: string
  ): Promise<{
    draft_id: number;
    status: string;
    message: string;
  }> {
    return api.post(`/api/registration-planning/${studentId}/save-draft`, {
      term_id: termId,
      course_ids: courseIds,
      option_id: optionId,
    });
  },

  // Validate registration plan
  async validateRegistrationPlan(
    studentId: number,
    termId: number,
    courseIds: number[]
  ): Promise<{
    is_valid: boolean;
    errors: Array<{
      type: 'prerequisite' | 'credit_limit' | 'schedule_conflict' | 'other';
      message: string;
      affected_courses?: string[];
    }>;
    warnings: string[];
    total_credits: number;
  }> {
    return api.post(`/api/registration-planning/${studentId}/validate`, {
      term_id: termId,
      course_ids: courseIds,
    });
  },
};
