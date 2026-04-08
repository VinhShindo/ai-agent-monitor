import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Checkbox } from '@/components/ui/checkbox';
import { CheckSquare, Users, Calendar, Save, Loader2, BellRing } from 'lucide-react';
import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import { lecturerService, type CourseSection, type SectionStudent } from '@/services';

interface AttendanceItem {
  student_id: number;
  student_code: string;
  full_name: string;
  status: 'present' | 'late' | 'absent';
}

export default function LecturerAttendance() {
  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(true);
  const [sections, setSections] = useState<CourseSection[]>([]);
  const [selectedSection, setSelectedSection] = useState<string>('');
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [students, setStudents] = useState<SectionStudent[]>([]);
  const [attendanceData, setAttendanceData] = useState<AttendanceItem[]>([]);
  const [alerting, setAlerting] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
    const fetchStudents = async () => {
      if (!selectedSection) return;
      try {
        setError(null);
        const data = await lecturerService.getSectionStudents(parseInt(selectedSection));
        setStudents(data);
        setAttendanceData(data.map(s => ({
          student_id: s.student_id,
          student_code: s.student_code,
          full_name: s.full_name,
          status: 'present' as const,
        })));
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách sinh viên lớp này';
        setError(message);
        setStudents([]);
        setAttendanceData([]);
        toast.error(message);
      }
    };
    fetchStudents();
  }, [selectedSection]);

  const handleStatusChange = (studentId: number, newStatus: 'present' | 'late' | 'absent') => {
    setAttendanceData(prev =>
      prev.map(s => s.student_id === studentId ? { ...s, status: newStatus } : s)
    );
  };

  const handleSave = async () => {
    if (!selectedSection) return;
    try {
      const result = await lecturerService.createAttendance({
        section_id: parseInt(selectedSection),
        session_date: selectedDate,
        session_number: 1,
        attendances: attendanceData.map(a => ({
          student_id: a.student_id,
          status: a.status,
        })),
      });

      const autoAlerted = result.auto_alerted_absent || 0;
      if (autoAlerted > 0) {
        const notifications = result.auto_notifications_created || 0;
        const emailsSent = result.auto_emails_sent || 0;
        const emailCandidates = result.auto_email_candidates || 0;
        const emailFailed = result.auto_email_failed || 0;
        const missingEmail = result.auto_missing_email || 0;

        if (emailCandidates > 0 && emailsSent === 0) {
          toast.warning(
            `Đã lưu điểm danh và cảnh báo ${autoAlerted} SV vắng (${notifications} thông báo). Email chưa gửi được (0/${emailCandidates}). Vui lòng kiểm tra SMTP hoặc inbox spam.`
          );
        } else {
          toast.success(
            `Đã lưu điểm danh và tự động cảnh báo ${autoAlerted} SV vắng (${notifications} thông báo, ${emailsSent}/${emailCandidates} email gửi thành công).`
          );
        }

        if (emailFailed > 0 || missingEmail > 0) {
          toast.info(
            `Chi tiết email: thất bại ${emailFailed}, thiếu email sinh viên ${missingEmail}.`
          );
        }
      } else {
        toast.success('Đã lưu điểm danh thành công!');
      }
    } catch (error) {
      console.error('Error saving attendance:', error);
      toast.error('Lỗi khi lưu điểm danh');
    }
  };

  const handleAlertAbsent = async () => {
    const absentStudents = attendanceData.filter(s => s.status === 'absent');
    if (absentStudents.length === 0) {
      toast.info('Không có sinh viên vắng mặt trong buổi này');
      return;
    }
    setAlerting(true);
    try {
      const grades = await lecturerService.getGrades(parseInt(selectedSection));
      const gradeMap = new Map(grades.map(g => [g.student_code, g.enrollment_id]));
      const enrollmentIds = absentStudents
        .map(s => gradeMap.get(s.student_code))
        .filter((id): id is number => id !== undefined);
      if (enrollmentIds.length === 0) {
        toast.error('Không tìm được thông tin đăng ký học của sinh viên vắng');
        return;
      }
      const result = await lecturerService.alertStudents({
        enrollment_ids: enrollmentIds,
        section_id: parseInt(selectedSection),
        send_email: true,
        send_notification: true,
      });
      toast.success(`Đã gửi cảnh báo đến ${result.notified} sinh viên vắng mặt`);
    } catch (error) {
      console.error('Error alerting students:', error);
      toast.error('Lỗi khi gửi cảnh báo');
    } finally {
      setAlerting(false);
    }
  };

  if (loading) {
    return (
      <AppLayout title="Điểm danh">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  const presentCount = attendanceData.filter(s => s.status === 'present').length;
  const absentCount = attendanceData.filter(s => s.status === 'absent').length;
  const lateCount = attendanceData.filter(s => s.status === 'late').length;

  return (
    <AppLayout title="Điểm danh" subtitle="Điểm danh sinh viên theo buổi học">
      <div className="space-y-6">
        {/* Controls */}
        <Card>
          <CardContent className="p-4">
            <div className="flex flex-wrap gap-4 items-center">
              <div className="flex-1 min-w-[200px]">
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
              <div className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-muted-foreground" />
                <input
                  type="date"
                  value={selectedDate}
                  onChange={(e) => setSelectedDate(e.target.value)}
                  className="px-3 py-2 border rounded-md text-sm"
                />
              </div>
              <Button onClick={handleSave}>
                <Save className="mr-2 h-4 w-4" />
                Lưu điểm danh
              </Button>
              <Button
                variant="outline"
                onClick={handleAlertAbsent}
                disabled={alerting || attendanceData.filter(s => s.status === 'absent').length === 0}
                className="text-orange-600 border-orange-300 hover:bg-orange-50"
              >
                {alerting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <BellRing className="mr-2 h-4 w-4" />}
                Cảnh báo vắng ({attendanceData.filter(s => s.status === 'absent').length})
              </Button>
            </div>
            {sections.length === 0 && !error && (
              <p className="text-xs text-muted-foreground mt-3">Bạn chưa được phân công lớp học phần nào trong học kỳ hiện tại.</p>
            )}
            {error && (
              <p className="text-xs text-destructive mt-3">{error}</p>
            )}
          </CardContent>
        </Card>

        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <Users className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{attendanceData.length}</p>
                  <p className="text-xs text-muted-foreground">Tổng SV</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-green-600">{presentCount}</p>
              <p className="text-xs text-muted-foreground">Có mặt</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-yellow-600">{lateCount}</p>
              <p className="text-xs text-muted-foreground">Đi trễ</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-destructive">{absentCount}</p>
              <p className="text-xs text-muted-foreground">Vắng</p>
            </CardContent>
          </Card>
        </div>

        {/* Attendance table */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckSquare className="h-5 w-5 text-primary" />
              Điểm danh buổi {new Date(selectedDate).toLocaleDateString('vi-VN')}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>STT</TableHead>
                  <TableHead>MSSV</TableHead>
                  <TableHead>Họ và tên</TableHead>
                  <TableHead className="text-center">Có mặt</TableHead>
                  <TableHead className="text-center">Đi trễ</TableHead>
                  <TableHead className="text-center">Vắng</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {attendanceData.map((student, index) => (
                  <TableRow key={student.student_id}>
                    <TableCell>{index + 1}</TableCell>
                    <TableCell className="font-mono text-sm">{student.student_code}</TableCell>
                    <TableCell className="font-medium">{student.full_name}</TableCell>
                    <TableCell className="text-center">
                      <Checkbox
                        checked={student.status === 'present'}
                        onCheckedChange={() => handleStatusChange(student.student_id, 'present')}
                      />
                    </TableCell>
                    <TableCell className="text-center">
                      <Checkbox
                        checked={student.status === 'late'}
                        onCheckedChange={() => handleStatusChange(student.student_id, 'late')}
                      />
                    </TableCell>
                    <TableCell className="text-center">
                      <Checkbox
                        checked={student.status === 'absent'}
                        onCheckedChange={() => handleStatusChange(student.student_id, 'absent')}
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
