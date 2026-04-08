import { useEffect, useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { StatCard } from '@/components/ui/stat-card';
import { Users, GraduationCap, TrendingUp, AlertTriangle, BookOpen, Loader2 } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { getStaffStats, StaffStats } from '@/services/analytics.service';

const PIE_COLORS = [
  'hsl(var(--primary))',
  'hsl(var(--chart-2, 220 70% 50%))',
  'hsl(var(--chart-3, 150 60% 45%))',
  'hsl(var(--chart-4, 30 80% 55%))',
  'hsl(var(--chart-5, 280 65% 60%))',
  'hsl(var(--muted-foreground))',
];

export default function StaffAnalytics() {
  const [stats, setStats] = useState<StaffStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getStaffStats()
      .then(setStats)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const atRisk = stats
    ? (stats.academic_status.warning ?? 0) +
      (stats.academic_status.probation ?? 0) +
      (stats.academic_status.suspended ?? 0)
    : 0;

  const gpaByMajor = (stats?.by_major ?? [])
    .filter((m) => m.avg_gpa !== null)
    .map((m) => ({ name: m.major_name, gpa: Number((m.avg_gpa ?? 0).toFixed(2)) }));

  const majorDist = (stats?.by_major ?? []).map((m, i) => ({
    name: m.major_name,
    value: m.student_count,
    color: PIE_COLORS[i % PIE_COLORS.length],
  }));

  const cohortDist = (stats?.by_cohort ?? []).map((c) => ({
    name: c.cohort_name,
    count: c.student_count,
  }));

  if (loading) {
    return (
      <AppLayout title="Phân tích dữ liệu" subtitle="Dashboard phân tích tổng quan đào tạo">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Phân tích dữ liệu" subtitle="Dashboard phân tích tổng quan đào tạo">
      <div className="space-y-6">
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="Tổng sinh viên"
            value={stats?.totals.students.toLocaleString() ?? '—'}
            description={`${stats?.totals.sections ?? 0} lớp học phần`}
            icon={Users}
            iconColor="text-primary"
          />
          <StatCard
            title="GPA trung bình"
            value={stats?.avg_gpa != null ? stats.avg_gpa.toFixed(2) : '—'}
            description={`${stats?.gpa_below_2 ?? 0} SV GPA < 2.0`}
            icon={GraduationCap}
            iconColor="text-primary"
          />
          <StatCard
            title="Tỷ lệ lấp đầy lớp"
            value={stats?.section_fill_rate != null ? `${stats.section_fill_rate.toFixed(1)}%` : '—'}
            description={`${stats?.totals.courses ?? 0} môn học`}
            icon={TrendingUp}
            iconColor="text-primary"
          />
          <StatCard
            title="SV cảnh báo học vụ"
            value={atRisk.toString()}
            description={`${stats?.academic_status.probation ?? 0} bị đình chỉ`}
            icon={AlertTriangle}
            iconColor="text-destructive"
          />
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {gpaByMajor.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <GraduationCap className="h-5 w-5" />
                  GPA trung bình theo ngành
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={gpaByMajor}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 4]} />
                    <Tooltip formatter={(v: number) => v.toFixed(2)} />
                    <Bar dataKey="gpa" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          )}

          {majorDist.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BookOpen className="h-5 w-5" />
                  Phân bố sinh viên theo ngành
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={majorDist}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={100}
                      paddingAngle={2}
                      dataKey="value"
                      label={({ name, value }) => `${name}: ${value}`}
                    >
                      {majorDist.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(v: number) => `${v} SV`} />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          )}

          {cohortDist.length > 0 && (
            <Card className="md:col-span-2">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5" />
                  Sinh viên theo khóa
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={cohortDist}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis />
                    <Tooltip formatter={(v: number) => `${v} SV`} />
                    <Bar dataKey="count" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
