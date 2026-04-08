import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter,
} from '@/components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Progress } from '@/components/ui/progress';
import { CheckSquare, XCircle, Clock, AlertTriangle, Loader2, Send } from 'lucide-react';
import { PieChart, Pie, Cell, Tooltip as RechartsTooltip, Legend, ResponsiveContainer } from 'recharts';
import { useState, useEffect, useMemo } from 'react';
import { studentService, type Attendance, type Enrollment } from '@/services';
import { toast } from 'sonner';

interface CourseAttendance {
  courseCode: string;
  courseName: string;
  total: number;
  present: number;
  absent: number;
  late: number;
  sessions: Attendance[];
}

const statusIcons = {
  present: CheckSquare,
  absent: XCircle,
  late: Clock,
};

export default function StudentAttendance() {
  const [attendanceData, setAttendanceData] = useState<Attendance[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCourse, setSelectedCourse] = useState('all');
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [absenceOpen, setAbsenceOpen] = useState(false);
  const [absenceCourse, setAbsenceCourse] = useState('');
  const [absenceDate, setAbsenceDate] = useState(new Date().toISOString().split('T')[0]);
  const [absenceReason, setAbsenceReason] = useState('');
  const [absenceSending, setAbsenceSending] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const data = await studentService.getAttendance();
        setAttendanceData(data);
      } catch {
        toast.error('Không thể tải dữ liệu điểm danh');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
    studentService.getEnrollments().then(e => setEnrollments(e)).catch(() => {});
  }, []);

  const grouped = useMemo<CourseAttendance[]>(() => {
    const map = new Map<string, CourseAttendance>();
    for (const item of attendanceData) {
      if (!map.has(item.course_code)) {
        map.set(item.course_code, {
          courseCode: item.course_code,
          courseName: item.course_name,
          total: 0,
          present: 0,
          absent: 0,
          late: 0,
          sessions: [],
        });
      }
      const entry = map.get(item.course_code)!;
      entry.total += 1;
      if (item.status === 'present') entry.present += 1;
      else if (item.status === 'absent') entry.absent += 1;
      else if (item.status === 'late') entry.late += 1;
      entry.sessions.push(item);
    }
    return Array.from(map.values());
  }, [attendanceData]);

  const totalStats = useMemo(
    () =>
      grouped.reduce(
        (acc, c) => ({ total: acc.total + c.total, present: acc.present + c.present, absent: acc.absent + c.absent, late: acc.late + c.late }),
        { total: 0, present: 0, absent: 0, late: 0 },
      ),
    [grouped],
  );

  const attendanceRate = totalStats.total > 0 ? Math.round((totalStats.present / totalStats.total) * 100) : 0;

  // Courses at risk of insufficient attendance (< 80%)
  const warningCourses = useMemo(
    () => grouped.filter((c) => c.total >= 3 && Math.round((c.present / c.total) * 100) < 80),
    [grouped],
  );

  const filteredData = selectedCourse === 'all' ? grouped : grouped.filter((c) => c.courseCode === selectedCourse);
  const selectedDetail = grouped.find((c) => c.courseCode === selectedCourse);

  const handleAbsenceSubmit = async () => {
    if (!absenceCourse || !absenceDate || !absenceReason.trim()) {
      toast.error('Vui lòng điền đầy đủ thông tin');
      return;
    }
    const enrollment = enrollments.find(e => e.course_code === absenceCourse);
    if (!enrollment) {
      toast.error('Không tìm thấy đăng ký học phần');
      return;
    }
    setAbsenceSending(true);
    try {
      await studentService.submitAbsenceRequest({
        enrollment_id: enrollment.id,
        absence_date: absenceDate,
        reason: absenceReason,
      });
      toast.success('Đã gửi đơn xin phép vắng đến giảng viên!');
      setAbsenceOpen(false);
      setAbsenceReason('');
    } catch {
      toast.error('Gửi đơn thất bại, vui lòng thử lại');
    } finally {
      setAbsenceSending(false);
    }
  };

  return (
    <AppLayout title="Điểm danh" subtitle="Theo dõi chuyên cần các môn học">
      <div className="space-y-6">
        {/* Attendance warnings */}
        {warningCourses.length > 0 && (
          <Alert variant="destructive" className="border-orange-400 bg-orange-50 text-orange-900">
            <AlertTriangle className="h-4 w-4 !text-orange-500" />
            <AlertDescription>
              <strong>Cảnh báo chuyên cần:</strong> Bạn có {warningCourses.length} môn học có tỷ lệ chuyên cần dưới 80%:{' '}
              {warningCourses.map((c, i) => (
                <span key={c.courseCode}>
                  <strong>{c.courseName}</strong> ({Math.round((c.present / c.total) * 100)}%)
                  {i < warningCourses.length - 1 ? ', ' : ''}
                </span>
              ))}
              . Tiếp tục vắng có thể bị cấm thi.
            </AlertDescription>
          </Alert>
        )}

        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <CheckSquare className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{attendanceRate}%</p>
                  <p className="text-xs text-muted-foreground">Tỷ lệ chuyên cần</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-green-600">{totalStats.present}</p>
              <p className="text-xs text-muted-foreground">Có mặt</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-destructive">{totalStats.absent}</p>
              <p className="text-xs text-muted-foreground">Vắng</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-yellow-600">{totalStats.late}</p>
              <p className="text-xs text-muted-foreground">Đi trễ</p>
            </CardContent>
          </Card>
        </div>

        {/* Pie chart phân bố điểm danh */}
        {(totalStats.present + totalStats.absent + totalStats.late) > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CheckSquare className="h-5 w-5 text-primary" />
                Phân bố điểm danh toàn kỳ
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-col md:flex-row items-center gap-6">
                <div className="w-full md:w-64 h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={[
                          { name: 'Có mặt', value: totalStats.present, color: '#22c55e' },
                          { name: 'Vắng', value: totalStats.absent, color: '#ef4444' },
                          { name: 'Đi trễ', value: totalStats.late, color: '#eab308' },
                        ]}
                        cx="50%" cy="50%"
                        innerRadius={50} outerRadius={80}
                        paddingAngle={3}
                        dataKey="value"
                      >
                        {["#22c55e", "#ef4444", "#eab308"].map((color, i) => (
                          <Cell key={i} fill={color} />
                        ))}
                      </Pie>
                      <RechartsTooltip formatter={(v: number) => [`${v} buổi`, '']} />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="flex-1 grid grid-cols-1 gap-3 w-full">
                  {grouped.map(c => (
                    <div key={c.courseCode} className="flex items-center gap-3">
                      <span className="text-sm font-medium w-40 truncate" title={c.courseName}>{c.courseName}</span>
                      <div className="flex-1 bg-muted rounded-full h-2 overflow-hidden">
                        <div
                          className="h-2 rounded-full bg-green-500"
                          style={{ width: `${c.total > 0 ? Math.round(c.present / c.total * 100) : 0}%` }}
                        />
                      </div>
                      <span className="text-xs text-muted-foreground w-12 text-right">
                        {c.total > 0 ? Math.round(c.present / c.total * 100) : 0}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Chi tiết điểm danh</CardTitle>
            <div className="flex items-center gap-2">
              <Dialog open={absenceOpen} onOpenChange={setAbsenceOpen}>
                <DialogTrigger asChild>
                  <Button variant="outline" size="sm" className="text-orange-600 border-orange-300 hover:bg-orange-50">
                    <Send className="mr-2 h-4 w-4" />
                    Xin phép vắng
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Gửi đơn xin phép vắng mặt</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 py-2">
                    <div className="space-y-1">
                      <label className="text-sm font-medium">Môn học</label>
                      <Select value={absenceCourse} onValueChange={setAbsenceCourse}>
                        <SelectTrigger>
                          <SelectValue placeholder="Chọn môn học" />
                        </SelectTrigger>
                        <SelectContent>
                          {enrollments.map(e => (
                            <SelectItem key={e.id} value={e.course_code}>
                              {e.course_code} — {e.course_name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-1">
                      <label className="text-sm font-medium">Ngày vắng</label>
                      <input
                        type="date"
                        value={absenceDate}
                        onChange={e => setAbsenceDate(e.target.value)}
                        className="w-full border rounded-md px-3 py-2 text-sm"
                      />
                    </div>
                    <div className="space-y-1">
                      <label className="text-sm font-medium">Lý do</label>
                      <Textarea
                        placeholder="Nhập lý do vắng mặt..."
                        value={absenceReason}
                        onChange={e => setAbsenceReason(e.target.value)}
                        rows={3}
                      />
                    </div>
                  </div>
                  <DialogFooter>
                    <Button variant="outline" onClick={() => setAbsenceOpen(false)}>Hủy</Button>
                    <Button onClick={handleAbsenceSubmit} disabled={absenceSending}>
                      {absenceSending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
                      Gửi đơn
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
              <Select value={selectedCourse} onValueChange={setSelectedCourse}>
              <SelectTrigger className="w-[250px]">
                <SelectValue placeholder="Chọn môn học" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Tất cả môn học</SelectItem>
                {grouped.map((c) => (
                  <SelectItem key={c.courseCode} value={c.courseCode}>
                    {c.courseCode} - {c.courseName}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-10 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Đang tải...
              </div>
            ) : filteredData.length === 0 ? (
              <p className="text-center text-muted-foreground py-10">Chưa có dữ liệu điểm danh</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Môn học</TableHead>
                    <TableHead className="text-center">Số buổi</TableHead>
                    <TableHead className="text-center">Có mặt</TableHead>
                    <TableHead className="text-center">Vắng</TableHead>
                    <TableHead className="text-center">Trễ</TableHead>
                    <TableHead className="text-center">Tỷ lệ</TableHead>
                    <TableHead>Trạng thái</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredData.map((course) => {
                    const rate = course.total > 0 ? Math.round((course.present / course.total) * 100) : 0;
                    const isWarning = course.absent >= 3;
                    return (
                      <TableRow key={course.courseCode}>
                        <TableCell>
                          <div>
                            <p className="font-medium">{course.courseName}</p>
                            <p className="text-sm text-muted-foreground">{course.courseCode}</p>
                          </div>
                        </TableCell>
                        <TableCell className="text-center">{course.total}</TableCell>
                        <TableCell className="text-center text-green-600 font-medium">{course.present}</TableCell>
                        <TableCell className="text-center text-destructive font-medium">{course.absent}</TableCell>
                        <TableCell className="text-center text-yellow-600 font-medium">{course.late}</TableCell>
                        <TableCell className="text-center">
                          <div className="flex items-center gap-2">
                            <Progress value={rate} className="w-16 h-2" />
                            <span className="font-medium">{rate}%</span>
                          </div>
                        </TableCell>
                        <TableCell>
                          {isWarning ? (
                            <Badge className="bg-destructive/10 text-destructive">
                              <AlertTriangle className="h-3 w-3 mr-1" />
                              Cảnh báo
                            </Badge>
                          ) : (
                            <Badge className="bg-green-100 text-green-700">Tốt</Badge>
                          )}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        {/* Per-session detail for selected course */}
        {!loading && selectedCourse !== 'all' && selectedDetail && (
          <Card>
            <CardHeader>
              <CardTitle>Chi tiết từng buổi học — {selectedDetail.courseName}</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2">
                {selectedDetail.sessions.map((session, index) => {
                  const Icon = statusIcons[session.status as keyof typeof statusIcons] ?? CheckSquare;
                  return (
                    <div
                      key={index}
                      className={`w-20 h-20 rounded-lg flex flex-col items-center justify-center gap-1 ${
                        session.status === 'present'
                          ? 'bg-green-100'
                          : session.status === 'absent'
                            ? 'bg-destructive/10'
                            : 'bg-yellow-100'
                      }`}
                    >
                      <span className="text-xs font-medium">Buổi {session.session_number || index + 1}</span>
                      <span className="text-xs text-muted-foreground">
                        {new Date(session.session_date).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' })}
                      </span>
                      <Icon
                        className={`h-4 w-4 ${
                          session.status === 'present'
                            ? 'text-green-600'
                            : session.status === 'absent'
                              ? 'text-destructive'
                              : 'text-yellow-600'
                        }`}
                      />
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </AppLayout>
  );
}
