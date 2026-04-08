import { AppLayout } from '@/components/layout/AppLayout';
import { StatCard } from '@/components/ui/stat-card';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { 
  Users, 
  AlertTriangle, 
  TrendingUp, 
  MessageCircle,
  ChevronRight,
  Bot,
  GraduationCap,
  CreditCard,
  Loader2,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { advisorService, AdvisorDashboard as DashboardData, ClassAdmin, AdvisingSession } from '@/services';

export default function AdvisorDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [classes, setClasses] = useState<ClassAdmin[]>([]);
  const [sessions, setSessions] = useState<AdvisingSession[]>([]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [dashboardData, classesData] = await Promise.all([
          advisorService.getDashboard(),
          advisorService.getClasses(),
        ]);
        setDashboard(dashboardData);
        setClasses(classesData);
      } catch (error) {
        console.error('Error fetching advisor dashboard:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <AppLayout title="Dashboard Cố vấn học tập">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Dashboard Cố vấn học tập">
      <div className="space-y-6">
        {/* Welcome section */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-violet-600 via-purple-600 to-fuchsia-800 p-8 text-white shadow-xl flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="relative z-10 space-y-2">
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl text-white">
              Xin chào, <span className="text-purple-200">{dashboard?.full_name || user?.name || 'Cố vấn học tập'}</span>!
            </h1>
            <p className="text-purple-100 text-lg font-medium opacity-90">
              Vai trò: Cố vấn học tập • Quản lý: {classes.length > 0 ? classes.map(c => c.name).join(', ') : 'Chưa có lớp'}
            </p>
          </div>
          <div className="relative z-10">
            <Button size="lg" className="bg-white text-purple-700 hover:bg-purple-50 hover:text-purple-800 font-semibold shadow-md transition-all hover:scale-105" onClick={() => navigate('/advisor/ai-support')}>
              <Bot className="mr-2 h-5 w-5" />
              AI Phân tích SV nguy cơ
            </Button>
          </div>
          
          {/* Abstract background shapes */}
          <div className="absolute -left-10 -top-24 h-64 w-64 rounded-full bg-white/10 blur-3xl mix-blend-overlay" />
          <div className="absolute -bottom-24 right-10 h-64 w-64 rounded-full bg-purple-300/20 blur-3xl mix-blend-overlay" />
        </div>

        {/* Stats */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="Lớp quản lý"
            value={String(dashboard?.total_classes || 0)}
            icon={Users}
            iconColor="text-indigo-600"
            description="Lớp hành chính"
          />
          <StatCard
            title="Sinh viên"
            value={String(dashboard?.total_students || 0)}
            icon={GraduationCap}
            iconColor="text-emerald-600"
            description="Tổng sinh viên"
          />
          <StatCard
            title="SV cần lưu ý"
            value={String(dashboard?.warning_students || 0)}
            icon={AlertTriangle}
            iconColor="text-rose-600"
            description="GPA thấp hoặc cảnh báo"
          />
          <StatCard
            title="Tư vấn chờ xử lý"
            value={String(dashboard?.pending_sessions || 0)}
            icon={MessageCircle}
            iconColor="text-amber-600"
            description="Phiên tư vấn"
          />
        </div>

        {/* Main content grid */}
        <div className="grid gap-6 lg:grid-cols-3 xl:grid-cols-3">
          {/* Classes list */}
          <Card className="lg:col-span-2 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between border-b bg-muted/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg">
                <GraduationCap className="h-5 w-5 text-purple-600" />
                Lớp hành chính quản lý
              </CardTitle>
              <Button variant="ghost" size="sm" onClick={() => navigate('/advisor/classes')} className="text-purple-600 hover:text-purple-700">
                Xem tất cả
                <ChevronRight className="ml-1 h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent className="pt-6">
              {classes.length === 0 ? (
                <p className="text-center text-muted-foreground py-4">Chưa có lớp quản lý</p>
              ) : (
                <div className="space-y-4">
                  {classes.map((cls) => (
                    <div key={cls.id} className="p-4 rounded-lg border bg-card">
                      <div className="flex items-start justify-between">
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-semibold">{cls.name}</h3>
                            <Badge variant="secondary">{cls.code}</Badge>
                          </div>
                        </div>
                        <Button variant="outline" size="sm" onClick={() => navigate(`/advisor/classes/${cls.id}/students`)}>
                          Xem sinh viên
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Quick actions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-primary" />
                Thao tác nhanh
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Button variant="outline" className="w-full justify-start" onClick={() => navigate('/advisor/students')}>
                <Users className="h-4 w-4 mr-2" />
                Danh sách sinh viên
              </Button>
              <Button variant="outline" className="w-full justify-start" onClick={() => navigate('/advisor/advising-history')}>
                <MessageCircle className="h-4 w-4 mr-2" />
                Lịch sử tư vấn
              </Button>
              <Button variant="outline" className="w-full justify-start" onClick={() => navigate('/advisor/ai-support')}>
                <Bot className="h-4 w-4 mr-2" />
                AI Phân tích nguy cơ
              </Button>
              <Button variant="outline" className="w-full justify-start" onClick={() => navigate('/advisor/notifications')}>
                <AlertTriangle className="h-4 w-4 mr-2" />
                Gửi thông báo
              </Button>
            </CardContent>
          </Card>

          {/* Overview stats */}
          <Card className="lg:col-span-3">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-primary" />
                Tổng quan
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid gap-6 md:grid-cols-3">
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Tổng sinh viên</span>
                    <span className="font-medium">{dashboard?.total_students || 0}</span>
                  </div>
                  <Progress value={100} className="h-2" />
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>SV cần lưu ý</span>
                    <span className="font-medium text-destructive">{dashboard?.warning_students || 0}</span>
                  </div>
                  <Progress 
                    value={dashboard?.total_students ? ((dashboard?.warning_students || 0) / dashboard.total_students) * 100 : 0} 
                    className="h-2" 
                  />
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Tư vấn chờ</span>
                    <span className="font-medium">{dashboard?.pending_sessions || 0}</span>
                  </div>
                  <Progress value={dashboard?.pending_sessions ? 50 : 0} className="h-2" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}
