import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import {
    Wand2, BookOpen, FileText, CheckCircle2,
    ChevronRight, ChevronLeft, Sparkles, Clock,
    Users, Settings, Layers, ArrowRight,
    Calendar, GraduationCap, Target, ClipboardList, Building2
} from 'lucide-react';
import { useState } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export interface CourseSetupData {
    courseName: string;
    courseCode: string;
    credits: number;
    sectionCode: string;
    termName: string;
    maxStudents: number;
    room: string;
    schedule: {
        dayOfWeek: number;
        startPeriod: number;
        endPeriod: number;
    };
    gradingPolicy: {
        attendanceWeight: number;
        midtermWeight: number;
        finalWeight: number;
    };
    objectives: string[];
    materials: string[];
}

interface CourseSetupWizardProps {
    initialData?: Partial<CourseSetupData>;
    onComplete?: (data: CourseSetupData) => void;
    className?: string;
}

const STEPS = [
    { id: 'basic', label: 'Thông tin cơ bản', icon: BookOpen },
    { id: 'schedule', label: 'Lịch học & Phòng', icon: Calendar },
    { id: 'grading', label: 'Chính sách điểm', icon: Target },
    { id: 'objectives', label: 'Mục tiêu & Tài liệu', icon: Layers },
    { id: 'review', label: 'Xác nhận', icon: CheckCircle2 },
];

const DAY_NAMES = ['Chủ nhật', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7'];

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function CourseSetupWizard({
    initialData,
    onComplete,
    className,
}: CourseSetupWizardProps) {
    const [step, setStep] = useState(0);
    const [data, setData] = useState<CourseSetupData>({
        courseName: initialData?.courseName || '',
        courseCode: initialData?.courseCode || '',
        credits: initialData?.credits || 3,
        sectionCode: initialData?.sectionCode || '',
        termName: initialData?.termName || '',
        maxStudents: initialData?.maxStudents || 50,
        room: initialData?.room || '',
        schedule: initialData?.schedule || { dayOfWeek: 2, startPeriod: 1, endPeriod: 3 },
        gradingPolicy: initialData?.gradingPolicy || { attendanceWeight: 10, midtermWeight: 30, finalWeight: 60 },
        objectives: initialData?.objectives || [''],
        materials: initialData?.materials || [''],
    });

    const updateData = <K extends keyof CourseSetupData>(key: K, value: CourseSetupData[K]) => {
        setData(prev => ({ ...prev, [key]: value }));
    };

    const totalWeight = data.gradingPolicy.attendanceWeight + data.gradingPolicy.midtermWeight + data.gradingPolicy.finalWeight;

    const canNext = () => {
        switch (step) {
            case 0: return data.courseName.trim() && data.courseCode.trim() && data.sectionCode.trim();
            case 1: return data.room.trim();
            case 2: return totalWeight === 100;
            default: return true;
        }
    };

    const handleComplete = () => {
        onComplete?.({
            ...data,
            objectives: data.objectives.filter(o => o.trim()),
            materials: data.materials.filter(m => m.trim()),
        });
    };

    // ── Step content renderers ──

    const renderBasicInfo = () => (
        <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Tên môn học *</label>
                    <Input
                        value={data.courseName}
                        onChange={e => updateData('courseName', e.target.value)}
                        placeholder="VD: Lập trình Web"
                        className="text-sm"
                    />
                </div>
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Mã môn *</label>
                    <Input
                        value={data.courseCode}
                        onChange={e => updateData('courseCode', e.target.value)}
                        placeholder="VD: IT3080"
                        className="text-sm"
                    />
                </div>
            </div>
            <div className="grid grid-cols-3 gap-3">
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Mã lớp HP *</label>
                    <Input
                        value={data.sectionCode}
                        onChange={e => updateData('sectionCode', e.target.value)}
                        placeholder="VD: 12345"
                        className="text-sm"
                    />
                </div>
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Số tín chỉ</label>
                    <Select value={String(data.credits)} onValueChange={v => updateData('credits', Number(v))}>
                        <SelectTrigger className="text-sm"><SelectValue /></SelectTrigger>
                        <SelectContent>
                            {[1, 2, 3, 4, 5].map(c => (
                                <SelectItem key={c} value={String(c)}>{c} tín chỉ</SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                </div>
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Sĩ số tối đa</label>
                    <Input
                        type="number"
                        value={data.maxStudents}
                        onChange={e => updateData('maxStudents', Number(e.target.value))}
                        className="text-sm"
                    />
                </div>
            </div>
            {/* AI suggestion */}
            <div className="p-3 rounded-lg bg-indigo-50/50 border border-indigo-100 flex items-start gap-2">
                <Sparkles className="h-4 w-4 text-indigo-500 mt-0.5 shrink-0" />
                <div>
                    <p className="text-[10px] font-semibold text-indigo-700">Gợi ý AI</p>
                    <p className="text-[10px] text-slate-600 mt-0.5">
                        {data.courseName
                            ? `Môn "${data.courseName}" thường được thiết lập với ${data.credits} tín chỉ, lịch học 2-3 buổi/tuần. Bấm "Tiếp theo" để AI tự động gợi ý phòng học phù hợp.`
                            : 'Nhập tên môn học để nhận gợi ý thông minh từ AI.'}
                    </p>
                </div>
            </div>
        </div>
    );

    const renderSchedule = () => (
        <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Ngày học</label>
                    <Select
                        value={String(data.schedule.dayOfWeek)}
                        onValueChange={v => updateData('schedule', { ...data.schedule, dayOfWeek: Number(v) })}
                    >
                        <SelectTrigger className="text-sm"><SelectValue /></SelectTrigger>
                        <SelectContent>
                            {DAY_NAMES.map((name, i) => (
                                <SelectItem key={i} value={String(i)}>{name}</SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                </div>
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Phòng học *</label>
                    <Input
                        value={data.room}
                        onChange={e => updateData('room', e.target.value)}
                        placeholder="VD: D3-301"
                        className="text-sm"
                    />
                </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Tiết bắt đầu</label>
                    <Select
                        value={String(data.schedule.startPeriod)}
                        onValueChange={v => updateData('schedule', { ...data.schedule, startPeriod: Number(v) })}
                    >
                        <SelectTrigger className="text-sm"><SelectValue /></SelectTrigger>
                        <SelectContent>
                            {Array.from({ length: 12 }, (_, i) => i + 1).map(p => (
                                <SelectItem key={p} value={String(p)}>Tiết {p}</SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                </div>
                <div>
                    <label className="text-xs font-medium text-slate-700 mb-1 block">Tiết kết thúc</label>
                    <Select
                        value={String(data.schedule.endPeriod)}
                        onValueChange={v => updateData('schedule', { ...data.schedule, endPeriod: Number(v) })}
                    >
                        <SelectTrigger className="text-sm"><SelectValue /></SelectTrigger>
                        <SelectContent>
                            {Array.from({ length: 12 }, (_, i) => i + 1).filter(p => p >= data.schedule.startPeriod).map(p => (
                                <SelectItem key={p} value={String(p)}>Tiết {p}</SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                </div>
            </div>
            <div className="p-3 rounded-lg bg-emerald-50/50 border border-emerald-100 flex items-start gap-2">
                <Clock className="h-4 w-4 text-emerald-500 mt-0.5 shrink-0" />
                <p className="text-[10px] text-slate-600">
                    Lịch học: <strong>{DAY_NAMES[data.schedule.dayOfWeek]}</strong>, tiết {data.schedule.startPeriod}–{data.schedule.endPeriod}
                    {data.room && <>, phòng <strong>{data.room}</strong></>}
                </p>
            </div>
        </div>
    );

    const renderGrading = () => (
        <div className="space-y-4">
            <p className="text-xs text-slate-500">Thiết lập trọng số cho các thành phần điểm (tổng phải = 100%)</p>
            <div className="space-y-3">
                {[
                    { key: 'attendanceWeight' as const, label: 'Chuyên cần', icon: Users },
                    { key: 'midtermWeight' as const, label: 'Giữa kỳ', icon: FileText },
                    { key: 'finalWeight' as const, label: 'Cuối kỳ', icon: GraduationCap },
                ].map(item => {
                    const ItemIcon = item.icon;
                    return (
                        <div key={item.key} className="flex items-center gap-3">
                            <div className="h-8 w-8 rounded-md bg-slate-100 flex items-center justify-center shrink-0">
                                <ItemIcon className="h-4 w-4 text-slate-500" />
                            </div>
                            <span className="text-sm text-slate-700 w-20 shrink-0">{item.label}</span>
                            <Input
                                type="number"
                                value={data.gradingPolicy[item.key]}
                                onChange={e => updateData('gradingPolicy', {
                                    ...data.gradingPolicy,
                                    [item.key]: Number(e.target.value),
                                })}
                                className="text-sm w-20"
                                min={0}
                                max={100}
                            />
                            <span className="text-xs text-slate-400">%</span>
                            <div className="flex-1 bg-slate-100 rounded-full h-2 overflow-hidden">
                                <div
                                    className={cn(
                                        'h-full rounded-full transition-all',
                                        item.key === 'attendanceWeight' ? 'bg-blue-400' :
                                            item.key === 'midtermWeight' ? 'bg-violet-400' : 'bg-emerald-400'
                                    )}
                                    style={{ width: `${data.gradingPolicy[item.key]}%` }}
                                />
                            </div>
                        </div>
                    );
                })}
            </div>
            <div className={cn(
                'p-3 rounded-lg border flex items-center gap-2',
                totalWeight === 100
                    ? 'bg-emerald-50 border-emerald-200'
                    : 'bg-red-50 border-red-200'
            )}>
                {totalWeight === 100
                    ? <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                    : <Target className="h-4 w-4 text-red-600 shrink-0" />}
                <span className={cn('text-xs', totalWeight === 100 ? 'text-emerald-700' : 'text-red-700')}>
                    Tổng: {totalWeight}%{totalWeight !== 100 && ` (cần đúng 100%)`}
                </span>
            </div>
        </div>
    );

    const renderObjectives = () => (
        <div className="space-y-4">
            <div>
                <label className="text-xs font-medium text-slate-700 mb-2 flex items-center gap-1.5">
                    <Target className="h-3.5 w-3.5" />
                    Mục tiêu môn học
                </label>
                <div className="space-y-2">
                    {data.objectives.map((obj, i) => (
                        <div key={i} className="flex items-center gap-2">
                            <span className="text-[10px] text-slate-400 w-4 shrink-0">{i + 1}.</span>
                            <Input
                                value={obj}
                                onChange={e => {
                                    const next = [...data.objectives];
                                    next[i] = e.target.value;
                                    updateData('objectives', next);
                                }}
                                placeholder="VD: Nắm vững kiến thức cơ bản về..."
                                className="text-xs"
                            />
                        </div>
                    ))}
                    <Button
                        variant="outline"
                        size="sm"
                        className="h-7 text-[10px]"
                        onClick={() => updateData('objectives', [...data.objectives, ''])}
                    >+ Thêm mục tiêu</Button>
                </div>
            </div>

            <Separator />

            <div>
                <label className="text-xs font-medium text-slate-700 mb-2 flex items-center gap-1.5">
                    <BookOpen className="h-3.5 w-3.5" />
                    Tài liệu tham khảo
                </label>
                <div className="space-y-2">
                    {data.materials.map((mat, i) => (
                        <div key={i} className="flex items-center gap-2">
                            <span className="text-[10px] text-slate-400 w-4 shrink-0">{i + 1}.</span>
                            <Input
                                value={mat}
                                onChange={e => {
                                    const next = [...data.materials];
                                    next[i] = e.target.value;
                                    updateData('materials', next);
                                }}
                                placeholder="VD: Giáo trình ABC, NXB XYZ"
                                className="text-xs"
                            />
                        </div>
                    ))}
                    <Button
                        variant="outline"
                        size="sm"
                        className="h-7 text-[10px]"
                        onClick={() => updateData('materials', [...data.materials, ''])}
                    >+ Thêm tài liệu</Button>
                </div>
            </div>

            <div className="p-3 rounded-lg bg-indigo-50/50 border border-indigo-100 flex items-start gap-2">
                <Sparkles className="h-4 w-4 text-indigo-500 mt-0.5 shrink-0" />
                <div>
                    <p className="text-[10px] font-semibold text-indigo-700">AI có thể giúp viết mục tiêu</p>
                    <p className="text-[10px] text-slate-600 mt-0.5">
                        Dựa trên tên môn học "{data.courseName || '...'}", AI sẽ gợi ý các mục tiêu chuẩn Bloom's Taxonomy.
                    </p>
                </div>
            </div>
        </div>
    );

    const renderReview = () => (
        <div className="space-y-3">
            <Card className="bg-gradient-to-br from-slate-50 to-indigo-50/20 border-indigo-100">
                <CardContent className="p-4 space-y-3">
                    <div className="flex items-center gap-2">
                        <BookOpen className="h-4 w-4 text-indigo-500" />
                        <h4 className="text-sm font-semibold text-slate-900">{data.courseName || 'Chưa nhập tên'}</h4>
                        <code className="text-[10px] px-1.5 py-0.5 bg-slate-100 rounded font-mono">{data.courseCode}</code>
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-[11px] text-slate-600">
                        <p><ClipboardList className="inline h-3.5 w-3.5 mr-1" />Mã lớp HP: <strong>{data.sectionCode}</strong></p>
                        <p><BookOpen className="inline h-3.5 w-3.5 mr-1" />Tín chỉ: <strong>{data.credits}</strong></p>
                        <p><Users className="inline h-3.5 w-3.5 mr-1" />Sĩ số: <strong>{data.maxStudents}</strong></p>
                        <p><Building2 className="inline h-3.5 w-3.5 mr-1" />Phòng: <strong>{data.room || 'TBD'}</strong></p>
                        <p><Calendar className="inline h-3.5 w-3.5 mr-1" />Lịch: <strong>{DAY_NAMES[data.schedule.dayOfWeek]}, tiết {data.schedule.startPeriod}–{data.schedule.endPeriod}</strong></p>
                    </div>
                    <Separator />
                    <div className="text-[11px] text-slate-600">
                        <p className="font-medium">Trọng số điểm:</p>
                        <p>Chuyên cần: {data.gradingPolicy.attendanceWeight}% | Giữa kỳ: {data.gradingPolicy.midtermWeight}% | Cuối kỳ: {data.gradingPolicy.finalWeight}%</p>
                    </div>
                    {data.objectives.filter(o => o.trim()).length > 0 && (
                        <div className="text-[11px] text-slate-600">
                            <p className="font-medium">Mục tiêu ({data.objectives.filter(o => o.trim()).length}):</p>
                            <ul className="list-disc pl-4 mt-1 space-y-0.5">
                                {data.objectives.filter(o => o.trim()).map((o, i) => <li key={i}>{o}</li>)}
                            </ul>
                        </div>
                    )}
                </CardContent>
            </Card>
            <div className="p-3 rounded-lg bg-emerald-50/50 border border-emerald-100 flex items-start gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
                <p className="text-[10px] text-emerald-700">Xem lại thông tin và bấm "Hoàn tất" để tạo thiết lập lớp học phần.</p>
            </div>
        </div>
    );

    const stepContent = [renderBasicInfo, renderSchedule, renderGrading, renderObjectives, renderReview];

    return (
        <div className={cn('space-y-5', className)}>
            {/* Header */}
            <div>
                <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                    <Wand2 className="h-4 w-4 text-violet-500" />
                    Wizard thiết lập lớp HP
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">AI hỗ trợ cấu hình lớp học phần nhanh chóng</p>
            </div>

            {/* Step indicator */}
            <div className="flex items-center gap-1">
                {STEPS.map((s, i) => {
                    const StepIcon = s.icon;
                    const isActive = i === step;
                    const isDone = i < step;
                    return (
                        <div key={s.id} className="flex items-center gap-1 flex-1">
                            <button
                                className={cn(
                                    'flex items-center gap-1 px-2 py-1 rounded-md text-[10px] transition-all w-full justify-center',
                                    isActive ? 'bg-indigo-100 text-indigo-700 font-semibold' :
                                        isDone ? 'bg-emerald-50 text-emerald-700' :
                                            'bg-slate-50 text-slate-400'
                                )}
                                onClick={() => i <= step && setStep(i)}
                            >
                                {isDone ? <CheckCircle2 className="h-3 w-3" /> : <StepIcon className="h-3 w-3" />}
                                <span className="hidden sm:inline">{s.label}</span>
                            </button>
                            {i < STEPS.length - 1 && (
                                <ChevronRight className="h-3 w-3 text-slate-300 shrink-0" />
                            )}
                        </div>
                    );
                })}
            </div>

            {/* Step content */}
            <Card>
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-2">
                        {(() => { const SI = STEPS[step].icon; return <SI className="h-4 w-4 text-indigo-500" />; })()}
                        {STEPS[step].label}
                    </CardTitle>
                    <CardDescription className="text-xs">
                        Bước {step + 1}/{STEPS.length}
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    {stepContent[step]()}
                </CardContent>
            </Card>

            {/* Navigation */}
            <div className="flex justify-between">
                <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setStep(Math.max(0, step - 1))}
                    disabled={step === 0}
                    className="gap-1"
                >
                    <ChevronLeft className="h-4 w-4" /> Quay lại
                </Button>
                {step < STEPS.length - 1 ? (
                    <Button
                        size="sm"
                        onClick={() => setStep(step + 1)}
                        disabled={!canNext()}
                        className="gap-1"
                    >
                        Tiếp theo <ArrowRight className="h-4 w-4" />
                    </Button>
                ) : (
                    <Button
                        size="sm"
                        onClick={handleComplete}
                        className="gap-1 bg-emerald-600 hover:bg-emerald-700"
                    >
                        <CheckCircle2 className="h-4 w-4" /> Hoàn tất
                    </Button>
                )}
            </div>
        </div>
    );
}

export default CourseSetupWizard;
