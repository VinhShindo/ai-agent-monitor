import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

import { Separator } from '@/components/ui/separator';
import {
    Calculator, TrendingUp, TrendingDown, AlertTriangle,
    Sparkles, Plus, Trash2,
    BookOpen, BarChart3, Scale
} from 'lucide-react';
import { useState, useMemo, useCallback } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export interface WhatIfCourse {
    courseCode: string;
    courseName: string;
    credits: number;
    expectedGrade?: string; // VD: "A", "B+", "C", etc.
}

export interface WhatIfResult {
    projectedGPA: number;
    currentGPA: number;
    gpaDelta: number;
    totalCreditsAfter: number;
    coursesAdded: number;
    riskLevel: 'low' | 'medium' | 'high';
    warnings: string[];
}

interface WhatIfSimulatorProps {
    currentGPA: number;
    currentCredits: number;
    className?: string;
}

// ─────────────────────────────────────────────
// Grade -> Point mapping (Thang 4.0)
// ─────────────────────────────────────────────
const gradePoints: Record<string, number> = {
    'A+': 4.0,
    'A': 4.0,
    'A-': 3.7,
    'B+': 3.3,
    'B': 3.0,
    'B-': 2.7,
    'C+': 2.3,
    'C': 2.0,
    'C-': 1.7,
    'D+': 1.3,
    'D': 1.0,
    'F': 0.0,
};

const gradeOptions = Object.keys(gradePoints);

// ─────────────────────────────────────────────
// Course Row
// ─────────────────────────────────────────────
function CourseRow({
    course,
    index,
    onUpdate,
    onRemove,
}: {
    course: WhatIfCourse;
    index: number;
    onUpdate: (index: number, updates: Partial<WhatIfCourse>) => void;
    onRemove: (index: number) => void;
}) {
    return (
        <div className="flex items-center gap-2 p-2 rounded-lg bg-white border hover:bg-slate-50/50 transition-colors group">
            <div className="flex-1 grid grid-cols-4 gap-2 items-center">
                <Input
                    className="h-8 text-xs"
                    value={course.courseCode}
                    onChange={(e) => onUpdate(index, { courseCode: e.target.value })}
                    placeholder="Mã MH"
                />
                <Input
                    className="h-8 text-xs col-span-1"
                    value={course.courseName}
                    onChange={(e) => onUpdate(index, { courseName: e.target.value })}
                    placeholder="Tên môn học"
                />
                <Input
                    className="h-8 text-xs w-16"
                    type="number"
                    min={1}
                    max={10}
                    value={course.credits}
                    onChange={(e) => onUpdate(index, { credits: parseInt(e.target.value) || 3 })}
                />
                <Select
                    value={course.expectedGrade || 'B'}
                    onValueChange={(v) => onUpdate(index, { expectedGrade: v })}
                >
                    <SelectTrigger className="h-8 text-xs">
                        <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                        {gradeOptions.map((g) => (
                            <SelectItem key={g} value={g}>
                                {g} ({gradePoints[g].toFixed(1)})
                            </SelectItem>
                        ))}
                    </SelectContent>
                </Select>
            </div>
            <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7 opacity-0 group-hover:opacity-100 text-red-500 hover:text-red-600"
                onClick={() => onRemove(index)}
            >
                <Trash2 className="h-3.5 w-3.5" />
            </Button>
        </div>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function WhatIfSimulator({
    currentGPA,
    currentCredits,
    className,
}: WhatIfSimulatorProps) {
    const [courses, setCourses] = useState<WhatIfCourse[]>([
        { courseCode: '', courseName: '', credits: 3, expectedGrade: 'B' },
    ]);

    const addCourse = () => {
        setCourses(prev => [...prev, { courseCode: '', courseName: '', credits: 3, expectedGrade: 'B' }]);
    };

    const updateCourse = useCallback((index: number, updates: Partial<WhatIfCourse>) => {
        setCourses(prev => prev.map((c, i) => i === index ? { ...c, ...updates } : c));
    }, []);

    const removeCourse = useCallback((index: number) => {
        setCourses(prev => prev.filter((_, i) => i !== index));
    }, []);

    const result = useMemo((): WhatIfResult => {
        const validCourses = courses.filter(c => c.expectedGrade);
        const newCredits = validCourses.reduce((sum, c) => sum + c.credits, 0);
        const newQualityPoints = validCourses.reduce((sum, c) => {
            return sum + (c.credits * (gradePoints[c.expectedGrade || 'B'] || 3.0));
        }, 0);

        const currentQP = currentGPA * currentCredits;
        const totalCredits = currentCredits + newCredits;
        const projectedGPA = totalCredits > 0 ? (currentQP + newQualityPoints) / totalCredits : 0;
        const gpaDelta = projectedGPA - currentGPA;

        const warnings: string[] = [];
        if (newCredits > 24) warnings.push('Số tín chỉ vượt quá mức khuyến nghị (24 TC)');
        if (projectedGPA < 2.0) warnings.push('GPA dự kiến dưới mức tối thiểu (2.0)');
        if (validCourses.some(c => c.expectedGrade === 'F')) warnings.push('Có môn dự kiến không đạt (F)');
        if (gpaDelta < -0.3) warnings.push('GPA giảm đáng kể so với hiện tại');

        const riskLevel: 'low' | 'medium' | 'high' =
            projectedGPA < 2.0 || warnings.length >= 3 ? 'high' :
                warnings.length >= 1 ? 'medium' : 'low';

        return {
            projectedGPA,
            currentGPA,
            gpaDelta,
            totalCreditsAfter: totalCredits,
            coursesAdded: validCourses.length,
            riskLevel,
            warnings,
        };
    }, [courses, currentGPA, currentCredits]);

    return (
        <div className={cn('space-y-4', className)}>
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <Calculator className="h-4 w-4 text-indigo-500" />
                        Mô phỏng What-If
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                        Thử nghiệm kịch bản đăng ký để xem GPA dự kiến
                    </p>
                </div>
            </div>

            {/* Current stats */}
            <div className="grid grid-cols-2 gap-3">
                <Card className="bg-gradient-to-br from-slate-50 to-slate-100 border-slate-200">
                    <CardContent className="p-3 flex items-center gap-3">
                        <div className="h-10 w-10 rounded-lg bg-white flex items-center justify-center shadow-sm">
                            <BarChart3 className="h-5 w-5 text-slate-600" />
                        </div>
                        <div>
                            <p className="text-xs text-slate-500">GPA hiện tại</p>
                            <p className="text-lg font-bold text-slate-900">{currentGPA.toFixed(2)}</p>
                        </div>
                    </CardContent>
                </Card>
                <Card className={cn(
                    'border-2 transition-colors',
                    result.gpaDelta > 0 ? 'bg-emerald-50/50 border-emerald-200' :
                        result.gpaDelta < -0.1 ? 'bg-red-50/50 border-red-200' :
                            'bg-blue-50/50 border-blue-200'
                )}>
                    <CardContent className="p-3 flex items-center gap-3">
                        <div className={cn(
                            'h-10 w-10 rounded-lg flex items-center justify-center shadow-sm',
                            result.gpaDelta > 0 ? 'bg-emerald-100' :
                                result.gpaDelta < -0.1 ? 'bg-red-100' : 'bg-blue-100'
                        )}>
                            {result.gpaDelta > 0
                                ? <TrendingUp className="h-5 w-5 text-emerald-600" />
                                : result.gpaDelta < -0.1
                                    ? <TrendingDown className="h-5 w-5 text-red-600" />
                                    : <Scale className="h-5 w-5 text-blue-600" />
                            }
                        </div>
                        <div>
                            <p className="text-xs text-slate-500">GPA dự kiến</p>
                            <div className="flex items-center gap-2">
                                <p className="text-lg font-bold">
                                    {result.projectedGPA.toFixed(2)}
                                </p>
                                <Badge className={cn('text-[10px]',
                                    result.gpaDelta > 0 ? 'bg-emerald-500' :
                                        result.gpaDelta < -0.1 ? 'bg-red-500' : 'bg-blue-500'
                                )}>
                                    {result.gpaDelta >= 0 ? '+' : ''}{result.gpaDelta.toFixed(2)}
                                </Badge>
                            </div>
                        </div>
                    </CardContent>
                </Card>
            </div>

            {/* Course Input */}
            <Card>
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-2">
                        <BookOpen className="h-4 w-4 text-indigo-500" />
                        Môn học giả định
                    </CardTitle>
                    <CardDescription className="text-xs">
                        Thêm các môn dự kiến đăng ký và điểm kỳ vọng
                    </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2">
                    {/* Column headers */}
                    <div className="grid grid-cols-4 gap-2 px-2 text-[10px] text-slate-400 font-medium">
                        <span>Mã MH</span>
                        <span>Tên môn học</span>
                        <span>TC</span>
                        <span>Điểm KV</span>
                    </div>
                    {courses.map((course, idx) => (
                        <CourseRow
                            key={idx}
                            course={course}
                            index={idx}
                            onUpdate={updateCourse}
                            onRemove={removeCourse}
                        />
                    ))}
                    <Button variant="outline" size="sm" className="w-full gap-1.5" onClick={addCourse}>
                        <Plus className="h-3.5 w-3.5" /> Thêm môn học
                    </Button>
                </CardContent>
            </Card>

            {/* Result Summary */}
            <Card className={cn(
                'border-2',
                result.riskLevel === 'high' ? 'border-red-200 bg-red-50/30' :
                    result.riskLevel === 'medium' ? 'border-amber-200 bg-amber-50/30' :
                        'border-emerald-200 bg-emerald-50/30'
            )}>
                <CardContent className="p-4 space-y-3">
                    <div className="flex items-center justify-between">
                        <h4 className="text-sm font-semibold flex items-center gap-2">
                            <Sparkles className="h-4 w-4 text-indigo-500" />
                            Kết quả mô phỏng
                        </h4>
                        <Badge variant="outline" className={cn(
                            result.riskLevel === 'high' ? 'text-red-700 bg-red-50 border-red-200' :
                                result.riskLevel === 'medium' ? 'text-amber-700 bg-amber-50 border-amber-200' :
                                    'text-emerald-700 bg-emerald-50 border-emerald-200'
                        )}>
                            Rủi ro: {result.riskLevel === 'low' ? 'Thấp' : result.riskLevel === 'medium' ? 'Vừa' : 'Cao'}
                        </Badge>
                    </div>

                    <div className="grid grid-cols-4 gap-3 text-center">
                        <div>
                            <p className="text-lg font-bold text-slate-900">{result.projectedGPA.toFixed(2)}</p>
                            <p className="text-[10px] text-slate-500">GPA dự kiến</p>
                        </div>
                        <div>
                            <p className="text-lg font-bold text-slate-900">{result.totalCreditsAfter}</p>
                            <p className="text-[10px] text-slate-500">Tổng TC</p>
                        </div>
                        <div>
                            <p className="text-lg font-bold text-slate-900">{result.coursesAdded}</p>
                            <p className="text-[10px] text-slate-500">Môn thêm</p>
                        </div>
                        <div>
                            <p className={cn('text-lg font-bold',
                                result.gpaDelta > 0 ? 'text-emerald-600' :
                                    result.gpaDelta < -0.1 ? 'text-red-600' : 'text-blue-600'
                            )}>
                                {result.gpaDelta >= 0 ? '+' : ''}{result.gpaDelta.toFixed(2)}
                            </p>
                            <p className="text-[10px] text-slate-500">Thay đổi GPA</p>
                        </div>
                    </div>

                    {/* Warnings */}
                    {result.warnings.length > 0 && (
                        <>
                            <Separator />
                            <div className="space-y-1.5">
                                {result.warnings.map((w, i) => (
                                    <div key={i} className="flex items-start gap-2 text-xs">
                                        <AlertTriangle className="h-3.5 w-3.5 text-amber-500 mt-0.5 shrink-0" />
                                        <span className="text-slate-600">{w}</span>
                                    </div>
                                ))}
                            </div>
                        </>
                    )}
                </CardContent>
            </Card>
        </div>
    );
}

export default WhatIfSimulator;
