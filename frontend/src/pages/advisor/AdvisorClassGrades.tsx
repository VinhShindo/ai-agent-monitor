import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Download, GraduationCap, Loader2, Search } from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import { api, API_BASE_URL } from '@/lib/api';

interface ClassInfo {
  id: number;
  code: string;
  name: string;
}

interface CourseGrade {
  course_code: string;
  course_name: string;
  term_name: string;
  total_score_10: number | null;
  letter_grade: string | null;
  is_passed: boolean | null;
}

interface StudentGradeRow {
  student_id: number;
  student_code: string;
  full_name: string;
  class_code: string;
  gpa_10: number | null;
  academic_status: string;
  grades: CourseGrade[];
}

const STATUS_LABEL: Record<string, string> = {
  normal: 'Bình thường',
  warning: 'Cảnh báo',
  probation: 'Quản chế',
  suspended: 'Đình chỉ',
};

export default function AdvisorClassGrades() {
  const [classes, setClasses] = useState<ClassInfo[]>([]);
  const [selectedClass, setSelectedClass] = useState<string>('');
  const [students, setStudents] = useState<StudentGradeRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadingClasses, setLoadingClasses] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [expandedId, setExpandedId] = useState<number | null>(null);

  useEffect(() => {
    api.get<ClassInfo[]>('/advisors/classes')
      .then(data => {
        setClasses(data);
        if (data.length > 0) setSelectedClass(String(data[0].id));
      })
      .catch((err: unknown) => {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp';
        setError(message);
        toast.error(message);
      })
      .finally(() => setLoadingClasses(false));
  }, []);

  const fetchGrades = useCallback(async (classId: string) => {
    if (!classId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.get<StudentGradeRow[]>('/advisors/class-grades', { class_id: Number(classId) });
      setStudents(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể tải bảng điểm';
      setError(message);
      setStudents([]);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedClass) fetchGrades(selectedClass);
  }, [selectedClass, fetchGrades]);

  const handleExport = () => {
    const token = localStorage.getItem('access_token');
    const url = `${API_BASE_URL}/advisors/export/grades${selectedClass ? `?class_id=${selectedClass}` : ''}`;
    fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      .then(res => res.blob())
      .then(blob => {
        const href = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = href;
        a.download = 'bang_diem.csv';
        a.click();
        URL.revokeObjectURL(href);
      })
      .catch(() => toast.error('Không thể xuất file'));
  };

  const filtered = students.filter(s =>
    s.full_name.toLowerCase().includes(search.toLowerCase()) ||
    s.student_code.toLowerCase().includes(search.toLowerCase()),
  );

  const getLetterBadgeColor = (letter: string | null) => {
    if (!letter) return 'bg-gray-100 text-gray-500';
    if (['A', 'A+'].includes(letter)) return 'bg-green-100 text-green-700';
    if (letter.startsWith('B')) return 'bg-blue-100 text-blue-700';
    if (letter.startsWith('C')) return 'bg-yellow-100 text-yellow-700';
    return 'bg-red-100 text-red-700';
  };

  return (
    <AppLayout title="Bảng điểm toàn lớp" subtitle="Xem điểm toàn bộ sinh viên trong lớp hành chính">
      <div className="space-y-6">
        {/* Filters */}
        <Card>
          <CardContent className="pt-5">
            <div className="flex flex-wrap gap-3">
              <div className="flex-1 min-w-[200px]">
                <div className="relative">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    placeholder="Tìm theo tên hoặc mã SV..."
                    value={search}
                    onChange={e => setSearch(e.target.value)}
                    className="pl-9"
                  />
                </div>
              </div>
              <Select value={selectedClass} onValueChange={setSelectedClass} disabled={loadingClasses}>
                <SelectTrigger className="w-[220px]">
                  <SelectValue placeholder="Chọn lớp hành chính" />
                </SelectTrigger>
                <SelectContent>
                  {classes.map(c => (
                    <SelectItem key={c.id} value={String(c.id)}>{c.code} — {c.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button variant="outline" onClick={() => fetchGrades(selectedClass)} disabled={loading || !selectedClass}>
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Làm mới'}
              </Button>
              <Button variant="outline" onClick={handleExport} disabled={!selectedClass}>
                <Download className="mr-2 h-4 w-4" />Xuất CSV
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Table */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <GraduationCap className="h-5 w-5 text-primary" />
              Bảng điểm — {filtered.length} sinh viên
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            {loading ? (
              <div className="flex items-center justify-center py-12 text-muted-foreground">
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />Đang tải...
              </div>
            ) : error ? (
              <div className="text-center py-12">
                <p className="text-sm text-destructive mb-3">{error}</p>
                <Button variant="outline" onClick={() => fetchGrades(selectedClass)} disabled={!selectedClass}>Thử lại</Button>
              </div>
            ) : filtered.length === 0 ? (
              <p className="text-center py-12 text-muted-foreground">Chưa có dữ liệu</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b bg-muted/50">
                      <th className="text-left py-3 px-4 font-medium">Họ và tên</th>
                      <th className="text-left py-3 px-4 font-medium">Mã SV</th>
                      <th className="text-center py-3 px-4 font-medium">GPA (10)</th>
                      <th className="text-center py-3 px-4 font-medium">Tình trạng</th>
                      <th className="text-center py-3 px-4 font-medium">Số môn</th>
                      <th className="text-center py-3 px-4 font-medium">Chi tiết</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map(s => (
                      <>
                        <tr key={s.student_id} className="border-b hover:bg-muted/30 transition-colors">
                          <td className="py-3 px-4 font-medium">{s.full_name}</td>
                          <td className="py-3 px-4 text-muted-foreground">{s.student_code}</td>
                          <td className="py-3 px-4 text-center">
                            <span className={`font-semibold ${s.gpa_10 !== null && s.gpa_10 < 2.0 ? 'text-red-600' : s.gpa_10 !== null && s.gpa_10 < 2.5 ? 'text-orange-500' : 'text-green-600'}`}>
                              {s.gpa_10?.toFixed(2) ?? '—'}
                            </span>
                          </td>
                          <td className="py-3 px-4 text-center">
                            <Badge className={s.academic_status === 'normal' ? 'bg-green-100 text-green-700' : s.academic_status === 'warning' ? 'bg-yellow-100 text-yellow-700' : 'bg-red-100 text-red-700'}>
                              {STATUS_LABEL[s.academic_status] || s.academic_status}
                            </Badge>
                          </td>
                          <td className="py-3 px-4 text-center text-muted-foreground">
                            {s.grades.length} môn
                          </td>
                          <td className="py-3 px-4 text-center">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => setExpandedId(expandedId === s.student_id ? null : s.student_id)}
                            >
                              {expandedId === s.student_id ? 'Thu gọn' : 'Xem điểm'}
                            </Button>
                          </td>
                        </tr>
                        {expandedId === s.student_id && (
                          <tr key={`detail-${s.student_id}`} className="border-b bg-muted/20">
                            <td colSpan={6} className="px-6 py-4">
                              <div className="text-xs font-medium text-muted-foreground mb-2">Điểm từng môn học:</div>
                              {s.grades.length === 0 ? (
                                <p className="text-sm text-muted-foreground">Chưa có dữ liệu điểm</p>
                              ) : (
                                <table className="w-full text-sm border rounded-lg overflow-hidden">
                                  <thead>
                                    <tr className="bg-muted">
                                      <th className="text-left py-2 px-3 font-medium">Môn học</th>
                                      <th className="text-left py-2 px-3 font-medium">Học kỳ</th>
                                      <th className="text-center py-2 px-3 font-medium">Điểm</th>
                                      <th className="text-center py-2 px-3 font-medium">Chữ</th>
                                      <th className="text-center py-2 px-3 font-medium">Kết quả</th>
                                    </tr>
                                  </thead>
                                  <tbody>
                                    {s.grades.map((g, idx) => (
                                      <tr key={idx} className="border-t">
                                        <td className="py-2 px-3">{g.course_name} <span className="text-muted-foreground">({g.course_code})</span></td>
                                        <td className="py-2 px-3 text-muted-foreground">{g.term_name}</td>
                                        <td className="py-2 px-3 text-center font-medium">{g.total_score_10 ?? '—'}</td>
                                        <td className="py-2 px-3 text-center">
                                          <Badge className={getLetterBadgeColor(g.letter_grade)}>{g.letter_grade || '—'}</Badge>
                                        </td>
                                        <td className="py-2 px-3 text-center">
                                          {g.is_passed === null ? '—' : g.is_passed
                                            ? <span className="text-green-600 font-medium">Đạt</span>
                                            : <span className="text-red-600 font-medium">Trượt</span>
                                          }
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              )}
                            </td>
                          </tr>
                        )}
                      </>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
