import { AppLayout } from '@/components/layout/AppLayout';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Loader2 } from 'lucide-react';
import {
    Wand2, PieChart, AlertTriangle, Inbox,
    PenTool, Mail, Bell, BellRing, Clock,
    CheckCircle2, Send, Users, Shield, RefreshCw,
} from 'lucide-react';
import { useState, useEffect, useMemo, useCallback } from 'react';
import { toast } from 'sonner';
import { lecturerService } from '@/services';
import type { CourseSection, SectionGrade, AlertSettings } from '@/services/lecturer.service';
import {
    GradingAssistant,
    InterventionPlanner,
    InboxTriage,
    CourseSetupWizard,
    ContentBuilderStudio,
    type StudentGradeRow,
    type AtRiskStudent,
    type InboxMessage,
    type ContentItem,
} from '@/components/agent';

// ─────────────────────────────────────────────
// Mock data generators (from real data)
// ─────────────────────────────────────────────
function gradesToRows(grades: SectionGrade[]): StudentGradeRow[] {
    return grades.map(g => ({
        enrollmentId: g.enrollment_id,
        studentCode: g.student_code,
        fullName: g.full_name,
        attendanceScore: g.attendance_score,
        midterm1Score: g.midterm1_score,
        midterm2Score: g.midterm2_score,
        finalScore: g.final_score,
        totalScore: g.total_score_10,
        letterGrade: g.letter_grade,
    }));
}

function buildAtRiskStudents(grades: SectionGrade[]): AtRiskStudent[] {
    return grades
        .filter(g => {
            const total = g.total_score_10;
            const attendance = g.attendance_score;
            return (total !== null && total < 5.0) || (attendance !== null && attendance < 5);
        })
        .map((g, i) => {
            const total = g.total_score_10 ?? 0;
            const attendance = g.attendance_score ?? 10;
            const riskScore = Math.min(100, Math.round(
                (total < 4 ? 40 : total < 5 ? 25 : 10) +
                (attendance < 3 ? 35 : attendance < 5 ? 20 : 5) +
                (g.midterm2_score !== null && (g.midterm2_score ?? 10) < 5 ? 10 : 0)
            ));
            const urgency = riskScore >= 75 ? 'critical' as const
                : riskScore >= 55 ? 'high' as const
                    : riskScore >= 35 ? 'medium' as const
                        : 'low' as const;

            return {
                studentId: g.enrollment_id,
                studentCode: g.student_code,
                fullName: g.full_name,
                riskScore,
                urgency,
                riskFactors: [
                    ...(total < 5 ? [{
                        type: 'academic' as const,
                        label: `Điểm TK: ${total.toFixed(1)}`,
                        details: 'Điểm tổng kết dưới 5.0',
                        severity: total < 4 ? 5 : 3,
                    }] : []),
                    ...(attendance < 5 ? [{
                        type: 'attendance' as const,
                        label: `Chuyên cần: ${attendance.toFixed(1)}`,
                        details: 'Điểm chuyên cần dưới 5',
                        severity: attendance < 3 ? 5 : 3,
                    }] : []),
                ],
                suggestedActions: [
                    {
                        id: `email-${i}`,
                        title: 'Gửi email cảnh báo',
                        description: 'Gửi email tự động thông báo tình hình học tập cho sinh viên',
                        type: 'email' as const,
                        priority: 'immediate' as const,
                    },
                    {
                        id: `meeting-${i}`,
                        title: 'Hẹn gặp trực tiếp',
                        description: 'Đặt lịch gặp mặt để trao đổi và hỗ trợ',
                        type: 'meeting' as const,
                        priority: 'this_week' as const,
                    },
                    {
                        id: `referral-${i}`,
                        title: 'Chuyển cố vấn học tập',
                        description: 'Gửi thông tin cho cố vấn học tập để theo dõi',
                        type: 'referral' as const,
                        priority: 'this_week' as const,
                    },
                ],
            };
        });
}

function buildSampleInbox(sections: CourseSection[]): InboxMessage[] {
    const templates: Omit<InboxMessage, 'id' | 'receivedAt'>[] = [
        {
            from: 'Nguyễn Văn A', fromRole: 'student', subject: 'Xin phép nghỉ buổi học ngày mai',
            preview: 'Thưa thầy/cô, em xin phép được nghỉ buổi học ngày mai do có việc gia đình cần giải quyết...',
            category: 'request', priority: 'normal', isRead: false, isStarred: false, isArchived: false,
            aiSummary: 'Sinh viên xin nghỉ 1 buổi vì lý do gia đình.',
            suggestedReply: 'Em ghi nhận. Em nhớ liên hệ bạn lớp để lấy bài giảng và hoàn thành bài tập nhé.',
            relatedCourse: sections[0]?.course?.code,
        },
        {
            from: 'Trần Thị B', fromRole: 'student', subject: 'Hỏi về bài tập tuần 4',
            preview: 'Em không hiểu yêu cầu bài tập số 3, mong thầy/cô giải thích thêm...',
            category: 'question', priority: 'normal', isRead: false, isStarred: false, isArchived: false,
            aiSummary: 'SV cần giải thích thêm về yêu cầu bài tập.',
            suggestedReply: 'Bài 3 yêu cầu sử dụng phương pháp X. Em tham khảo slide bài giảng tuần 3, trang 12-15.',
            relatedCourse: sections[0]?.course?.code,
        },
        {
            from: 'Hệ thống', fromRole: 'system', subject: 'Nhắc nhở nhập điểm giữa kỳ',
            preview: 'Hạn chót nhập điểm giữa kỳ cho kỳ 20241 là ngày 15/03/2025...',
            category: 'urgent', priority: 'high', isRead: false, isStarred: true, isArchived: false,
            aiSummary: 'Deadline nhập điểm giữa kỳ sắp tới.',
        },
        {
            from: 'Lê Văn C', fromRole: 'student', subject: 'Phản hồi về phương pháp giảng dạy',
            preview: 'Em thấy nội dung bài giảng rất hay nhưng tốc độ hơi nhanh, mong thầy giảm tốc hơn...',
            category: 'feedback', priority: 'low', isRead: true, isStarred: false, isArchived: false,
            aiSummary: 'Phản hồi tích cực về nội dung, yêu cầu giảm tốc độ giảng dạy.',
            suggestedReply: 'Cảm ơn em đã phản hồi. Thầy sẽ điều chỉnh tốc độ phù hợp hơn trong các buổi tới.',
        },
        {
            from: 'Phòng Đào tạo', fromRole: 'admin', subject: 'Thay đổi lịch thi cuối kỳ',
            preview: 'Kính gửi quý thầy/cô, phòng ĐT xin thông báo lịch thi cuối kỳ đã được cập nhật...',
            category: 'info', priority: 'high', isRead: false, isStarred: false, isArchived: false,
            aiSummary: 'Thông báo cập nhật lịch thi cuối kỳ từ phòng Đào tạo.',
        },
    ];

    return templates.map((t, i) => ({
        ...t,
        id: `msg-${i}`,
        receivedAt: new Date(Date.now() - i * 3600000 * 3).toISOString(),
    }));
}

function buildSampleContent(courseName: string): ContentItem[] {
    return [
        {
            id: 'c1', type: 'syllabus', title: `Đề cương ${courseName}`,
            content: `# Đề cương môn ${courseName}\n\n## Mục tiêu\n- Nắm vững kiến thức cơ bản\n- Phát triển kỹ năng thực hành\n\n## Nội dung tuần\n1. Giới thiệu tổng quan\n2. Cơ sở lý thuyết\n...\n\n## Đánh giá\n- Chuyên cần: 10%\n- Giữa kỳ: 30%\n- Cuối kỳ: 60%`,
            status: 'published', createdAt: '2025-01-15', updatedAt: '2025-01-20', aiGenerated: false,
        },
        {
            id: 'c2', type: 'assignment', title: 'Bài tập tuần 3 - OOP cơ bản',
            content: `## Bài tập 1: Lớp và Đối tượng\nViết chương trình C++ khai báo lớp SinhVien...\n\n## Bài tập 2: Kế thừa\nXây dựng hệ thống phân cấp lớp...`,
            status: 'published', createdAt: '2025-02-01', updatedAt: '2025-02-01', aiGenerated: true, week: 3,
        },
        {
            id: 'c3', type: 'quiz', title: 'Quiz tuần 5 - Cấu trúc dữ liệu',
            content: `1. Stack là gì? Cho ví dụ ứng dụng\n2. Sự khác biệt giữa Array và LinkedList\n3. Viết hàm đảo ngược LinkedList`,
            status: 'draft', createdAt: '2025-02-10', updatedAt: '2025-02-12', aiGenerated: true, week: 5,
        },
    ];
}

// ─────────────────────────────────────────────
// Main Page
// ─────────────────────────────────────────────
export default function LecturerAgentPanel() {
    const [loading, setLoading] = useState(true);
    const [sections, setSections] = useState<CourseSection[]>([]);
    const [selectedSectionId, setSelectedSectionId] = useState<number | null>(null);
    const [grades, setGrades] = useState<SectionGrade[]>([]);
    const [gradesLoading, setGradesLoading] = useState(false);

    // Inbox state
    const [inboxMessages, setInboxMessages] = useState<InboxMessage[]>([]);
    const [contentItems, setContentItems] = useState<ContentItem[]>([]);

    // Alert settings state
    const [alertSettings, setAlertSettings] = useState<AlertSettings>({
        auto_alert_enabled: false,
        auto_alert_threshold: 50,
        alert_send_email: true,
        alert_send_notification: true,
        reminder_grade_deadline: true,
        reminder_class_schedule: true,
        auto_alert_frequency: 'weekly',
    });
    const [alertSettingsSaving, setAlertSettingsSaving] = useState(false);
    const [sendingAlert, setSendingAlert] = useState(false);
    const [customAlertMsg, setCustomAlertMsg] = useState('');

    // Fetch sections
    useEffect(() => {
        const fetchData = async () => {
            try {
                const [data, settings] = await Promise.all([
                    lecturerService.getSections(),
                    lecturerService.getAlertSettings().catch(() => null),
                ]);
                setSections(data);
                if (data.length > 0) setSelectedSectionId(data[0].id);
                if (settings) setAlertSettings(settings);
            } catch (err) {
                console.error('Error fetching sections:', err);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    // Build inbox on sections load
    useEffect(() => {
        if (sections.length > 0) {
            setInboxMessages(buildSampleInbox(sections));
            setContentItems(buildSampleContent(sections[0]?.course?.name || 'Lập trình'));
        }
    }, [sections]);

    // Fetch grades when section changes
    useEffect(() => {
        if (!selectedSectionId) return;
        const fetchGrades = async () => {
            setGradesLoading(true);
            try {
                const data = await lecturerService.getGrades(selectedSectionId);
                setGrades(data);
            } catch (err) {
                console.error('Error fetching grades:', err);
            } finally {
                setGradesLoading(false);
            }
        };
        fetchGrades();
    }, [selectedSectionId]);

    const gradeRows = useMemo(() => gradesToRows(grades), [grades]);
    const atRiskStudents = useMemo(() => buildAtRiskStudents(grades), [grades]);

    const selectedSection = sections.find(s => s.id === selectedSectionId);
    const sectionName = selectedSection
        ? `${selectedSection.course?.name || ''} (${selectedSection.code})`
        : '';

    // ── Alert handlers ────────────────────────────────────
    const handleSendAlert = useCallback(async (studentIds: number[], label: string) => {
        if (!selectedSectionId || studentIds.length === 0) return;
        setSendingAlert(true);
        try {
            // Build risk_context from atRiskStudents
            const riskCtx: Record<string, { riskScore: number; factors: string[] }> = {};
            for (const enrollId of studentIds) {
                const s = atRiskStudents.find(r => r.studentId === enrollId);
                if (s) {
                    riskCtx[String(enrollId)] = {
                        riskScore: s.riskScore,
                        factors: s.riskFactors.map(f => f.label),
                    };
                }
            }
            const res = await lecturerService.alertStudents({
                enrollment_ids: studentIds,
                section_id: selectedSectionId,
                send_email: alertSettings.alert_send_email,
                send_notification: alertSettings.alert_send_notification,
                custom_message: customAlertMsg || undefined,
                risk_context: riskCtx,
            });
            toast.success(
                `${res.message}` +
                (res.emails_sent > 0 ? ` · ${res.emails_sent} email đã gửi` : '') +
                (res.failed_count > 0 ? ` · ${res.failed_count} lỗi` : ''),
            );
        } catch (err: any) {
            toast.error(err?.message ?? 'Gửi cảnh báo thất bại');
        } finally {
            setSendingAlert(false);
        }
    }, [selectedSectionId, alertSettings, customAlertMsg, atRiskStudents]);

    const handleSaveAlertSettings = async () => {
        setAlertSettingsSaving(true);
        try {
            await lecturerService.updateAlertSettings(alertSettings);
            toast.success('Đã lưu cài đặt cảnh báo');
        } catch {
            toast.error('Lưu cài đặt thất bại');
        } finally {
            setAlertSettingsSaving(false);
        }
    };

    if (loading) {
        return (
            <AppLayout title="Agent Panel" subtitle="Trợ lý AI cho giảng viên">
                <div className="flex items-center justify-center h-64">
                    <Loader2 className="h-8 w-8 animate-spin" />
                </div>
            </AppLayout>
        );
    }

    return (
        <AppLayout
            title="AI Agent Panel"
            subtitle="Bộ công cụ AI hỗ trợ giảng viên quản lý lớp học phần"
            action={
                sections.length > 1 ? (
                    <div className="flex items-center gap-2">
                        <span className="text-xs text-slate-500">Lớp:</span>
                        <select
                            value={selectedSectionId || ''}
                            onChange={e => setSelectedSectionId(Number(e.target.value))}
                            className="text-xs border rounded-md px-2 py-1"
                        >
                            {sections.map(s => (
                                <option key={s.id} value={s.id}>
                                    {s.course?.name} ({s.code})
                                </option>
                            ))}
                        </select>
                    </div>
                ) : undefined
            }
        >
            <Tabs defaultValue="grading" className="space-y-4">
                <TabsList className="flex flex-wrap h-auto gap-1 bg-slate-100/80 p-1">
                    <TabsTrigger value="grading" className="flex items-center gap-1.5 text-xs">
                        <PieChart className="h-3.5 w-3.5" />
                        Chấm điểm
                    </TabsTrigger>
                    <TabsTrigger value="intervention" className="flex items-center gap-1.5 text-xs">
                        <AlertTriangle className="h-3.5 w-3.5" />
                        Can thiệp
                        {atRiskStudents.length > 0 && (
                            <Badge variant="destructive" className="h-4 px-1 text-[9px] ml-0.5">
                                {atRiskStudents.length}
                            </Badge>
                        )}
                    </TabsTrigger>
                    <TabsTrigger value="alert" className="flex items-center gap-1.5 text-xs">
                        <BellRing className="h-3.5 w-3.5" />
                        Cảnh báo
                        {alertSettings.auto_alert_enabled && (
                            <Badge className="h-4 px-1 text-[9px] ml-0.5 bg-emerald-500">ON</Badge>
                        )}
                    </TabsTrigger>
                    <TabsTrigger value="inbox" className="flex items-center gap-1.5 text-xs">
                        <Inbox className="h-3.5 w-3.5" />
                        Hộp thư
                        {inboxMessages.filter(m => !m.isRead).length > 0 && (
                            <Badge className="h-4 px-1 text-[9px] ml-0.5 bg-blue-500">
                                {inboxMessages.filter(m => !m.isRead).length}
                            </Badge>
                        )}
                    </TabsTrigger>
                    <TabsTrigger value="setup" className="flex items-center gap-1.5 text-xs">
                        <Wand2 className="h-3.5 w-3.5" />
                        Thiết lập
                    </TabsTrigger>
                    <TabsTrigger value="content" className="flex items-center gap-1.5 text-xs">
                        <PenTool className="h-3.5 w-3.5" />
                        Nội dung
                    </TabsTrigger>
                </TabsList>

                {/* Grading Assistant */}
                <TabsContent value="grading" className="space-y-4">
                    {gradesLoading ? (
                        <div className="flex items-center justify-center h-40">
                            <Loader2 className="h-6 w-6 animate-spin" />
                        </div>
                    ) : (
                        <GradingAssistant
                            sectionName={sectionName}
                            grades={gradeRows}
                        />
                    )}
                </TabsContent>

                {/* Intervention Planner */}
                <TabsContent value="intervention" className="space-y-4">
                    <InterventionPlanner
                        students={atRiskStudents}
                        sectionName={sectionName}
                        onContact={async (studentId, method) => {
                            if (method === 'email') {
                                await handleSendAlert([studentId], `SV #${studentId}`);
                            } else if (method === 'meeting') {
                                toast.info(`Đối với SV #${studentId}: Vui lòng dùng tính năng Lịch tư vấn trong hẹ thống hoặc phần mềm video call riêng`);
                            } else {
                                await handleSendAlert([studentId], `SV #${studentId}`);
                            }
                        }}
                        onTakeAction={async (studentId, actionId) => {
                            if (actionId.startsWith('email-')) {
                                await handleSendAlert([studentId], `SV #${studentId}`);
                            } else {
                                toast.success(`Đã ghi nhận hành động "${actionId}" cho SV #${studentId}`);
                            }
                        }}
                    />
                </TabsContent>

                {/* ── Alert / Auto-Alert Tab ── */}
                <TabsContent value="alert" className="space-y-5">
                    {/* Quick send manual alert */}
                    <Card className="border-orange-200 bg-orange-50/30">
                        <CardHeader className="pb-3">
                            <CardTitle className="text-sm flex items-center gap-2">
                                <Send className="h-4 w-4 text-orange-600" />
                                Gửi cảnh báo ngay
                            </CardTitle>
                            <CardDescription className="text-xs">
                                Gửi email + thông báo tới tất cả {atRiskStudents.length} sinh viên có nguy cơ trong lớp hiện tại
                            </CardDescription>
                        </CardHeader>
                        <CardContent className="space-y-3">
                            <div className="flex gap-3 flex-wrap text-xs text-slate-600">
                                <span className="flex items-center gap-1">
                                    <Users className="h-3.5 w-3.5" />
                                    {atRiskStudents.length} SV cần cảnh báo
                                </span>
                                <span className="flex items-center gap-1">
                                    <Mail className="h-3.5 w-3.5 text-blue-500" />
                                    {alertSettings.alert_send_email ? 'Gửi email' : 'Không gửi email'}
                                </span>
                                <span className="flex items-center gap-1">
                                    <Bell className="h-3.5 w-3.5 text-purple-500" />
                                    {alertSettings.alert_send_notification ? 'Gửi thông báo' : 'Không gửi thông báo'}
                                </span>
                            </div>
                            <Textarea
                                placeholder="Nội dung cảnh báo tùy chỉnh (để trống sẽ dùng nội dung tự động dựa trên điểm rủi ro)..."
                                value={customAlertMsg}
                                onChange={e => setCustomAlertMsg(e.target.value)}
                                className="text-xs min-h-[80px]"
                            />
                            <div className="flex gap-2">
                                <Button
                                    size="sm"
                                    disabled={sendingAlert || atRiskStudents.length === 0}
                                    onClick={() => handleSendAlert(atRiskStudents.map(s => s.studentId), 'tất cả')}
                                    className="bg-orange-600 hover:bg-orange-700 text-white"
                                >
                                    {sendingAlert ? (
                                        <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />
                                    ) : (
                                        <Send className="mr-2 h-3.5 w-3.5" />
                                    )}
                                    Gửi cảnh báo ({atRiskStudents.length} SV)
                                </Button>
                                <Button
                                    variant="outline"
                                    size="sm"
                                    disabled={sendingAlert || atRiskStudents.filter(s => s.urgency === 'critical' || s.urgency === 'high').length === 0}
                                    onClick={() => handleSendAlert(
                                        atRiskStudents.filter(s => s.urgency === 'critical' || s.urgency === 'high').map(s => s.studentId),
                                        'khẩn cấp'
                                    )}
                                >
                                    <AlertTriangle className="mr-2 h-3.5 w-3.5 text-red-500" />
                                    Chỉ khẩn cấp ({atRiskStudents.filter(s => s.urgency === 'critical' || s.urgency === 'high').length})
                                </Button>
                            </div>
                        </CardContent>
                    </Card>

                    {/* Auto-alert settings */}
                    <Card>
                        <CardHeader className="pb-3">
                            <CardTitle className="text-sm flex items-center gap-2">
                                <RefreshCw className="h-4 w-4 text-primary" />
                                Cài đặt tự động cảnh báo
                            </CardTitle>
                            <CardDescription className="text-xs">
                                Hệ thống sẽ tự động phát hiện sinh viên có nguy cơ và gửi cảnh báo theo lịch
                            </CardDescription>
                        </CardHeader>
                        <CardContent className="space-y-5">
                            {/* Master toggle */}
                            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border">
                                <div>
                                    <p className="text-sm font-semibold">Bật tự động cảnh báo</p>
                                    <p className="text-xs text-slate-500">Tự động phát hiện và gửi cảnh báo theo lịch</p>
                                </div>
                                <Switch
                                    checked={alertSettings.auto_alert_enabled}
                                    onCheckedChange={v => setAlertSettings(s => ({ ...s, auto_alert_enabled: v }))}
                                />
                            </div>

                            <div className={`space-y-4 transition-opacity ${alertSettings.auto_alert_enabled ? 'opacity-100' : 'opacity-40 pointer-events-none'}`}>
                                {/* Risk threshold */}
                                <div className="space-y-2">
                                    <Label className="text-xs font-medium">
                                        Ngưỡng điểm rủi ro để cảnh báo: <strong>{alertSettings.auto_alert_threshold}</strong>/100
                                    </Label>
                                    <Slider
                                        min={20}
                                        max={90}
                                        step={5}
                                        value={[alertSettings.auto_alert_threshold]}
                                        onValueChange={([v]) => setAlertSettings(s => ({ ...s, auto_alert_threshold: v }))}
                                        className="w-full"
                                    />
                                    <div className="flex justify-between text-[10px] text-slate-400">
                                        <span>Nhạy (20)</span>
                                        <span>Trung bình (50)</span>
                                        <span>Chặt (90)</span>
                                    </div>
                                </div>

                                {/* Frequency */}
                                <div className="space-y-1.5">
                                    <Label className="text-xs font-medium">Tần suất kiểm tra</Label>
                                    <Select
                                        value={alertSettings.auto_alert_frequency}
                                        onValueChange={v => setAlertSettings(s => ({ ...s, auto_alert_frequency: v as 'daily' | 'weekly' }))}
                                    >
                                        <SelectTrigger className="h-8 text-xs">
                                            <SelectValue />
                                        </SelectTrigger>
                                        <SelectContent>
                                            <SelectItem value="daily">Hàng ngày</SelectItem>
                                            <SelectItem value="weekly">Hàng tuần (khuyến nghị)</SelectItem>
                                        </SelectContent>
                                    </Select>
                                </div>
                            </div>

                            {/* Channel toggles — always visible */}
                            <div className="space-y-3 pt-2 border-t">
                                <p className="text-xs font-semibold text-slate-700">Kênh thông báo</p>

                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <Mail className="h-4 w-4 text-blue-500" />
                                        <div>
                                            <p className="text-sm font-medium">Gửi email cảnh báo</p>
                                            <p className="text-xs text-slate-500">Email tới địa chỉ sinh viên đã đăng ký</p>
                                        </div>
                                    </div>
                                    <Switch
                                        checked={alertSettings.alert_send_email}
                                        onCheckedChange={v => setAlertSettings(s => ({ ...s, alert_send_email: v }))}
                                    />
                                </div>

                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <Bell className="h-4 w-4 text-purple-500" />
                                        <div>
                                            <p className="text-sm font-medium">Thông báo trong ứng dụng</p>
                                            <p className="text-xs text-slate-500">Hiển thị trong chuông thông báo của SV</p>
                                        </div>
                                    </div>
                                    <Switch
                                        checked={alertSettings.alert_send_notification}
                                        onCheckedChange={v => setAlertSettings(s => ({ ...s, alert_send_notification: v }))}
                                    />
                                </div>
                            </div>

                            {/* Reminder toggles */}
                            <div className="space-y-3 pt-2 border-t">
                                <p className="text-xs font-semibold text-slate-700">Nhắc nhở cho giảng viên</p>

                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <Clock className="h-4 w-4 text-amber-500" />
                                        <div>
                                            <p className="text-sm font-medium">Nhắc nhở hạn nhập điểm</p>
                                            <p className="text-xs text-slate-500">Nhận thông báo trước hạn 3 ngày</p>
                                        </div>
                                    </div>
                                    <Switch
                                        checked={alertSettings.reminder_grade_deadline}
                                        onCheckedChange={v => setAlertSettings(s => ({ ...s, reminder_grade_deadline: v }))}
                                    />
                                </div>

                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <CheckCircle2 className="h-4 w-4 text-green-500" />
                                        <div>
                                            <p className="text-sm font-medium">Nhắc lịch lên lớp</p>
                                            <p className="text-xs text-slate-500">Nhắc trước buổi dạy 1 giờ</p>
                                        </div>
                                    </div>
                                    <Switch
                                        checked={alertSettings.reminder_class_schedule}
                                        onCheckedChange={v => setAlertSettings(s => ({ ...s, reminder_class_schedule: v }))}
                                    />
                                </div>
                            </div>

                            {/* Save button */}
                            <Button
                                className="w-full mt-2"
                                size="sm"
                                onClick={handleSaveAlertSettings}
                                disabled={alertSettingsSaving}
                            >
                                {alertSettingsSaving ? (
                                    <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />
                                ) : (
                                    <Shield className="mr-2 h-3.5 w-3.5" />
                                )}
                                Lưu cài đặt cảnh báo
                            </Button>
                        </CardContent>
                    </Card>

                    {/* Info card about alert channels being used */}
                    <Card className="border-blue-100 bg-blue-50/30 text-xs text-blue-700 px-4 py-3">
                        <div className="flex items-start gap-2">
                            <Mail className="h-4 w-4 mt-0.5 shrink-0" />
                            <div>
                                <p className="font-medium">Lưu ý về gửi email</p>
                                <p className="text-blue-600 mt-0.5">
                                    Email được gửi qua SMTP cấu hình trong hệ thống. Các địa chỉ email test (.test.) sẽ được bỏ qua.
                                    Nếu SMTP chưa cấu hình, chỉ thông báo trong ứng dụng được tạo.
                                </p>
                            </div>
                        </div>
                    </Card>
                </TabsContent>

                {/* Inbox Triage */}
                <TabsContent value="inbox" className="space-y-4">
                    <InboxTriage
                        messages={inboxMessages}
                        onRead={(id) => {
                            setInboxMessages(prev => prev.map(m => m.id === id ? { ...m, isRead: true } : m));
                        }}
                        onStar={(id) => {
                            setInboxMessages(prev => prev.map(m => m.id === id ? { ...m, isStarred: !m.isStarred } : m));
                        }}
                        onArchive={(id) => {
                            setInboxMessages(prev => prev.map(m => m.id === id ? { ...m, isArchived: true } : m));
                            toast.success('Đã lưu trữ');
                        }}
                    />
                </TabsContent>

                {/* Course Setup Wizard */}
                <TabsContent value="setup" className="space-y-4">
                    <CourseSetupWizard
                        initialData={selectedSection ? {
                            courseName: selectedSection.course?.name || '',
                            courseCode: selectedSection.course?.code || '',
                            credits: selectedSection.course?.credits || 3,
                            sectionCode: selectedSection.code,
                            maxStudents: selectedSection.max_students,
                            room: selectedSection.room || '',
                            schedule: {
                                dayOfWeek: selectedSection.day_of_week || 2,
                                startPeriod: selectedSection.start_period || 1,
                                endPeriod: selectedSection.end_period || 3,
                            },
                        } : undefined}
                        onComplete={(data) => {
                            toast.success(`Đã thiết lập lớp ${data.sectionCode} thành công!`);
                        }}
                    />
                </TabsContent>

                {/* Content Builder Studio */}
                <TabsContent value="content" className="space-y-4">
                    <ContentBuilderStudio
                        items={contentItems}
                        courseName={selectedSection?.course?.name}
                        onDelete={(id) => {
                            setContentItems(prev => prev.filter(c => c.id !== id));
                            toast.success('Đã xóa nội dung');
                        }}
                        onGenerate={async (type, prompt) => {
                            const courseName = selectedSection?.course?.name || 'môn học';
                            const typeLabel: Record<string, string> = {
                                syllabus: 'đề cương',
                                assignment: 'bài tập',
                                quiz: 'câu hỏi trắc nghiệm',
                                announcement: 'thông báo',
                                rubric: 'rubric đánh giá',
                            };
                            toast.loading(`AI đang tạo ${typeLabel[type] || type}...`, { id: 'gen' });
                            try {
                                const aiPrompt = `Tạo ${typeLabel[type] || type} cho môn ${courseName}. Yêu cầu: ${prompt}. Trả lời bằng markdown, chi tiết và đầy đủ.`;
                                const res = await lecturerService.chatWithAI(aiPrompt, 'content');
                                const generatedContent = res.response;
                                const newItem: ContentItem = {
                                    id: `gen-${Date.now()}`,
                                    type,
                                    title: `${typeLabel[type] || type}: ${prompt.slice(0, 50)}`,
                                    content: generatedContent,
                                    status: 'draft',
                                    createdAt: new Date().toISOString(),
                                    updatedAt: new Date().toISOString(),
                                    aiGenerated: true,
                                };
                                setContentItems(prev => [newItem, ...prev]);
                                toast.success('AI đã tạo nội dung thành công!', { id: 'gen' });
                                return generatedContent;
                            } catch (err) {
                                toast.error('Không thể tạo nội dung AI', { id: 'gen' });
                                return '';
                            }
                        }}
                    />
                </TabsContent>
            </Tabs>
        </AppLayout>
    );
}
