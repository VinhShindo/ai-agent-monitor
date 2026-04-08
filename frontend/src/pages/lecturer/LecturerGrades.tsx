import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { GraduationCap, Save, Upload, Download, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import { lecturerService, type CourseSection, type SectionGrade } from '@/services';

export default function LecturerGrades() {
  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(true);
  const [sections, setSections] = useState<CourseSection[]>([]);
  const [selectedSection, setSelectedSection] = useState<string>('');
  const [gradesData, setGradesData] = useState<SectionGrade[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const fetchSections = async () => {
      try {
        setError(null);
        const data = await lecturerService.getSections();
        setSections(data);
        const preselect = searchParams.get('section');
        if (preselect && data.find(s => String(s.id) === preselect)) {
          setSelectedSection(preselect);
        } else if (data.length > 0) {
          setSelectedSection(String(data[0].id));
        }
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp học phần';
        setError(message);
        setSections([]);
        toast.error(message);
      } finally {
        setLoading(false);
      }
    };
    fetchSections();
  }, [searchParams]);

  useEffect(() => {
    const fetchGrades = async () => {
      if (!selectedSection) return;
      try {
        setError(null);
        const data = await lecturerService.getGrades(parseInt(selectedSection));
        setGradesData(data);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải dữ liệu điểm';
        setError(message);
        setGradesData([]);
        toast.error(message);
      }
    };
    fetchGrades();
  }, [selectedSection]);

  const handleGradeChange = (enrollmentId: number, field: string, value: string) => {
    const numValue = value === '' ? null : parseFloat(value);
    if (numValue !== null && (numValue < 0 || numValue > 10)) return;
    
    setGradesData(prev =>
      prev.map(s => s.enrollment_id === enrollmentId ? { ...s, [field]: numValue } : s)
    );
  };

  const handleExportCSV = () => {
    if (!gradesData.length) {
      toast.error('Chưa có dữ liệu điểm để xuất');
      return;
    }
    const section = sections.find(s => String(s.id) === selectedSection);
    const header = 'STT,MSSV,Họ và tên,Chuyên cần,Giữa kỳ 1,Giữa kỳ 2,Cuối kỳ,Tổng kết,Điểm chữ';
    const rows = gradesData.map((g, i) =>
      [
        i + 1,
        g.student_code,
        `"${g.full_name}"`,
        g.attendance_score ?? '',
        g.midterm1_score ?? '',
        g.midterm2_score ?? '',
        g.final_score ?? '',
        g.total_score_10 ?? '',
        g.letter_grade ?? '',
      ].join(',')
    );
    const csv = [header, ...rows].join('\n');
    const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `diem_${section?.code || 'lop'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleSave = async () => {
    try {
      const grades = gradesData
      .map(g => ({
        enrollment_id: g.enrollment_id,
        attendance_score: g.attendance_score ?? undefined,
        midterm1_score: g.midterm1_score ?? undefined,
        midterm2_score: g.midterm2_score ?? undefined,
        final_score: g.final_score ?? undefined,
      }))
      .filter(g =>
        g.attendance_score !== undefined ||
        g.midterm1_score !== undefined ||
        g.midterm2_score !== undefined ||
        g.final_score !== undefined
      );

      if (grades.length === 0) {
        toast.error('Chưa có điểm nào để lưu');
        return;
      }

      setSaving(true);
      await lecturerService.updateGrades(grades);
      toast.success('Đã lưu điểm thành công');
    } catch (error) {
      console.error('Error saving grades:', error);
      toast.error('Lỗi khi lưu điểm');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <AppLayout title="Nhập điểm">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  const currentSection = sections.find(s => String(s.id) === selectedSection);

  return (
    <AppLayout title="Nhập điểm" subtitle="Cập nhật điểm cho sinh viên">
      <div className="space-y-6">
        {/* Controls */}
        <Card>
          <CardContent className="p-4">
            <div className="flex flex-wrap gap-4 items-center justify-between">
              <div className="flex-1 min-w-[200px] max-w-xs">
                <Select value={selectedSection} onValueChange={setSelectedSection}>
                  <SelectTrigger>
                    <SelectValue placeholder="Chọn lớp học phần" />
                  </SelectTrigger>
                  <SelectContent>
                    {sections.map((section) => (
                      <SelectItem key={section.id} value={String(section.id)}>
                        {section.code} - {section.course?.name || 'N/A'}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="flex gap-2">
                <Button variant="outline">
                  <Upload className="mr-2 h-4 w-4" />
                  Import Excel
                </Button>
                <Button variant="outline" onClick={handleExportCSV}>
                  <Download className="mr-2 h-4 w-4" />
                  Xuất CSV
                </Button>
                <Button onClick={handleSave} disabled={saving}>
                  <Save className="mr-2 h-4 w-4" />
                  {saving ? 'Đang lưu...' : 'Lưu điểm'}
                </Button>
              </div>
            </div>
            {sections.length === 0 && !error && (
              <p className="text-xs text-muted-foreground mt-3">Bạn chưa được phân công lớp học phần nào trong học kỳ hiện tại.</p>
            )}
            {error && (
              <p className="text-xs text-destructive mt-3">{error}</p>
            )}
          </CardContent>
        </Card>

        {/* Grade info */}
        <Card>
          <CardContent className="p-4">
            <div className="flex gap-6 text-sm">
              <span><strong>Hệ số:</strong> Giữa kỳ (30%) + Cuối kỳ (50%) + Bài tập/Đồ án (20%)</span>
              <Badge variant="outline">Thang điểm: 0 - 10</Badge>
            </div>
          </CardContent>
        </Card>

        {/* Grades table */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <GraduationCap className="h-5 w-5 text-primary" />
              Bảng điểm {currentSection?.code} - {currentSection?.course?.name || 'N/A'}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {gradesData.length === 0 ? (
              <p className="text-center text-muted-foreground py-8">Chưa có dữ liệu điểm</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>STT</TableHead>
                    <TableHead>MSSV</TableHead>
                    <TableHead>Họ và tên</TableHead>
                    <TableHead className="text-center">Chuyên cần</TableHead>
                    <TableHead className="text-center">Giữa kỳ 1</TableHead>
                    <TableHead className="text-center">Giữa kỳ 2</TableHead>
                    <TableHead className="text-center">Cuối kỳ</TableHead>
                    <TableHead className="text-center">Tổng kết</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {gradesData.map((student, index) => (
                    <TableRow key={student.enrollment_id}>
                      <TableCell>{index + 1}</TableCell>
                      <TableCell className="font-mono text-sm">{student.student_code}</TableCell>
                      <TableCell className="font-medium">{student.full_name}</TableCell>
                      <TableCell className="text-center">
                        <Input
                          type="number"
                          min="0"
                          max="10"
                          step="0.5"
                          className="w-20 text-center mx-auto"
                          value={student.attendance_score ?? ''}
                          onChange={(e) => handleGradeChange(student.enrollment_id, 'attendance_score', e.target.value)}
                        />
                      </TableCell>
                      <TableCell className="text-center">
                        <Input
                          type="number"
                          min="0"
                          max="10"
                          step="0.5"
                          className="w-20 text-center mx-auto"
                          value={student.midterm1_score ?? ''}
                          onChange={(e) => handleGradeChange(student.enrollment_id, 'midterm1_score', e.target.value)}
                        />
                      </TableCell>
                      <TableCell className="text-center">
                        <Input
                          type="number"
                          min="0"
                          max="10"
                          step="0.5"
                          className="w-20 text-center mx-auto"
                          value={student.midterm2_score ?? ''}
                          onChange={(e) => handleGradeChange(student.enrollment_id, 'midterm2_score', e.target.value)}
                        />
                      </TableCell>
                      <TableCell className="text-center">
                        <Input
                          type="number"
                          min="0"
                          max="10"
                          step="0.5"
                          className="w-20 text-center mx-auto"
                          value={student.final_score ?? ''}
                          onChange={(e) => handleGradeChange(student.enrollment_id, 'final_score', e.target.value)}
                        />
                      </TableCell>
                      <TableCell className="text-center">
                        {student.total_score_10 !== null ? (
                          <Badge className={student.total_score_10 >= 5 ? 'bg-green-100 text-green-700' : 'bg-destructive/10 text-destructive'}>
                            {student.total_score_10.toFixed(1)} ({student.letter_grade || '--'})
                          </Badge>
                        ) : (
                          <span className="text-muted-foreground">--</span>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
