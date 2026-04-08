import { api } from '@/lib/api';

export interface LecturerItem {
  id: number;
  full_name: string;
  email: string;
  employee_code: string;
  department: string;
}

export interface Cohort {
  id: number;
  code: string;
  name: string;
  start_year: number;
  total_credits: number;
  is_active?: boolean;
  end_year?: number;
  student_count?: number;
  status?: string;
}

export interface Major {
  id: number;
  code: string;
  name: string;
  description?: string | null;
  is_active?: boolean;
  total_credits?: number | null;
  department?: string | null;
  student_count?: number;
  status?: string;
}

export interface Course {
  id: number;
  code: string;
  name: string;
  credits: number;
  student_count?: number;
  theory_periods?: number;
  practice_periods?: number;
  description?: string | null;
  is_active?: boolean;
  course_type?: string;
  department?: string | null;
  status?: string;
}

export interface CourseSection {
  id: number;
  code: string;
  course_id: number;
  term_id: number;
  lecturer_id: number | null;
  max_students: number;
  current_students: number;
  room: string | null;
  day_of_week?: number | null;
  start_period?: number | null;
  end_period?: number | null;
  shift?: string | null;
  status?: string;
  schedule?: string | null;
  lecturer_name?: string | null;
  course?: Course;
}

export interface Term {
  id: number;
  code: string;
  name: string;
  academic_year?: string;
  semester?: number;
  start_date: string;
  end_date: string;
  registration_start: string | null;
  registration_end: string | null;
  is_current?: boolean;
  status?: string;
}

export interface ClassAdmin {
  id: number;
  code: string;
  name: string;
  cohort_id: number;
  major_id: number;
  advisor_id: number | null;
  cohort_name?: string | null;
  major_name?: string | null;
  advisor_name?: string | null;
  student_count?: number;
  status?: string;
}

export interface StaffDashboard {
  total_students: number;
  total_lecturers: number;
  total_sections: number;
  total_courses: number;
  current_term: Term | null;
}

export interface FinanceSummary {
  total_expected: number;
  total_paid: number;
  total_debt: number;
  payment_rate: number;
}

export interface Transaction {
  id: number;
  student_id: number;
  student_code: string;
  student_name: string;
  amount: number;
  transaction_type: string;
  description: string;
  status: string;
  created_at: string;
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

export interface CohortMajor {
  id: number;
  cohort_id: number;
  major_id: number;
  cohort?: Cohort;
  major?: Major;
}

export interface CoursePrerequisite {
  id: number;
  course_id: number;
  prerequisite_id: number;
  prerequisite_type: string;
  course?: Course;
  prerequisite?: Course;
}

export const staffService = {
  async getDashboard(): Promise<StaffDashboard> {
    return api.get<StaffDashboard>('/staff/dashboard');
  },

  async getCohorts(): Promise<Cohort[]> {
    return api.get<Cohort[]>('/staff/cohorts');
  },

  async createCohort(data: Omit<Cohort, 'id'>): Promise<Cohort> {
    return api.post<Cohort>('/staff/cohorts', data);
  },

  async updateCohort(id: number, data: Partial<Cohort>): Promise<Cohort> {
    return api.put<Cohort>(`/staff/cohorts/${id}`, data);
  },

  async deleteCohort(id: number): Promise<void> {
    return api.delete(`/staff/cohorts/${id}`);
  },

  async getMajors(): Promise<Major[]> {
    return api.get<Major[]>('/staff/majors');
  },

  async createMajor(data: Omit<Major, 'id'>): Promise<Major> {
    return api.post<Major>('/staff/majors', data);
  },

  async updateMajor(id: number, data: Partial<Major>): Promise<Major> {
    return api.put<Major>(`/staff/majors/${id}`, data);
  },

  async deleteMajor(id: number): Promise<void> {
    return api.delete(`/staff/majors/${id}`);
  },

  async getCourses(): Promise<Course[]> {
    return api.get<Course[]>('/staff/courses');
  },

  async createCourse(data: Omit<Course, 'id'>): Promise<Course> {
    return api.post<Course>('/staff/courses', data);
  },

  async updateCourse(id: number, data: Partial<Course>): Promise<Course> {
    return api.put<Course>(`/staff/courses/${id}`, data);
  },

  async deleteCourse(id: number): Promise<void> {
    return api.delete(`/staff/courses/${id}`);
  },

  async getCourseSections(termId?: number): Promise<CourseSection[]> {
    return api.get<CourseSection[]>('/staff/course-sections', termId ? { term_id: termId } : undefined);
  },

  async createCourseSection(data: Omit<CourseSection, 'id' | 'current_students' | 'course'>): Promise<CourseSection> {
    return api.post<CourseSection>('/staff/course-sections', data);
  },

  async updateCourseSection(id: number, data: Partial<CourseSection>): Promise<CourseSection> {
    return api.put<CourseSection>(`/staff/course-sections/${id}`, data);
  },

  async deleteCourseSection(id: number): Promise<void> {
    return api.delete(`/staff/course-sections/${id}`);
  },

  async getTerms(): Promise<Term[]> {
    return api.get<Term[]>('/staff/terms');
  },

  async createTerm(data: Omit<Term, 'id'>): Promise<Term> {
    return api.post<Term>('/staff/terms', data);
  },

  async updateTerm(id: number, data: Partial<Term>): Promise<Term> {
    return api.put<Term>(`/staff/terms/${id}`, data);
  },

  async getClasses(): Promise<ClassAdmin[]> {
    return api.get<ClassAdmin[]>('/staff/classes');
  },

  async createClass(data: Omit<ClassAdmin, 'id'>): Promise<ClassAdmin> {
    return api.post<ClassAdmin>('/staff/classes', data);
  },

  async updateClass(id: number, data: Partial<ClassAdmin>): Promise<ClassAdmin> {
    return api.put<ClassAdmin>(`/staff/classes/${id}`, data);
  },

  async deleteClass(id: number): Promise<void> {
    return api.delete(`/staff/classes/${id}`);
  },

  async getFinanceSummary(termId?: number): Promise<FinanceSummary> {
    return api.get<FinanceSummary>('/staff/finance/summary', termId ? { term_id: termId } : undefined);
  },

  async getTransactions(params?: { status?: string; page?: number; limit?: number }): Promise<Transaction[]> {
    return api.get<Transaction[]>('/staff/finance/transactions', params);
  },

  async analyzeData(query: string): Promise<{ response: string }> {
    return api.post('/staff/ai-analytics/query', { query });
  },

  async analyzeRisk(data?: { student_id?: number; class_id?: number }): Promise<RiskAnalysis> {
    return api.post<RiskAnalysis>('/staff/ai-analytics/risk', data || {});
  },

  async getLecturers(): Promise<LecturerItem[]> {
    return api.get<LecturerItem[]>('/staff/lecturers');
  },

  async assignLecturerToSection(sectionId: number, lecturerId: number): Promise<void> {
    return api.put(`/staff/course-sections/${sectionId}/lecturer?lecturer_id=${lecturerId}`, {});
  },

  async getCohortMajors(cohortId?: number): Promise<CohortMajor[]> {
    return api.get<CohortMajor[]>('/staff/cohort-majors', cohortId ? { cohort_id: cohortId } : undefined);
  },

  async createCohortMajor(data: { cohort_id: number; major_id: number }): Promise<CohortMajor> {
    return api.post<CohortMajor>('/staff/cohort-majors', data);
  },

  async deleteCohortMajor(id: number): Promise<void> {
    return api.delete(`/staff/cohort-majors/${id}`);
  },

  async getCoursePrerequisites(courseId?: number): Promise<CoursePrerequisite[]> {
    return api.get<CoursePrerequisite[]>('/staff/course-prerequisites', courseId ? { course_id: courseId } : undefined);
  },

  async createCoursePrerequisite(data: { course_id: number; prerequisite_id: number; prerequisite_type: string }): Promise<CoursePrerequisite> {
    return api.post<CoursePrerequisite>('/staff/course-prerequisites', data);
  },

  async deleteCoursePrerequisite(id: number): Promise<void> {
    return api.delete(`/staff/course-prerequisites/${id}`);
  },
};
