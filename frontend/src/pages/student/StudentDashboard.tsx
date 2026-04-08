import { AppLayout } from '@/components/layout/AppLayout';
import { StatCard } from '@/components/ui/stat-card';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { 
  GraduationCap, 
  CreditCard, 
  BookOpen, 
  TrendingUp,
  Bell,
  Calendar,
  Clock,
  ChevronRight,
  Bot,
  Loader2,
  Trophy,
  AlertTriangle,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useEffect, useState } from 'react';
import {
  studentService,
  StudentDashboard as DashboardData,
  TimetableItem,
  ExamScheduleItem,
  notificationService,
  GlobalNotification,
} from '@/services';
import { useNavigate } from 'react-router-dom';

export default function StudentDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [timetable, setTimetable] = useState<TimetableItem[]>([]);
  const [notifications, setNotifications] = useState<GlobalNotification[]>([]);
  const [examSchedule, setExamSchedule] = useState<ExamScheduleItem[]>([]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [dashboardData, timetableData, notificationsData, examData] = await Promise.all([
          studentService.getDashboard(),
          studentService.getTimetable(),
          notificationService.getNotifications(),
          studentService.getExamSchedule(),
        ]);
        setDashboard(dashboardData);
        setTimetable(timetableData);
        setNotifications(notificationsData.slice(0, 5));
        setExamSchedule(examData);
      } catch (error) {
        console.error('Error fetching dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const getDayName = (dayOfWeek: number) => {
    const days = ['CN', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7'];
    return days[dayOfWeek] || '';
  };

  const getPeriodTime = (start: number, end: number) => {
    const periodTimes: Record<number, string> = {
      1: '07:00', 2: '07:50', 3: '08:40', 4: '09:35', 5: '10:25',
      6: '11:15', 7: '12:30', 8: '13:20', 9: '14:10', 10: '15:05',
      11: '15:55', 12: '16:45', 13: '17:35', 14: '18:25', 15: '19:15',
    };
    return `${periodTimes[start] || ''} - ${periodTimes[end + 1] || ''}`;
  };

  const todayDayOfWeek = new Date().getDay();
  const todayClasses = timetable.filter(item => item.day_of_week === todayDayOfWeek);

  // Countdown: tìm kỳ thi gần nhất trong tương lai
  const nextExam = examSchedule
    .filter(e => e.exam_date)
    .map(e => ({ ...e, dateObj: new Date(e.exam_date!) }))
    .filter(e => e.dateObj >= new Date())
    .sort((a, b) => a.dateObj.getTime() - b.dateObj.getTime())[0];
  const daysToExam = nextExam
    ? Math.ceil((nextExam.dateObj.getTime() - Date.now()) / (1000 * 60 * 60 * 24))
    : null;

  const formatTimeAgo = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    
    if (diffHours < 1) return 'Vừa xong';
    if (diffHours < 24) return `${diffHours} giờ trước`;
    return `${diffDays} ngày trước`;
  };

  if (loading) {
    return (
      <AppLayout title="Dashboard">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Dashboard">
      <div className="space-y-6">
        {/* Welcome section */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-indigo-600 via-blue-600 to-indigo-800 p-8 text-white shadow-xl flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="relative z-10 space-y-2">
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl text-white">
              Xin chào, <span className="text-blue-200">{dashboard?.full_name || user?.name || 'Sinh viên'}</span>!
            </h1>
            <p className="text-blue-100 text-lg font-medium opacity-90">
              MSSV: {dashboard?.student_code || user?.username} • {dashboard?.current_term || 'Kỳ học hiện tại'} • {dashboard?.major || 'CNTT'}
            </p>
          </div>
          <div className="relative z-10">
            <Button size="lg" className="bg-white text-indigo-700 hover:bg-blue-50 hover:text-indigo-800 font-semibold shadow-md transition-all hover:scale-105" onClick={() => navigate('/student/ai-advisor')}>
              <Bot className="mr-2 h-5 w-5" />
              Chat với AI Cố vấn
            </Button>
          </div>
          
          {/* Abstract background shapes */}
          <div className="absolute -left-10 -top-24 h-64 w-64 rounded-full bg-white/10 blur-3xl mix-blend-overlay" />
          <div className="absolute -bottom-24 right-10 h-64 w-64 rounded-full bg-blue-300/20 blur-3xl mix-blend-overlay" />
        </div>

        {/* Stats */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="GPA Tích lũy"
            value={dashboard?.gpa_4?.toFixed(2) || '0.00'}
            icon={GraduationCap}
            iconColor="text-indigo-600"
            description={`Thang 10: ${dashboard?.gpa_10?.toFixed(2) || '0.00'}`}
          />
          <StatCard
            title="Tín chỉ tích lũy"
            value={`${dashboard?.total_credits_earned || 0}/${dashboard?.total_credits_required || 0}`}
            icon={BookOpen}
            iconColor="text-emerald-600"
            description={`Còn ${(dashboard?.total_credits_required || 0) - (dashboard?.total_credits_earned || 0)} tín chỉ`}
          />
          <StatCard
            title="Học phí còn nợ"
            value={`${((dashboard?.pending_tuition || 0) / 1000000).toFixed(1)}M`}
            icon={CreditCard}
            iconColor="text-rose-600"
            description={dashboard?.current_term || ''}
          />
          <StatCard
            title="Trạng thái"
            value={dashboard?.academic_status === 'normal' ? 'Bình thường' : dashboard?.academic_status || 'N/A'}
            icon={TrendingUp}
            iconColor="text-blue-600"
            description={`${dashboard?.enrolled_courses || 0} môn đang học`}
          />
        </div>

        {/* Countdown kỳ thi */}
        {nextExam && daysToExam !== null && (
          <div className={`rounded-lg border p-4 flex items-center gap-4 ${daysToExam <= 3 ? 'bg-red-50 border-red-200 dark:bg-red-950/30 dark:border-red-800' : daysToExam <= 7 ? 'bg-orange-50 border-orange-200 dark:bg-orange-950/30 dark:border-orange-800' : 'bg-blue-50 border-blue-200 dark:bg-blue-950/30 dark:border-blue-800'}`}>
            <div className={`rounded-full p-3 ${daysToExam <= 3 ? 'bg-red-100 dark:bg-red-900' : daysToExam <= 7 ? 'bg-orange-100 dark:bg-orange-900' : 'bg-blue-100 dark:bg-blue-900'}`}>
              <Clock className={`h-6 w-6 ${daysToExam <= 3 ? 'text-red-600' : daysToExam <= 7 ? 'text-orange-600' : 'text-blue-600'}`} />
            </div>
            <div className="flex-1">
              <p className="font-semibold inline-flex items-center gap-1.5">
                {daysToExam === 0 ? (
                  <><AlertTriangle className="h-4 w-4 text-red-600" /> Hôm nay có kỳ thi!</>
                ) : (
                  <><Calendar className="h-4 w-4" /> {daysToExam} ngày nữa thi</>
                )}
              </p>
              <p className="text-sm text-muted-foreground">
                <span className="font-medium">{nextExam.course_name}</span>
                {nextExam.exam_type === 'final' ? ' (Cuối kỳ)' : ' (Giữa kỳ)'}
                {nextExam.exam_date && ` — ${new Date(nextExam.exam_date).toLocaleDateString('vi-VN')}`}
                {nextExam.exam_room && ` — Phòng ${nextExam.exam_room}`}
              </p>
            </div>
            <Badge variant="outline" className="shrink-0">
              {nextExam.exam_type === 'final' ? 'Cuối kỳ' : 'Giữa kỳ'}
            </Badge>
          </div>
        )}

        {/* Main content grid */}
        <div className="grid gap-6 lg:grid-cols-3 xl:grid-cols-3">
          {/* Học tập Overview */}
          <Card className="lg:col-span-2 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="border-b bg-muted/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg">
                <Trophy className="h-5 w-5 text-amber-500" />
                Tổng quan học tập
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-6">
              <div className="grid gap-6 md:grid-cols-2">
                <div className="flex flex-col justify-center space-y-4 rounded-xl border bg-gradient-to-br from-indigo-50 to-blue-50 dark:from-indigo-950/20 dark:to-blue-950/20 p-6">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-medium text-indigo-900/70 dark:text-indigo-200">GPA Tích lũy (Hệ 4)</p>
                    <GraduationCap className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
                  </div>
                  <p className="text-5xl font-extrabold text-indigo-700 dark:text-indigo-300 tracking-tight">
                    {dashboard?.gpa_4?.toFixed(2) || '0.00'}
                  </p>
                </div>
                
                <div className="flex flex-col justify-center space-y-4 rounded-xl border bg-gradient-to-br from-emerald-50 to-teal-50 dark:from-emerald-950/20 dark:to-teal-950/20 p-6">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-medium text-emerald-900/70 dark:text-emerald-200">Điểm TB (Hệ 10)</p>
                    <TrendingUp className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
                  </div>
                  <p className="text-5xl font-extrabold text-emerald-700 dark:text-emerald-300 tracking-tight">
                    {dashboard?.gpa_10?.toFixed(2) || '0.00'}
                  </p>
                </div>
              </div>
              
              <div className="mt-8 space-y-5">
                <div className="space-y-3">
                  <div className="flex justify-between text-sm font-semibold text-muted-foreground items-center">
                    <span className="flex items-center gap-2"><BookOpen className="h-4 w-4" /> Tiến độ tín chỉ</span>
                    <span className="bg-primary/10 text-primary px-3 py-1 rounded-full text-xs">
                      {Math.round(dashboard?.total_credits_required ? ((dashboard?.total_credits_earned || 0) / dashboard.total_credits_required * 100) : 0)}%
                    </span>
                  </div>
                  <Progress value={dashboard?.total_credits_required ? ((dashboard?.total_credits_earned || 0) / dashboard.total_credits_required * 100) : 0} className="h-3 shadow-inner" />
                  <div className="flex justify-between text-xs text-muted-foreground">
                    <span>Đã học: <span className="text-foreground font-medium">{dashboard?.total_credits_earned || 0}</span></span>
                    <span>Yêu cầu: <span className="text-foreground font-medium">{dashboard?.total_credits_required || 0}</span></span>
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4 pt-4 border-t">
                  <div className="p-4 rounded-xl bg-muted/40 flex items-center gap-3">
                    <div className="rounded-full bg-primary/10 p-2 text-primary">
                      <Calendar className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground mb-0.5">Học kỳ hiện tại</p>
                      <p className="font-semibold text-sm">{dashboard?.current_term || 'Chưa rõ'}</p>
                    </div>
                  </div>
                  <div className="p-4 rounded-xl bg-muted/40 flex items-center gap-3">
                    <div className="rounded-full bg-primary/10 p-2 text-primary">
                      <BookOpen className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground mb-0.5">Số môn đang học</p>
                      <p className="font-semibold text-sm">{dashboard?.enrolled_courses || 0} môn</p>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Credit Progress */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BookOpen className="h-5 w-5 text-primary" />
                Tiến độ học tập
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Tín chỉ đại cương</span>
                  <span className="font-medium">32/35</span>
                </div>
                <Progress value={91} className="h-2" />
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Tín chỉ cơ sở ngành</span>
                  <span className="font-medium">28/30</span>
                </div>
                <Progress value={93} className="h-2" />
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Tín chỉ chuyên ngành</span>
                  <span className="font-medium">30/60</span>
                </div>
                <Progress value={50} className="h-2" />
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Tín chỉ tự chọn</span>
                  <span className="font-medium">8/25</span>
                </div>
                <Progress value={32} className="h-2" />
              </div>
            </CardContent>
          </Card>

          {/* Ranking Card */}
          <Card className="bg-gradient-to-br from-purple-50 to-pink-50 border-purple-200 hover:shadow-lg transition-shadow cursor-pointer" onClick={() => navigate('/student/ranking')}>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-purple-700">
                <Trophy className="h-5 w-5" />
                Bảng Xếp Hạng
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="text-center p-6 bg-white/80 rounded-lg">
                <div className="flex justify-center gap-2 mb-4">
                  <div className="w-10 h-10 bg-gradient-to-br from-yellow-400 to-yellow-500 rounded-full flex items-center justify-center text-white font-bold shadow-lg">
                    1
                  </div>
                  <div className="w-10 h-10 bg-gradient-to-br from-gray-300 to-gray-400 rounded-full flex items-center justify-center text-white font-bold shadow-md">
                    2
                  </div>
                  <div className="w-10 h-10 bg-gradient-to-br from-orange-400 to-orange-500 rounded-full flex items-center justify-center text-white font-bold shadow-md">
                    3
                  </div>
                </div>
                <p className="text-sm font-medium text-purple-900">Xem bảng xếp hạng sinh viên</p>
                <p className="text-xs text-purple-600 mt-1">Theo GPA học kỳ</p>
              </div>
              <Button className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700" onClick={(e) => { e.stopPropagation(); navigate('/student/ranking'); }}>
                Xem Bảng Xếp Hạng
                <ChevronRight className="ml-2 h-4 w-4" />
              </Button>
            </CardContent>
          </Card>

          {/* Today's Schedule */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-5 w-5 text-primary" />
                Lịch học hôm nay
              </CardTitle>
              <Button variant="ghost" size="sm" onClick={() => navigate('/student/timetable')}>
                Xem tất cả
                <ChevronRight className="ml-1 h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {todayClasses.length === 0 ? (
                  <p className="text-center text-muted-foreground py-4">Hôm nay không có lịch học</p>
                ) : (
                  todayClasses.map((cls, index) => (
                    <div key={index} className="flex items-start gap-3 pb-3 border-b last:border-0 last:pb-0">
                      <div className="rounded-lg bg-primary/10 p-2">
                        <Clock className="h-4 w-4 text-primary" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium truncate">{cls.course_name}</p>
                        <p className="text-sm text-muted-foreground">Tiết {cls.start_period}-{cls.end_period}</p>
                      </div>
                      <div className="text-right">
                        <Badge variant="secondary">{cls.course_code}</Badge>
                        <p className="text-sm text-muted-foreground mt-1">{cls.room || 'N/A'}</p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>

          {/* Notifications */}
          <Card className="lg:col-span-2">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <Bell className="h-5 w-5 text-primary" />
                Thông báo mới
              </CardTitle>
              <Button variant="ghost" size="sm" onClick={() => navigate('/student/notifications')}>
                Xem tất cả
                <ChevronRight className="ml-1 h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {notifications.length === 0 ? (
                  <p className="text-center text-muted-foreground py-4">Không có thông báo mới</p>
                ) : (
                  notifications.map((notification) => (
                    <div key={notification.id} className="flex items-start gap-3 pb-3 border-b last:border-0 last:pb-0">
                      <div className={`rounded-full p-2 ${
                        notification.notification_type === 'warning' ? 'bg-destructive/10' :
                        notification.notification_type === 'grade' ? 'bg-green-100' : 'bg-primary/10'
                      }`}>
                        <Bell className={`h-4 w-4 ${
                          notification.notification_type === 'warning' ? 'text-destructive' :
                          notification.notification_type === 'grade' ? 'text-green-600' : 'text-primary'
                        }`} />
                      </div>
                      <div className="flex-1">
                        <p className="font-medium">{notification.title}</p>
                        <p className="text-sm text-muted-foreground">{formatTimeAgo(notification.created_at)}</p>
                      </div>
                      <Button variant="ghost" size="sm">
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}
