export { authService } from './auth.service';
export { studentService } from './student.service';
export { lecturerService } from './lecturer.service';
export { advisorService } from './advisor.service';
export { staffService } from './staff.service';
export { documentService } from './document.service';
export { notificationService } from './notification.service';
export { adminService } from './admin.service';
export { ChatStreamService } from './chatStreamService';
export { taskService } from './task.service';
export { degreeAuditService } from './degreeAudit.service';
export { registrationPlanningService } from './registrationPlanning.service';
export { academicPredictionService } from './academicPrediction.service';

export type { LoginResponse, UserProfile } from './auth.service';
export type { ReActStreamEvent } from './chatStreamService';
export type {
  Task,
  TaskType,
  TaskStatus,
  TaskPriority,
  TaskStats,
  CreateTaskRequest,
} from './task.service';
export type {
  GraduationRequirements,
  GapAnalysis,
  EligibleCourse,
} from './degreeAudit.service';
export type {
  RegistrationOption,
  RegistrationPlanResponse,
} from './registrationPlanning.service';
export type {
  AcademicPredictionResult,
  AcademicRiskResult,
  SubjectRiskResult,
  CareerAdviceResult,
} from './academicPrediction.service';
export type {
  StudentProfile,
  StudentDashboard,
  CurriculumItem,
  StudyPlan,
  StudyPlanSemester,
  StudyPlanCourse,
  StudyPlanNode,
  StudyPlanMilestone,
  StudyPlanDependency,
  StudyPlanRecommendation,
  AIStudyPlan,
  Enrollment,
  TimetableItem,
  Grade,
  Attendance,
  FinanceSummary,
  Transaction,
  Document,
  Notification,
  ChatResponse,
  ChatHistoryMessage,
  ChatHistoryResponse,
  ChatConversationItem,
  ChatConversationList,
  AdvisingSession,
  ChatImageAttachment,
  AgentProfile,
  Citation,
  CitationsData,
} from './student.service';
export type {
  LecturerDashboard,
  LecturerProfile,
  CourseSection,
  SectionStudent,
  AttendanceRecord,
  SectionGrade,
  GradeUpdate,
  Notification as LecturerNotification,
  Document as LecturerDocument,
  ChatResponse as LecturerChatResponse,
} from './lecturer.service';
export type {
  AdvisorDashboard,
  ClassAdmin,
  AdvisedStudent,
  StudentDetail,
  RiskAnalysis,
  AdvisingSession as AdvisorSession,
} from './advisor.service';
export type {
  StaffDashboard,
  Cohort,
  Major,
  Course as StaffCourse,
  CourseSection as StaffCourseSection,
  Term,
  ClassAdmin as StaffClassAdmin,
  FinanceSummary as StaffFinanceSummary,
  Transaction as StaffTransaction,
  LecturerItem,
  CohortMajor as StaffCohortMajor,
  CoursePrerequisite as StaffCoursePrerequisite,
} from './staff.service';
export type {
  Document as DocumentFile,
  DocumentUpload,
} from './document.service';
export type {
  Notification as GlobalNotification,
  SendNotificationPayload,
  UserRole as NotificationTargetRole,
} from './notification.service';
export type {
  SystemHealth,
  DetailedHealth,
  MonitoringData,
  VectorIndexInfo,
  VectorIndex,
  UserResponse as AdminUserResponse,
  RoleResponse,
  SystemConfig,
  AILog,
  AILogsResponse,
} from './admin.service';
