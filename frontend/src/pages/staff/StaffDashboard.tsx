import { AppLayout } from '@/components/layout/AppLayout';
import { StatCard } from '@/components/ui/stat-card';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { 
  Users, 
  BookOpen, 
  GraduationCap, 
  CreditCard,
  Bot,
  Building,
  ClipboardList,
  TrendingUp,
  Loader2,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { staffService, Major, Cohort, Term, StaffDashboard as StaffDashboardData } from '@/services';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { toast } from 'sonner';

export default function StaffDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [majors, setMajors] = useState<Major[]>([]);
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [terms, setTerms] = useState<Term[]>([]);
  const [dashboard, setDashboard] = useState<StaffDashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setError(null);
        const [majorsData, cohortsData, termsData, dashboardData] = await Promise.all([
          staffService.getMajors(),
          staffService.getCohorts(),
          staffService.getTerms(),
          staffService.getDashboard(),
        ]);
        setMajors(majorsData);
        setCohorts(cohortsData);
        setTerms(termsData);
        setDashboard(dashboardData);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải dữ liệu dashboard giáo vụ';
        console.error('Error fetching staff dashboard:', err);
        setError(message);
        toast.error(message);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [retryToken]);

  if (loading) {
    return (
      <AppLayout title="Dashboard Giáo vụ">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  if (error) {
    return (
      <AppLayout title="Dashboard Giáo vụ">
        <div className="space-y-4">
          <div className="rounded-xl border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">{error}</div>
          <Button variant="outline" onClick={() => setRetryToken(t => t + 1)}>Thử lại</Button>
        </div>
      </AppLayout>
    );
  }

  const currentTerm = dashboard?.current_term || (terms.length > 0 ? terms[0] : null);

  return (
    <AppLayout title="Dashboard Giáo vụ">
      <div className="space-y-6">
        {/* Welcome section */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-teal-600 via-emerald-600 to-teal-800 p-8 text-white shadow-xl flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="relative z-10 space-y-2">
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl text-white">
              Xin chào, <span className="text-teal-200">{user?.name || 'Giáo vụ'}</span>!
            </h1>
            <p className="text-teal-100 text-lg font-medium opacity-90">
              <Building className="inline-block mr-1.5 h-5 w-5 opacity-80" />
              Khoa: {user?.department || 'Công nghệ thông tin'} • {currentTerm?.name || 'HK1 2024-2025'}
            </p>
          </div>
          <div className="relative z-10">
            <Button size="lg" className="bg-white text-teal-700 hover:bg-teal-50 hover:text-teal-800 font-semibold shadow-md transition-all hover:scale-105">
              <Bot className="mr-2 h-5 w-5" />
              AI Phân tích dữ liệu
            </Button>
          </div>
          
          {/* Abstract background shapes */}
          <div className="absolute -left-10 -top-24 h-64 w-64 rounded-full bg-white/10 blur-3xl mix-blend-overlay" />
          <div className="absolute -bottom-24 right-10 h-64 w-64 rounded-full bg-emerald-300/20 blur-3xl mix-blend-overlay" />
        </div>

        {/* Stats */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="Tổng sinh viên"
            value={dashboard?.total_students ?? 0}
            icon={Users}
            iconColor="text-blue-600"
            trend={{ value: 5.2, isPositive: true }}
          />
          <StatCard
            title="Lớp học phần"
            value={dashboard?.total_sections ?? 0}
            icon={BookOpen}
            iconColor="text-indigo-600"
            description="HK1 2024-2025"
          />
          <StatCard
            title="Giảng viên"
            value={dashboard?.total_lecturers ?? 0}
            icon={GraduationCap}
            iconColor="text-emerald-600"
            description="Đang giảng dạy"
          />
          <StatCard
            title="Môn học"
            value={dashboard?.total_courses ?? 0}
            icon={CreditCard}
            iconColor="text-amber-600"
            description="Toàn hệ thống"
          />
        </div>

        {/* Main content grid */}
        <div className="grid gap-6 lg:grid-cols-3 xl:grid-cols-3">
          {/* Majors chart */}
          <Card className="lg:col-span-2 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="border-b bg-muted/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg">
                <TrendingUp className="h-5 w-5 text-teal-600" />
                Ngành đào tạo ({majors.length})
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-6">
              {majors.length === 0 ? (
                <p className="text-center text-muted-foreground py-8">Chưa có dữ liệu ngành</p>
              ) : (
                <div className="h-[300px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={majors.map(m => ({ name: m.code, credits: m.total_credits }))}>
                      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                      <XAxis dataKey="name" tick={{ fill: 'hsl(var(--muted-foreground))' }} />
                      <YAxis tick={{ fill: 'hsl(var(--muted-foreground))' }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: 'hsl(var(--card))',
                          borderColor: 'hsl(var(--border))',
                          borderRadius: 'var(--radius)',
                        }}
                      />
                      <Legend />
                      <Bar dataKey="credits" name="Tín chỉ" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Cohorts list */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <ClipboardList className="h-5 w-5 text-primary" />
                Khóa học ({cohorts.length})
              </CardTitle>
            </CardHeader>
            <CardContent>
              {cohorts.length === 0 ? (
                <p className="text-center text-muted-foreground py-4">Chưa có khóa học</p>
              ) : (
                <div className="space-y-4">
                  {cohorts.slice(0, 5).map((cohort) => (
                    <div key={cohort.id} className="flex items-start gap-3 pb-3 border-b last:border-0 last:pb-0">
                      <div className="rounded-lg bg-primary/10 p-2">
                        <GraduationCap className="h-4 w-4 text-primary" />
                      </div>
                      <div>
                        <p className="font-medium text-sm">{cohort.name}</p>
                        <p className="text-xs text-muted-foreground">{cohort.start_year} - {cohort.end_year}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Quick actions */}
          <Card className="lg:col-span-3">
            <CardHeader>
              <CardTitle>Truy cập nhanh</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-4">
                <Button variant="outline" className="h-auto p-4 flex flex-col items-start gap-2">
                  <BookOpen className="h-6 w-6 text-primary" />
                  <div className="text-left">
                    <p className="font-medium">Quản lý môn học</p>
                    <p className="text-xs text-muted-foreground">Thêm/sửa môn học</p>
                  </div>
                </Button>
                <Button variant="outline" className="h-auto p-4 flex flex-col items-start gap-2">
                  <ClipboardList className="h-6 w-6 text-primary" />
                  <div className="text-left">
                    <p className="font-medium">Lớp học phần</p>
                    <p className="text-xs text-muted-foreground">Mở/đóng lớp HP</p>
                  </div>
                </Button>
                <Button variant="outline" className="h-auto p-4 flex flex-col items-start gap-2">
                  <Users className="h-6 w-6 text-primary" />
                  <div className="text-left">
                    <p className="font-medium">Phân công GV</p>
                    <p className="text-xs text-muted-foreground">Gán GV cho lớp HP</p>
                  </div>
                </Button>
                <Button variant="outline" className="h-auto p-4 flex flex-col items-start gap-2">
                  <Building className="h-6 w-6 text-primary" />
                  <div className="text-left">
                    <p className="font-medium">Báo cáo</p>
                    <p className="text-xs text-muted-foreground">Xuất báo cáo thống kê</p>
                  </div>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}
