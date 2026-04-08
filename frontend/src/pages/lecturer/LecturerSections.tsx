import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { 
  BookOpen, 
  Users, 
  Clock, 
  FileText, 
  ClipboardCheck,
  BarChart3,
  ChevronRight,
  Loader2,
} from 'lucide-react';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { lecturerService, type CourseSection } from '@/services';
import { toast } from 'sonner';

export default function LecturerSections() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [sections, setSections] = useState<CourseSection[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchSections = async () => {
      try {
        setError(null);
        const data = await lecturerService.getSections();
        setSections(data);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải lớp học phần';
        setError(message);
        setSections([]);
        toast.error(message);
      } finally {
        setLoading(false);
      }
    };
    fetchSections();
  }, []);

  const totalStudents = sections.reduce((sum, s) => sum + (s.current_students || 0), 0);

  if (loading) {
    return (
      <AppLayout title="Lớp học phần">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }
  const getDayName = (day: number | null) => {
    if (day === null) return 'N/A';
    const days = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'];
    return days[day] || 'N/A';
  };

  return (
    <AppLayout title="Lớp học phần" subtitle="Quản lý các lớp học phần đang giảng dạy">
      <div className="space-y-6">
        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <BookOpen className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{sections.length}</p>
                  <p className="text-sm text-muted-foreground">Lớp học phần</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-green-100 p-3">
                  <Users className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{totalStudents}</p>
                  <p className="text-sm text-muted-foreground">Sinh viên đang dạy</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-blue-100 p-3">
                  <ClipboardCheck className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{sections.reduce((sum, s) => sum + (s.course?.credits || 0), 0)}</p>
                  <p className="text-sm text-muted-foreground">Tổng tín chỉ</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Section cards */}
        {error ? (
          <Card>
            <CardContent className="p-8 text-center">
              <p className="text-destructive mb-3">{error}</p>
              <Button variant="outline" onClick={() => window.location.reload()}>Thử lại</Button>
            </CardContent>
          </Card>
        ) : sections.length === 0 ? (
          <Card>
            <CardContent className="p-8 text-center text-muted-foreground">
              Chưa có lớp học phần nào được phân công cho giảng viên này
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            {sections.map((section) => (
              <Card key={section.id}>
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <CardTitle>{section.course?.name || 'N/A'}</CardTitle>
                        <Badge variant="secondary">{section.code}</Badge>
                      </div>
                      <p className="text-sm text-muted-foreground mt-1">{section.course?.credits || 0} tín chỉ</p>
                    </div>
                    <Button variant="outline" size="sm" onClick={() => navigate(`/lecturer/section-students?section=${section.id}`)}>
                      Chi tiết
                      <ChevronRight className="ml-1 h-4 w-4" />
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Info grid */}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="flex items-center gap-2">
                      <Users className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm">{section.current_students}/{section.max_students} sinh viên</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Clock className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm">{getDayName(section.day_of_week)} (Tiết {section.start_period}-{section.end_period})</span>
                    </div>
                  </div>

                  {/* Room and status */}
                  <div className="flex justify-between items-center pt-2 border-t">
                    <span className="text-sm text-muted-foreground">Phòng: {section.room || 'Chưa xếp'}</span>
                    <Badge className={section.status === 'open' ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'}>
                      {section.status === 'open' ? 'Đang mở' : section.status}
                    </Badge>
                  </div>

                  {/* Quick actions */}
                  <div className="flex gap-2 pt-2">
                    <Button variant="outline" size="sm" className="flex-1" onClick={() => navigate(`/lecturer/attendance?section=${section.id}`)}>
                      <ClipboardCheck className="h-4 w-4 mr-1" />
                      Điểm danh
                    </Button>
                    <Button variant="outline" size="sm" className="flex-1" onClick={() => navigate(`/lecturer/grades?section=${section.id}`)}>
                      <BarChart3 className="h-4 w-4 mr-1" />
                      Nhập điểm
                    </Button>
                    <Button variant="outline" size="sm" className="flex-1" onClick={() => navigate('/lecturer/documents')}>
                      <FileText className="h-4 w-4 mr-1" />
                      Tài liệu
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
