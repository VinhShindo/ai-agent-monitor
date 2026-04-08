import { AppLayout } from '@/components/layout/AppLayout';
import { StatCard } from '@/components/ui/stat-card';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { 
  Users, 
  BookOpen, 
  ClipboardCheck, 
  Bell,
  Calendar,
  ChevronRight,
  Bot,
  FileText,
  Loader2,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useState, useEffect } from 'react';
import { lecturerService, LecturerDashboard as DashboardData, CourseSection, LecturerNotification } from '@/services';
import { useNavigate } from 'react-router-dom';

export default function LecturerDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [sections, setSections] = useState<CourseSection[]>([]);
  const [notifications, setNotifications] = useState<LecturerNotification[]>([]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [dashboardData, sectionsData, notificationsData] = await Promise.all([
          lecturerService.getDashboard(),
          lecturerService.getSections(),
          lecturerService.getNotifications(),
        ]);
        setDashboard(dashboardData);
        setSections(sectionsData.slice(0, 3));
        setNotifications(notificationsData.slice(0, 3));
      } catch (error) {
        console.error('Error fetching lecturer dashboard:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <AppLayout title="Dashboard Giảng viên">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Dashboard Giảng viên">
      <div className="space-y-6">
        {/* Welcome section */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-cyan-600 via-sky-600 to-blue-800 p-8 text-white shadow-xl flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="relative z-10 space-y-2">
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl text-white">
              Xin chào, <span className="text-cyan-200">{user?.name || 'Giảng viên'}</span>!
            </h1>
            <p className="text-cyan-100 text-lg font-medium opacity-90">
              Mã GV: {user?.employeeId || 'Chưa rõ'} • Khoa {user?.department || 'Công nghệ thông tin'}
            </p>
          </div>
          <div className="relative z-10">
            <Button size="lg" className="bg-white text-cyan-700 hover:bg-cyan-50 hover:text-cyan-800 font-semibold shadow-md transition-all hover:scale-105">
              <Bot className="mr-2 h-5 w-5" />
              AI Trợ giảng
            </Button>
          </div>
          
          {/* Abstract background shapes */}
          <div className="absolute -left-10 -top-24 h-64 w-64 rounded-full bg-white/10 blur-3xl mix-blend-overlay" />
          <div className="absolute -bottom-24 right-10 h-64 w-64 rounded-full bg-cyan-300/20 blur-3xl mix-blend-overlay" />
        </div>

        {/* Stats */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="Lớp học phần"
            value={String(dashboard?.total_sections || 0)}
            icon={BookOpen}
            iconColor="text-indigo-600"
            description="Học kỳ hiện tại"
          />
          <StatCard
            title="Tổng sinh viên"
            value={String(dashboard?.total_students || 0)}
            icon={Users}
            iconColor="text-emerald-600"
            description="Đang giảng dạy"
          />
          <StatCard
            title="Điểm danh chờ"
            value={String(dashboard?.pending_attendance || 0)}
            icon={ClipboardCheck}
            iconColor="text-amber-600"
            description="Cần điểm danh"
          />
          <StatCard
            title="Điểm chờ nhập"
            value={String(dashboard?.pending_grades || 0)}
            icon={Bell}
            iconColor="text-rose-600"
            description="Cần nhập điểm"
          />
        </div>

        {/* Main content grid */}
        <div className="grid gap-6 lg:grid-cols-3 xl:grid-cols-3">
          {/* Teaching sections */}
          <Card className="lg:col-span-2 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between border-b bg-muted/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg">
                <BookOpen className="h-5 w-5 text-cyan-600" />
                Lớp học phần đang dạy
              </CardTitle>
              <Button variant="ghost" size="sm" onClick={() => navigate('/lecturer/sections')} className="text-cyan-600 hover:text-cyan-700">
                Xem tất cả
                <ChevronRight className="ml-1 h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent className="pt-6">
              <div className="space-y-4">
                {sections.length === 0 ? (
                  <p className="text-center text-muted-foreground py-4">Chưa có lớp học phần</p>
                ) : (
                  sections.map((section) => (
                    <div key={section.id} className="p-4 rounded-lg border bg-card">
                      <div className="flex items-start justify-between mb-3">
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-semibold">{section.course?.name || 'N/A'}</h3>
                            <Badge variant="secondary">{section.code}</Badge>
                          </div>
                          <p className="text-sm text-muted-foreground mt-1">
                            {section.current_students}/{section.max_students} sinh viên • Phòng: {section.room || 'N/A'}
                          </p>
                        </div>
                        <Button variant="outline" size="sm" onClick={() => navigate(`/lecturer/section-students?section=${section.id}`)}>
                          Chi tiết
                        </Button>
                      </div>
                      <div className="flex gap-4 text-sm text-muted-foreground">
                        <span>{section.course?.credits} tín chỉ</span>
                        <span>Trạng thái: {section.status === 'open' ? 'Đang mở' : section.status}</span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>

          {/* Notifications */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Bell className="h-5 w-5 text-primary" />
                Thông báo gần đây
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {notifications.length === 0 ? (
                  <p className="text-center text-muted-foreground py-4">Không có thông báo</p>
                ) : (
                  notifications.map((notif) => (
                    <div key={notif.id} className="flex items-start gap-3 pb-3 border-b last:border-0 last:pb-0">
                      <div className={`rounded-lg p-2 ${notif.is_read ? 'bg-muted' : 'bg-primary/10'}`}>
                        <Bell className={`h-4 w-4 ${notif.is_read ? 'text-muted-foreground' : 'text-primary'}`} />
                      </div>
                      <div className="flex-1">
                        <p className="font-medium text-sm">{notif.title}</p>
                        <p className="text-xs text-muted-foreground">{new Date(notif.created_at).toLocaleDateString('vi-VN')}</p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>

          {/* Quick actions */}
          <Card className="lg:col-span-3">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-5 w-5 text-primary" />
                Thao tác nhanh
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-4">
                <Button variant="outline" className="h-auto py-4 flex-col" onClick={() => navigate('/lecturer/sections')}>
                  <BookOpen className="h-6 w-6 mb-2" />
                  <span>Quản lý lớp học phần</span>
                </Button>
                <Button variant="outline" className="h-auto py-4 flex-col" onClick={() => navigate('/lecturer/attendance')}>
                  <ClipboardCheck className="h-6 w-6 mb-2" />
                  <span>Điểm danh</span>
                </Button>
                <Button variant="outline" className="h-auto py-4 flex-col" onClick={() => navigate('/lecturer/grades')}>
                  <FileText className="h-6 w-6 mb-2" />
                  <span>Nhập điểm</span>
                </Button>
                <Button variant="outline" className="h-auto py-4 flex-col" onClick={() => navigate('/lecturer/ai-assistant')}>
                  <Bot className="h-6 w-6 mb-2" />
                  <span>AI Trợ giảng</span>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}
