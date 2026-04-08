import { AppLayout } from '@/components/layout/AppLayout';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Loader2 } from 'lucide-react';
import {
    FolderOpen, Mic, Shield, Sparkles
} from 'lucide-react';
import { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { advisorService } from '@/services';
import type { AdvisedStudent, AdvisingSession } from '@/services/advisor.service';
import {
    CaseManagement,
    MeetingCopilot,
    EarlyWarningDashboard,
    type AdvisingCase,
    type MeetingSession,
    type StudentWarning,
    type ClassSummary,
} from '@/components/agent';

// ─────────────────────────────────────────────
// Data transformers
// ─────────────────────────────────────────────
function buildCases(sessions: AdvisingSession[]): AdvisingCase[] {
    return sessions.map((s, i) => ({
        id: String(s.id),
        studentCode: s.student_code || 'N/A',
        studentName: s.student_name || 'N/A',
        topic: s.topic,
        summary: s.summary || undefined,
        status: s.status === 'closed' ? 'closed' as const
            : s.status === 'resolved' ? 'resolved' as const
                : s.status === 'follow_up' ? 'follow_up' as const
                    : i % 3 === 0 ? 'in_progress' as const : 'open' as const,
        priority: i < 2 ? 'high' as const : i < 4 ? 'medium' as const : 'low' as const,
        createdAt: s.created_at,
        updatedAt: s.created_at,
        closedAt: s.closed_at || undefined,
        sessionCount: 1,
        lastSessionDate: s.created_at,
        aiNotes: i < 3 ? 'Sinh viên cần được hỗ trợ thêm về phương pháp học tập và quản lý thời gian.' : undefined,
        tags: i % 2 === 0 ? ['học tập', 'GPA'] : ['tâm lý', 'hướng nghiệp'],
    }));
}

function buildWarnings(students: AdvisedStudent[]): StudentWarning[] {
    return students.map(s => {
        const gpa = s.gpa_10 ?? 0;
        const warningLevel: StudentWarning['warningLevel'] =
            gpa < 4 ? 'critical' : gpa < 5.5 ? 'warning' : gpa < 7 ? 'watch' : 'normal';
        const trend: StudentWarning['trend'] =
            gpa < 4 ? 'declining' : gpa > 7 ? 'improving' : 'stable';

        const riskReasons: string[] = [];
        if (gpa < 5) riskReasons.push(`GPA thấp: ${gpa.toFixed(1)}`);
        if (s.academic_status === 'Cảnh báo') riskReasons.push('Cảnh báo học vụ');
        if (s.credits_earned < 30) riskReasons.push('Tín chỉ tích lũy thấp');

        return {
            studentId: s.id,
            studentCode: s.student_code,
            fullName: s.full_name,
            classCode: s.class_code || undefined,
            gpa10: s.gpa_10,
            creditsEarned: s.credits_earned,
            warningLevel,
            riskReasons,
            trend,
            aiRecommendation: warningLevel !== 'normal'
                ? 'AI đề xuất lên lịch gặp mặt cố vấn và theo dõi tiến trình học tập hàng tuần.'
                : undefined,
        };
    });
}

function buildClassSummaries(students: AdvisedStudent[]): ClassSummary[] {
    const classMap = new Map<string, AdvisedStudent[]>();
    students.forEach(s => {
        const code = s.class_code || 'Khác';
        if (!classMap.has(code)) classMap.set(code, []);
        classMap.get(code)!.push(s);
    });

    return Array.from(classMap.entries()).map(([code, studs]) => {
        const atRisk = studs.filter(s => (s.gpa_10 ?? 0) < 5.5).length;
        const avgGpa = studs.reduce((sum, s) => sum + (s.gpa_10 ?? 0), 0) / studs.length;
        return {
            classCode: code,
            className: code,
            totalStudents: studs.length,
            atRisk,
            avgGpa,
            warningBreakdown: {
                critical: studs.filter(s => (s.gpa_10 ?? 0) < 4).length,
                warning: studs.filter(s => (s.gpa_10 ?? 0) >= 4 && (s.gpa_10 ?? 0) < 5.5).length,
                watch: studs.filter(s => (s.gpa_10 ?? 0) >= 5.5 && (s.gpa_10 ?? 0) < 7).length,
                normal: studs.filter(s => (s.gpa_10 ?? 0) >= 7).length,
            },
        };
    });
}

function buildSampleMeeting(students: AdvisedStudent[]): MeetingSession {
    const student = students[0];
    return {
        id: 'meeting-1',
        studentCode: student?.student_code || 'N/A',
        studentName: student?.full_name || 'N/A',
        topic: 'Tư vấn học tập kỳ mới',
        date: new Date().toISOString(),
        duration: 30,
        notes: [
            { id: 'n1', timestamp: new Date(Date.now() - 1200000).toISOString(), speaker: 'advisor', content: 'Chào em. Kỳ vừa rồi em học thế nào?' },
            { id: 'n2', timestamp: new Date(Date.now() - 1100000).toISOString(), speaker: 'student', content: 'Dạ em gặp khó khăn với môn Cấu trúc dữ liệu, em bị điểm thấp ạ.' },
            { id: 'n3', timestamp: new Date(Date.now() - 900000).toISOString(), speaker: 'advisor', content: 'Em có tham gia đầy đủ các buổi học không? Và có thực hành bài tập về nhà không?' },
        ],
        followUps: [
            { id: 'f1', title: 'Đăng ký lớp phụ đạo CTDL', assignedTo: 'student', isCompleted: false },
            { id: 'f2', title: 'Gửi tài liệu bổ sung qua email', assignedTo: 'advisor', dueDate: new Date(Date.now() + 86400000).toISOString(), isCompleted: false },
            { id: 'f3', title: 'Lên lịch gặp lại sau 2 tuần', assignedTo: 'advisor', isCompleted: false },
        ],
        aiSummary: 'Sinh viên gặp khó khăn với môn CTDL do chưa thực hành đủ và thiếu nền tảng lập trình cơ bản. Cần hỗ trợ bổ sung kiến thức nền và luyện tập thường xuyên hơn.',
        aiKeyPoints: [
            'Điểm CTDL thấp — thiếu thực hành',
            'Nền tảng lập trình C++ chưa vững',
            'Cần tham gia lớp phụ đạo',
        ],
        aiSentiment: 'concerned',
        status: 'ongoing',
    };
}

// ─────────────────────────────────────────────
// Main Page
// ─────────────────────────────────────────────
export default function AdvisorAgentPanel() {
    const navigate = useNavigate();
    const [loading, setLoading] = useState(true);
    const [students, setStudents] = useState<AdvisedStudent[]>([]);
    const [sessions, setSessions] = useState<AdvisingSession[]>([]);
    const [meetingSession, setMeetingSession] = useState<MeetingSession | null>(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [studs, hist] = await Promise.all([
                    advisorService.getStudents(),
                    advisorService.getAdvisingHistory(),
                ]);
                setStudents(studs);
                setSessions(hist);
                if (studs.length > 0) {
                    setMeetingSession(buildSampleMeeting(studs));
                }
            } catch (err) {
                console.error('Error fetching advisor data:', err);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    const cases = useMemo(() => buildCases(sessions), [sessions]);
    const warnings = useMemo(() => buildWarnings(students), [students]);
    const classSummaries = useMemo(() => buildClassSummaries(students), [students]);

    const atRiskCount = warnings.filter(w => w.warningLevel !== 'normal').length;
    const openCases = cases.filter(c => c.status === 'open' || c.status === 'in_progress').length;

    if (loading) {
        return (
            <AppLayout title="Agent Panel" subtitle="Trợ lý AI cho cố vấn học tập">
                <div className="flex items-center justify-center h-64">
                    <Loader2 className="h-8 w-8 animate-spin" />
                </div>
            </AppLayout>
        );
    }

    return (
        <AppLayout
            title="AI Agent Panel"
            subtitle="Bộ công cụ AI hỗ trợ cố vấn học tập"
        >
            <Tabs defaultValue="warning" className="space-y-4">
                <TabsList className="flex flex-wrap h-auto gap-1 bg-slate-100/80 p-1">
                    <TabsTrigger value="warning" className="flex items-center gap-1.5 text-xs">
                        <Shield className="h-3.5 w-3.5" />
                        Cảnh báo sớm
                        {atRiskCount > 0 && (
                            <Badge variant="destructive" className="h-4 px-1 text-[9px] ml-0.5">{atRiskCount}</Badge>
                        )}
                    </TabsTrigger>
                    <TabsTrigger value="cases" className="flex items-center gap-1.5 text-xs">
                        <FolderOpen className="h-3.5 w-3.5" />
                        Tư vấn
                        {openCases > 0 && (
                            <Badge className="h-4 px-1 text-[9px] ml-0.5 bg-blue-500">{openCases}</Badge>
                        )}
                    </TabsTrigger>
                    <TabsTrigger value="meeting" className="flex items-center gap-1.5 text-xs">
                        <Mic className="h-3.5 w-3.5" />
                        Meeting Copilot
                    </TabsTrigger>
                </TabsList>

                <TabsContent value="warning" className="space-y-4">
                    <EarlyWarningDashboard
                        students={warnings}
                        classSummaries={classSummaries}
                        onViewStudent={(id) => {
                            navigate(`/advisor/students/${id}`);
                        }}
                    />
                </TabsContent>

                <TabsContent value="cases" className="space-y-4">
                    <CaseManagement
                        cases={cases}
                        onOpenCase={(id) => navigate(`/advisor/advising-session?case=${id}`)}
                        onUpdateStatus={(id, status) => toast.success(`Cập nhật case #${id} → ${status}`)}
                    />
                </TabsContent>

                <TabsContent value="meeting" className="space-y-4">
                    {meetingSession ? (
                        <MeetingCopilot
                            session={meetingSession}
                            onAddNote={(content, speaker) => {
                                setMeetingSession(prev => prev ? {
                                    ...prev,
                                    notes: [...prev.notes, {
                                        id: `n-${Date.now()}`,
                                        timestamp: new Date().toISOString(),
                                        speaker,
                                        content,
                                    }],
                                } : null);
                                toast.success('Đã thêm ghi chú');
                            }}
                            onToggleFollowUp={(id) => {
                                setMeetingSession(prev => prev ? {
                                    ...prev,
                                    followUps: prev.followUps.map(f =>
                                        f.id === id ? { ...f, isCompleted: !f.isCompleted } : f
                                    ),
                                } : null);
                            }}
                            onAddFollowUp={(title, assignedTo) => {
                                setMeetingSession(prev => prev ? {
                                    ...prev,
                                    followUps: [...prev.followUps, {
                                        id: `f-${Date.now()}`,
                                        title,
                                        assignedTo,
                                        isCompleted: false,
                                    }],
                                } : null);
                                toast.success('Đã thêm việc theo dõi');
                            }}
                            onEndMeeting={() => {
                                setMeetingSession(prev => prev ? { ...prev, status: 'completed' } : null);
                                toast.success('Đã kết thúc buổi họp');
                            }}
                        />
                    ) : (
                        <div className="text-center py-12 text-slate-400">
                            Chưa có buổi họp nào đang diễn ra
                        </div>
                    )}
                </TabsContent>
            </Tabs>
        </AppLayout>
    );
}
