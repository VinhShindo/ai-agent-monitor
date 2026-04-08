import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "@/contexts/AuthContext";
import { ThemeProvider } from "@/contexts/ThemeContext";

// Auth pages
import Login from "./pages/Login";
import ForgotPassword from "./pages/ForgotPassword";
import ChangePassword from "./pages/ChangePassword";

// Student pages
import StudentDashboard from "./pages/student/StudentDashboard";
import StudentProfile from "./pages/student/StudentProfile";
import StudentGrades from "./pages/student/StudentGrades";
import StudentTimetable from "./pages/student/StudentTimetable";
import StudentEnrollments from "./pages/student/StudentEnrollments";
import StudentCurriculum from "./pages/student/StudentCurriculum";
import StudentStudyPlan from "./pages/student/StudentStudyPlan";
import StudentAttendance from "./pages/student/StudentAttendance";
import StudentFinance from "./pages/student/StudentFinance";
import StudentFinanceHistory from "./pages/student/StudentFinanceHistory";
import StudentDocuments from "./pages/student/StudentDocuments";
import StudentAIAdvisor from "./pages/student/StudentAIAdvisor";
import StudentAdvisingHistory from "./pages/student/StudentAdvisingHistory";
import StudentNotifications from "./pages/student/StudentNotifications";
import StudentDegreeAudit from "./pages/student/StudentDegreeAudit";
import StudentTasks from "./pages/student/StudentTasks";
import StudentAgentPanel from "./pages/student/StudentAgentPanel";
import StudentRanking from "./pages/student/StudentRanking";
import StudentFeedback from './pages/student/StudentFeedback';
import StudentGoals from './pages/student/StudentGoals';
import StudentRoadmap from './pages/student/StudentRoadmap';
import VoiceChat from './pages/VoiceChat';
import AcademicPredictionPage from './pages/AcademicPrediction';
import OpenMAICPage from './pages/OpenMAICPage';
// Lecturer pages
import LecturerDashboard from "./pages/lecturer/LecturerDashboard";
import LecturerSections from "./pages/lecturer/LecturerSections";
import LecturerSectionStudents from "./pages/lecturer/LecturerSectionStudents";
import LecturerAttendance from "./pages/lecturer/LecturerAttendance";
import LecturerGrades from "./pages/lecturer/LecturerGrades";
import LecturerDocuments from "./pages/lecturer/LecturerDocuments";
import LecturerNotifications from "./pages/lecturer/LecturerNotifications";
import LecturerAIAssistant from "./pages/lecturer/LecturerAIAssistant";import LecturerTimetable from './pages/lecturer/LecturerTimetable';
import LecturerFeedback from './pages/lecturer/LecturerFeedback';
import LecturerZaloManagement from './pages/lecturer/LecturerZaloManagement';
import LecturerZaloDetail from './pages/lecturer/LecturerZaloDetail';
import LecturerAgentPanel from "./pages/lecturer/LecturerAgentPanel";
import LecturerProfile from "./pages/lecturer/LecturerProfile";
import LecturerQuiz from "./pages/lecturer/LecturerQuiz";
import LecturerStatistics from "./pages/lecturer/LecturerStatistics";
import StudentQuiz from "./pages/student/StudentQuiz";

// Advisor pages
import AdvisorDashboard from "./pages/advisor/AdvisorDashboard";
import AdvisorClasses from "./pages/advisor/AdvisorClasses";
import AdvisorStudents from "./pages/advisor/AdvisorStudents";
import AdvisorStudentDetail from "./pages/advisor/AdvisorStudentDetail";
import AdvisorAdvisingSession from "./pages/advisor/AdvisorAdvisingSession";
import AdvisorAdvisingHistory from "./pages/advisor/AdvisorAdvisingHistory";
import AdvisorNotifications from "./pages/advisor/AdvisorNotifications";
import AdvisorAISupport from "./pages/advisor/AdvisorAISupport";
import AdvisorAgentPanel from "./pages/advisor/AdvisorAgentPanel";
import AdvisorStatistics from "./pages/advisor/AdvisorStatistics";
import AdvisorAtRisk from "./pages/advisor/AdvisorAtRisk";
import AdvisorClassGrades from "./pages/advisor/AdvisorClassGrades";
import AdvisorRecommendations from "./pages/advisor/AdvisorRecommendations";
import AdvisorSchedule from "./pages/advisor/AdvisorSchedule";
import AdvisorProfile from "./pages/advisor/AdvisorProfile";

// Staff pages
import StaffDashboard from "./pages/staff/StaffDashboard";
import StaffCohorts from "./pages/staff/StaffCohorts";
import StaffMajors from "./pages/staff/StaffMajors";
import StaffCohortMajors from "./pages/staff/StaffCohortMajors";
import StaffCourses from "./pages/staff/StaffCourses";
import StaffCoursePrerequisites from "./pages/staff/StaffCoursePrerequisites";
import StaffCurriculum from "./pages/staff/StaffCurriculum";
import StaffTerms from "./pages/staff/StaffTerms";
import StaffClassAdmin from "./pages/staff/StaffClassAdmin";
import StaffCourseSections from "./pages/staff/StaffCourseSections";
import StaffAssignLecturer from "./pages/staff/StaffAssignLecturer";
import StaffFinanceSummary from "./pages/staff/StaffFinanceSummary";
import StaffFinanceTransactions from "./pages/staff/StaffFinanceTransactions";
import StaffDocuments from "./pages/staff/StaffDocuments";
import StaffNotifications from "./pages/staff/StaffNotifications";
import StaffReports from "./pages/staff/StaffReports";
import StaffAnalytics from "./pages/staff/StaffAnalytics";
import StaffAIAnalytics from "./pages/staff/StaffAIAnalytics";
import StaffStatistics from "./pages/staff/StaffStatistics";
import StaffProfile from "./pages/staff/StaffProfile";

// Admin pages
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminUsers from "./pages/admin/AdminUsers";
import AdminRoles from "./pages/admin/AdminRoles";
import AdminSystemConfig from "./pages/admin/AdminSystemConfig";
import AdminDataImport from "./pages/admin/AdminDataImport";
import AdminVectorIndex from "./pages/admin/AdminVectorIndex";
import AdminAILogs from "./pages/admin/AdminAILogs";
import AdminMonitoring from "./pages/admin/AdminMonitoring";
import AdminAgentMonitoring from "./pages/admin/AdminAgentMonitoring";
import AdminAgentPanel from "./pages/admin/AdminAgentPanel";
import AdminAISettings from "./pages/admin/AdminAISettings";
import AdminProfile from "./pages/admin/AdminProfile";

// Social Chat
import GroupChat from "./pages/GroupChat";

import NotFound from "./pages/NotFound";

const DocumentationPage = lazy(() => import('./pages/DocumentationPage'));

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <ThemeProvider>
    <AuthProvider>
      <TooltipProvider>
        <Toaster />
        <Sonner />
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Navigate to="/login" replace />} />
            <Route path="/login" element={<Login />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/change-password" element={<ChangePassword />} />

            {/* Student routes */}
            <Route path="/student/dashboard" element={<StudentDashboard />} />
            <Route path="/student/profile" element={<StudentProfile />} />
            <Route path="/student/grades" element={<StudentGrades />} />
            <Route path="/student/timetable" element={<StudentTimetable />} />
            <Route path="/student/enrollments" element={<StudentEnrollments />} />
            <Route path="/student/curriculum" element={<StudentCurriculum />} />
            <Route path="/student/study-plan" element={<StudentStudyPlan />} />
            <Route path="/student/attendance" element={<StudentAttendance />} />
            <Route path="/student/finance" element={<StudentFinance />} />
            <Route path="/student/finance-history" element={<StudentFinanceHistory />} />
            <Route path="/student/documents" element={<StudentDocuments />} />
            <Route path="/student/ai-advisor" element={<StudentAIAdvisor />} />
            <Route path="/student/advising-history" element={<StudentAdvisingHistory />} />
            <Route path="/student/notifications" element={<StudentNotifications />} />
            <Route path="/student/degree-audit" element={<StudentDegreeAudit />} />
            <Route path="/student/tasks" element={<StudentTasks />} />
            <Route path="/student/agent-panel" element={<StudentAgentPanel />} />
            <Route path="/student/ranking" element={<StudentRanking />} />
            <Route path="/student/quiz" element={<StudentQuiz />} />
            <Route path="/student/feedback" element={<StudentFeedback />} />
            <Route path="/student/goals" element={<StudentGoals />} />
            <Route path="/student/roadmap" element={<StudentRoadmap />} />
            <Route path="/student/academic-prediction" element={<AcademicPredictionPage />} />

            {/* Lecturer routes */}
            <Route path="/lecturer/dashboard" element={<LecturerDashboard />} />
            <Route path="/lecturer/sections" element={<LecturerSections />} />
            <Route path="/lecturer/section-students" element={<LecturerSectionStudents />} />
            <Route path="/lecturer/attendance" element={<LecturerAttendance />} />
            <Route path="/lecturer/grades" element={<LecturerGrades />} />
            <Route path="/lecturer/documents" element={<LecturerDocuments />} />
            <Route path="/lecturer/notifications" element={<LecturerNotifications />} />
            <Route path="/lecturer/ai-assistant" element={<LecturerAIAssistant />} />
            <Route path="/lecturer/agent-panel" element={<LecturerAgentPanel />} />
            <Route path="/lecturer/profile" element={<LecturerProfile />} />
            <Route path="/lecturer/quiz" element={<LecturerQuiz />} />
            <Route path="/lecturer/statistics" element={<LecturerStatistics />} />
            <Route path="/lecturer/timetable" element={<LecturerTimetable />} />
            <Route path="/lecturer/feedback" element={<LecturerFeedback />} />
            <Route path="/lecturer/zalo" element={<LecturerZaloManagement />} />
            <Route path="/lecturer/zalo/:groupId" element={<LecturerZaloDetail />} />
            <Route path="/lecturer/academic-prediction" element={<AcademicPredictionPage />} />

            {/* Advisor routes */}
            <Route path="/advisor/dashboard" element={<AdvisorDashboard />} />
            <Route path="/advisor/classes" element={<AdvisorClasses />} />
            <Route path="/advisor/students" element={<AdvisorStudents />} />
            <Route path="/advisor/students/:id" element={<AdvisorStudentDetail />} />
            <Route path="/advisor/advising-session" element={<AdvisorAdvisingSession />} />
            <Route path="/advisor/advising-history" element={<AdvisorAdvisingHistory />} />
            <Route path="/advisor/notifications" element={<AdvisorNotifications />} />
            <Route path="/advisor/ai-support" element={<AdvisorAISupport />} />
            <Route path="/advisor/agent-panel" element={<AdvisorAgentPanel />} />
            <Route path="/advisor/statistics" element={<AdvisorStatistics />} />
            <Route path="/advisor/at-risk" element={<AdvisorAtRisk />} />
            <Route path="/advisor/class-grades" element={<AdvisorClassGrades />} />
            <Route path="/advisor/recommendations" element={<AdvisorRecommendations />} />
            <Route path="/advisor/schedule" element={<AdvisorSchedule />} />
            <Route path="/advisor/profile" element={<AdvisorProfile />} />
            <Route path="/advisor/academic-prediction" element={<AcademicPredictionPage />} />

            {/* Staff routes */}
            <Route path="/staff/dashboard" element={<StaffDashboard />} />
            <Route path="/staff/cohorts" element={<StaffCohorts />} />
            <Route path="/staff/majors" element={<StaffMajors />} />
            <Route path="/staff/cohort-majors" element={<StaffCohortMajors />} />
            <Route path="/staff/courses" element={<StaffCourses />} />
            <Route path="/staff/course-prerequisites" element={<StaffCoursePrerequisites />} />
            <Route path="/staff/curriculum" element={<StaffCurriculum />} />
            <Route path="/staff/terms" element={<StaffTerms />} />
            <Route path="/staff/class-admin" element={<StaffClassAdmin />} />
            <Route path="/staff/course-sections" element={<StaffCourseSections />} />
            <Route path="/staff/assign-lecturer" element={<StaffAssignLecturer />} />
            <Route path="/staff/finance-summary" element={<StaffFinanceSummary />} />
            <Route path="/staff/finance-transactions" element={<StaffFinanceTransactions />} />
            <Route path="/staff/documents" element={<StaffDocuments />} />
            <Route path="/staff/notifications" element={<StaffNotifications />} />
            <Route path="/staff/reports" element={<StaffReports />} />
            <Route path="/staff/analytics" element={<StaffAnalytics />} />
            <Route path="/staff/ai-analytics" element={<StaffAIAnalytics />} />
            <Route path="/staff/statistics" element={<StaffStatistics />} />
            <Route path="/staff/profile" element={<StaffProfile />} />
            <Route path="/staff/academic-prediction" element={<AcademicPredictionPage />} />

            {/* Admin routes */}
            <Route path="/admin/dashboard" element={<AdminDashboard />} />
            <Route path="/admin/users" element={<AdminUsers />} />
            <Route path="/admin/roles" element={<AdminRoles />} />
            <Route path="/admin/system-config" element={<AdminSystemConfig />} />
            <Route path="/admin/data-import" element={<AdminDataImport />} />
            <Route path="/admin/vector-index" element={<AdminVectorIndex />} />
            <Route path="/admin/ai-logs" element={<AdminAILogs />} />
            <Route path="/admin/monitoring" element={<AdminMonitoring />} />
            <Route path="/admin/agent-monitoring" element={<AdminAgentMonitoring />} />
            <Route path="/admin/agent-panel" element={<AdminAgentPanel />} />
            <Route path="/admin/ai-settings" element={<AdminAISettings />} />
            <Route path="/admin/profile" element={<AdminProfile />} />

            {/* Voice Chat - Available for all users */}
            <Route path="/voice-chat" element={<VoiceChat />} />

            {/* OpenMAIC Classroom - Available for all authenticated users */}
            <Route path="/openmaic" element={<OpenMAICPage />} />

            {/* Social Chat - Available for all users */}
            <Route path="/social" element={<GroupChat />} />

            {/* Documentation - Available for all authenticated users */}
            <Route
              path="/docs"
              element={
                <Suspense fallback={<div className="min-h-screen flex items-center justify-center text-sm text-slate-500">Đang tải tài liệu...</div>}>
                  <DocumentationPage />
                </Suspense>
              }
            />

            <Route path="*" element={<NotFound />} />
          </Routes>
        </BrowserRouter>
      </TooltipProvider>
    </AuthProvider>
    </ThemeProvider>
  </QueryClientProvider>
);

export default App;
