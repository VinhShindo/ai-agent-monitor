import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { GraduationCap, TrendingUp, Award, Target, Loader2, Filter, Calculator, Plus, Trash2, Copy, Check } from 'lucide-react';
import { StatCard } from '@/components/ui/stat-card';
import { useState, useEffect, useMemo } from 'react';
import { studentService, Grade, StudentDashboard } from '@/services';
import { Input } from '@/components/ui/input';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts';

const gradeColors: Record<string, string> = {
  'A': 'bg-green-100 text-green-700',
  'A+': 'bg-green-100 text-green-700',
  'A-': 'bg-green-100 text-green-700',
  'B+': 'bg-blue-100 text-blue-700',
  'B': 'bg-blue-100 text-blue-700',
  'B-': 'bg-blue-100 text-blue-700',
  'C+': 'bg-yellow-100 text-yellow-700',
  'C': 'bg-yellow-100 text-yellow-700',
  'C-': 'bg-yellow-100 text-yellow-700',
  'D+': 'bg-orange-100 text-orange-700',
  'D': 'bg-orange-100 text-orange-700',
  'F': 'bg-destructive/10 text-destructive',
};

const gradeTooltips: Record<string, string> = {
  'A+': 'Xuất sắc — ≥ 9.5 (≥ 4.0 thang 4)',
  'A':  'Xuất sắc — 9.0–9.4 (4.0 thang 4)',
  'A-': 'Giỏi     — 8.5–8.9 (3.7 thang 4)',
  'B+': 'Giỏi     — 8.0–8.4 (3.5 thang 4)',
  'B':  'Khá      — 7.0–7.9 (3.0 thang 4)',
  'B-': 'Khá      — 6.5–6.9 (2.5 thang 4)',
  'C+': 'Trung bình — 6.0–6.4 (2.0 thang 4)',
  'C':  'Trung bình — 5.5–5.9 (1.5 thang 4)',
  'C-': 'Trung bình — 5.0–5.4 (1.5 thang 4)',
  'D+': 'Yếu     — 4.5–4.9 (1.0 thang 4)',
  'D':  'Yếu     — 4.0–4.4 (1.0 thang 4)',
  'F':  'Trượt   — < 4.0 (0.0 thang 4)',
};

export default function StudentGrades() {
  const [loading, setLoading] = useState(true);
  const [grades, setGrades] = useState<Grade[]>([]);
  const [dashboard, setDashboard] = useState<StudentDashboard | null>(null);
  // GPA simulator state
  const [simCourses, setSimCourses] = useState<{ id: number; name: string; credits: string; score: string }[]>([]);
  const [nextSimId, setNextSimId] = useState(1);
  const [copiedCode, setCopiedCode] = useState<string | null>(null);

  const copyCode = (code: string) => {
    navigator.clipboard.writeText(code);
    setCopiedCode(code);
    setTimeout(() => setCopiedCode(null), 2000);
  };
  const [termFilter, setTermFilter] = useState('all');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [gradesData, dashboardData] = await Promise.all([
          studentService.getGrades(),
          studentService.getDashboard(),
        ]);
        setGrades(gradesData);
        setDashboard(dashboardData);
      } catch (error) {
        console.error('Error fetching grades:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const totalCredits = grades.reduce((sum, g) => sum + g.credits, 0);
  const passedCredits = grades.filter(g => g.is_passed).reduce((sum, g) => sum + g.credits, 0);

  const terms = useMemo(() => {
    const unique = Array.from(new Set(grades.map(g => g.term).filter(Boolean)));
    return unique.sort();
  }, [grades]);

  // GPA per-term trend data
  const termGpaData = useMemo(() => {
    const scoreToGrade4 = (s: number | null | undefined): number => {
      if (s == null) return 0;
      if (s >= 9.0) return 4.0;
      if (s >= 8.5) return 3.7;
      if (s >= 8.0) return 3.5;
      if (s >= 7.0) return 3.0;
      if (s >= 6.5) return 2.5;
      if (s >= 5.5) return 2.0;
      if (s >= 5.0) return 1.5;
      if (s >= 4.0) return 1.0;
      return 0.0;
    };
    const map = new Map<string, { credits: number; pts: number }>();
    for (const g of grades) {
      if (!g.term || g.total_score_10 == null) continue;
      if (!map.has(g.term)) map.set(g.term, { credits: 0, pts: 0 });
      const e = map.get(g.term)!;
      e.credits += g.credits;
      e.pts += scoreToGrade4(g.total_score_10) * g.credits;
    }
    return Array.from(map.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([term, { credits, pts }]) => ({
        term,
        gpa: credits > 0 ? parseFloat((pts / credits).toFixed(2)) : 0,
      }));
  }, [grades]);

  const displayedGrades = useMemo(() => {
    if (termFilter === 'all') return grades;
    return grades.filter(g => g.term === termFilter);
  }, [grades, termFilter]);

  // GPA simulator calculation
  const scoreToGpa4 = (s: number): number => {
    if (s >= 9.0) return 4.0;
    if (s >= 8.5) return 3.7;
    if (s >= 8.0) return 3.5;
    if (s >= 7.0) return 3.0;
    if (s >= 6.5) return 2.5;
    if (s >= 5.5) return 2.0;
    if (s >= 5.0) return 1.5;
    if (s >= 4.0) return 1.0;
    return 0.0;
  };

  const projectedGpa = useMemo(() => {
    const existingPts = grades.reduce((sum, g) => {
      if (g.total_score_10 == null) return sum;
      return sum + scoreToGpa4(g.total_score_10) * g.credits;
    }, 0);
    const existingCr = grades.filter(g => g.total_score_10 != null).reduce((sum, g) => sum + g.credits, 0);
    const simPts = simCourses.reduce((sum, c) => {
      const cr = parseFloat(c.credits);
      const sc = parseFloat(c.score);
      if (isNaN(cr) || isNaN(sc) || cr <= 0) return sum;
      return sum + scoreToGpa4(Math.min(10, Math.max(0, sc))) * cr;
    }, 0);
    const simCr = simCourses.reduce((sum, c) => {
      const cr = parseFloat(c.credits);
      return isNaN(cr) || cr <= 0 ? sum : sum + cr;
    }, 0);
    const total = existingCr + simCr;
    return total > 0 ? (existingPts + simPts) / total : 0;
  }, [grades, simCourses]);

  const gpa4 = dashboard?.gpa_4 ?? 0;
  const academicRank =
    gpa4 >= 3.6 ? 'Xuất sắc' :
    gpa4 >= 3.2 ? 'Giỏi' :
    gpa4 >= 2.5 ? 'Khá' :
    gpa4 >= 2.0 ? 'Trung bình' :
    gpa4 > 0 ? 'Yếu' : 'N/A';

  if (loading) {
    return (
      <AppLayout title="Kết quả học tập">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Kết quả học tập" subtitle="Xem điểm và GPA theo từng học kỳ">
      <div className="space-y-6">
        {/* Stats */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
          <StatCard
            title="GPA Tích lũy (thang 4)"
            value={dashboard?.gpa_4?.toFixed(2) || '0.00'}
            icon={GraduationCap}
          />
          <StatCard
            title="Điểm TB (thang 10)"
            value={dashboard?.gpa_10?.toFixed(2) || '0.00'}
            icon={TrendingUp}
          />
          <StatCard
            title="Trạng thái"
            value={dashboard?.academic_status === 'normal' ? 'Bình thường' : dashboard?.academic_status || 'N/A'}
            icon={Award}
          />
          <StatCard
            title="Xếp loại học lực"
            value={academicRank}
            icon={Award}
            description={`GPA: ${gpa4.toFixed(2)} / 4.0`}
          />
          <StatCard
            title="Tín chỉ tích lũy"
            value={String(dashboard?.total_credits_earned || 0)}
            icon={Target}
            description={`Đạt: ${passedCredits} | Tổng: ${totalCredits}`}
          />
        </div>

        {/* GPA Trend Chart */}
        {termGpaData.length >= 2 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <TrendingUp className="h-5 w-5 text-primary" />
                Biểu đồ GPA theo học kỳ
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={termGpaData} margin={{ top: 8, right: 24, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.4} />
                  <XAxis dataKey="term" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 4]} ticks={[0, 1, 2, 2.5, 3, 3.5, 3.7, 4]} tick={{ fontSize: 11 }} />
                  <RechartsTooltip formatter={(v: number) => [v.toFixed(2), 'GPA']} />
                  <ReferenceLine y={2.0} stroke="#f97316" strokeDasharray="4 2" label={{ value: 'Min 2.0', position: 'right', fontSize: 10, fill: '#f97316' }} />
                  <ReferenceLine y={3.2} stroke="#22c55e" strokeDasharray="4 2" label={{ value: 'Giỏi 3.2', position: 'right', fontSize: 10, fill: '#22c55e' }} />
                  <Line type="monotone" dataKey="gpa" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 5, fill: '#6366f1' }} activeDot={{ r: 7 }} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        )}

        {/* Grades Table */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Bảng điểm chi tiết</CardTitle>
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-muted-foreground" />
              <Select value={termFilter} onValueChange={setTermFilter}>
                <SelectTrigger className="w-[160px]">
                  <SelectValue placeholder="Học kỳ" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả học kỳ</SelectItem>
                  {terms.map((t) => (
                    <SelectItem key={t} value={t!}>{t}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {grades.length === 0 ? (
              <p className="text-center text-muted-foreground py-8">Chưa có kết quả học tập</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Mã HP</TableHead>
                    <TableHead>Tên học phần</TableHead>
                    <TableHead className="text-center">Tín chỉ</TableHead>
                    <TableHead className="text-center">Chuyên cần</TableHead>
                    <TableHead className="text-center">Giữa kỳ</TableHead>
                    <TableHead className="text-center">Cuối kỳ</TableHead>
                    <TableHead className="text-center">TB (10)</TableHead>
                    <TableHead className="text-center">Điểm chữ</TableHead>
                    <TableHead className="text-center">Học kỳ</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {displayedGrades.map((grade, index) => (
                    <TableRow key={index}>
                      <TableCell className="font-medium">
                        <div className="flex items-center gap-1 group">
                          <span>{grade.course_code}</span>
                          <button
                            onClick={() => copyCode(grade.course_code)}
                            className="opacity-0 group-hover:opacity-100 transition-opacity p-0.5 rounded hover:bg-muted"
                            title="Sao chép mã môn"
                          >
                            {copiedCode === grade.course_code
                              ? <Check className="h-3 w-3 text-green-600" />
                              : <Copy className="h-3 w-3 text-muted-foreground" />}
                          </button>
                        </div>
                      </TableCell>
                      <TableCell>{grade.course_name}</TableCell>
                      <TableCell className="text-center">{grade.credits}</TableCell>
                      <TableCell className="text-center">{grade.attendance_score?.toFixed(1) || '-'}</TableCell>
                      <TableCell className="text-center">{grade.midterm1_score?.toFixed(1) || '-'}</TableCell>
                      <TableCell className="text-center">{grade.final_score?.toFixed(1) || '-'}</TableCell>
                      <TableCell className="text-center font-medium">{grade.total_score_10?.toFixed(2) || '-'}</TableCell>
                      <TableCell className="text-center">
                        {grade.letter_grade ? (
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Badge className={gradeColors[grade.letter_grade] || 'bg-gray-100 text-gray-700'}>
                                {grade.letter_grade}
                              </Badge>
                            </TooltipTrigger>
                            <TooltipContent>
                              <p>{gradeTooltips[grade.letter_grade] || grade.letter_grade}</p>
                            </TooltipContent>
                          </Tooltip>
                        ) : '-'}
                      </TableCell>
                      <TableCell className="text-center text-sm text-muted-foreground">{grade.term}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
            {grades.length > 0 && (
              <div className="mt-4 pt-4 border-t flex justify-between items-center">
                <div className="text-sm text-muted-foreground">
                  Tổng số tín chỉ đã học: <strong>{totalCredits}</strong>
                </div>
                <div className="text-lg font-semibold">
                  GPA Tích lũy: <span className="text-primary">{dashboard?.gpa_4?.toFixed(2) || '0.00'}</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* What-If GPA Simulator */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calculator className="h-5 w-5 text-primary" />
              Mô phỏng GPA dự kiến
            </CardTitle>
            <p className="text-sm text-muted-foreground">Thêm môn học dự kiến để xem GPA tích lũy sẽ thay đổi như thế nào</p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              {simCourses.map(c => (
                <div key={c.id} className="flex gap-2 items-center">
                  <Input
                    placeholder="Tên môn học"
                    value={c.name}
                    onChange={e => setSimCourses(prev => prev.map(x => x.id === c.id ? { ...x, name: e.target.value } : x))}
                    className="flex-1"
                  />
                  <Input
                    type="number"
                    placeholder="TC"
                    min={1}
                    max={6}
                    value={c.credits}
                    onChange={e => setSimCourses(prev => prev.map(x => x.id === c.id ? { ...x, credits: e.target.value } : x))}
                    className="w-20 text-center"
                  />
                  <Input
                    type="number"
                    placeholder="Điểm"
                    min={0}
                    max={10}
                    step={0.5}
                    value={c.score}
                    onChange={e => setSimCourses(prev => prev.map(x => x.id === c.id ? { ...x, score: e.target.value } : x))}
                    className="w-24 text-center"
                  />
                  <button
                    onClick={() => setSimCourses(prev => prev.filter(x => x.id !== c.id))}
                    className="p-1 text-destructive hover:bg-destructive/10 rounded"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
            <button
              onClick={() => {
                setSimCourses(prev => [...prev, { id: nextSimId, name: '', credits: '3', score: '' }]);
                setNextSimId(n => n + 1);
              }}
              className="flex items-center gap-1 text-sm text-primary hover:underline"
            >
              <Plus className="h-4 w-4" /> Thêm môn học
            </button>
            {simCourses.length > 0 && (
              <div className="mt-4 p-4 bg-muted rounded-lg flex justify-between items-center">
                <div className="text-sm text-muted-foreground">GPA dự kiến (sau khi học thêm {simCourses.filter(c => parseFloat(c.credits) > 0 && parseFloat(c.score) >= 0).length} môn)</div>
                <div className="text-xl font-bold">
                  <span className={projectedGpa >= gpa4 ? 'text-green-600' : 'text-destructive'}>
                    {projectedGpa.toFixed(2)}
                  </span>
                  <span className="text-sm text-muted-foreground ml-2">
                    ({projectedGpa >= gpa4 ? '+' : ''}{(projectedGpa - gpa4).toFixed(2)} so với hiện tại)
                  </span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
