import { useEffect, useState } from "react";
import { AppLayout } from "@/components/layout/AppLayout";
import { getStaffStats, StaffStats } from "@/services/analytics.service";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import { BarChart3, GraduationCap, Users, BookOpen, Building2, CalendarDays } from 'lucide-react';

const STATUS_COLORS = {
  normal: "#22c55e",
  warning: "#facc15",
  probation: "#f97316",
  suspended: "#ef4444",
};

const STATUS_LABELS: Record<string, string> = {
  normal: "Bình thường",
  warning: "Cảnh báo",
  probation: "Học thử",
  suspended: "Đình chỉ",
};

const GRADE_ORDER = ["A+", "A", "B+", "B", "C+", "C", "D+", "D", "F"];
const GRADE_COLORS: Record<string, string> = {
  "A+": "#10b981", A: "#22c55e", "B+": "#84cc16", B: "#a3e635",
  "C+": "#facc15", C: "#fb923c", "D+": "#f87171", D: "#ef4444", F: "#991b1b",
};

function StatCard({
  label,
  value,
  icon,
  color = "blue",
}: {
  label: string;
  value: string | number;
  icon: typeof BarChart3;
  color?: string;
}) {
  const colors: Record<string, string> = {
    blue: "bg-blue-50 border-blue-200 text-blue-700",
    green: "bg-green-50 border-green-200 text-green-700",
    amber: "bg-amber-50 border-amber-200 text-amber-700",
    purple: "bg-purple-50 border-purple-200 text-purple-700",
    indigo: "bg-indigo-50 border-indigo-200 text-indigo-700",
    pink: "bg-pink-50 border-pink-200 text-pink-700",
  };
  const Icon = icon;
  return (
    <div className={`rounded-xl border p-5 ${colors[color] || colors.blue}`}>
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium opacity-70">{label}</p>
        <Icon className="h-6 w-6" />
      </div>
      <p className="text-3xl font-bold mt-2">{value}</p>
    </div>
  );
}

export default function StaffStatistics() {
  const [stats, setStats] = useState<StaffStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getStaffStats()
      .then(setStats)
      .catch((e) => setError(e?.response?.data?.detail || "Không tải được dữ liệu"))
      .finally(() => setLoading(false));
  }, []);

  if (loading)
    return (
      <AppLayout title="Thống kê toàn trường">
        <div className="flex items-center justify-center h-64 text-gray-500">
          Đang tải thống kê toàn trường...
        </div>
      </AppLayout>
    );
  if (error)
    return <AppLayout title="Thống kê toàn trường"><div className="p-6 text-red-600 bg-red-50 rounded-xl">{error}</div></AppLayout>;
  if (!stats) return null;

  // Academic status pie
  const statusPie = Object.entries(stats.academic_status)
    .filter(([, v]) => v > 0)
    .map(([k, v]) => ({
      name: STATUS_LABELS[k] || k,
      value: v,
      fill: STATUS_COLORS[k as keyof typeof STATUS_COLORS] || "#94a3b8",
    }));

  // Grade distribution bar
  const gradeBar = GRADE_ORDER.filter((g) => stats.grade_distribution[g] > 0).map((g) => ({
    name: g,
    count: stats.grade_distribution[g],
    fill: GRADE_COLORS[g],
  }));

  // Major bar (top 10)
  const majorBar = stats.by_major.slice(0, 10).map((m) => ({
    name: m.major_name.length > 15 ? m.major_name.substring(0, 14) + "…" : m.major_name,
    fullName: m.major_name,
    count: m.student_count,
    gpa: m.avg_gpa ?? 0,
  }));

  // Cohort bar
  const cohortBar = stats.by_cohort.slice(0, 12).map((c) => ({
    name: c.cohort_name,
    count: c.student_count,
  }));

  const fin = stats.finance_summary;

  return (
    <AppLayout title="Thống kê toàn trường">
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 inline-flex items-center gap-2"><BarChart3 className="h-6 w-6" /> Thống kê toàn trường</h1>
        <p className="text-gray-500 text-sm mt-0.5">Tổng quan dữ liệu sinh viên, giảng viên và học vụ</p>
      </div>

      {/* Totals */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard label="Sinh viên" value={stats.totals.students} icon={GraduationCap} color="blue" />
        <StatCard label="Giảng viên" value={stats.totals.lecturers} icon={Users} color="indigo" />
        <StatCard label="Môn học" value={stats.totals.courses} icon={BookOpen} color="purple" />
        <StatCard label="Lớp học phần" value={stats.totals.sections} icon={Building2} color="amber" />
        <StatCard label="Học kỳ đang mở" value={stats.totals.active_terms} icon={CalendarDays} color="green" />
      </div>

      {/* Academic warning + GPA */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-5">
          <p className="text-sm text-amber-600 font-medium">SV cảnh báo học vụ</p>
          <p className="text-4xl font-bold text-amber-700 mt-1">
            {stats.academic_status.warning}
          </p>
        </div>
        <div className="bg-orange-50 border border-orange-200 rounded-xl p-5">
          <p className="text-sm text-orange-600 font-medium">SV học thử</p>
          <p className="text-4xl font-bold text-orange-700 mt-1">
            {stats.academic_status.probation}
          </p>
        </div>
        <div className="bg-red-50 border border-red-200 rounded-xl p-5">
          <p className="text-sm text-red-600 font-medium">SV đình chỉ</p>
          <p className="text-4xl font-bold text-red-700 mt-1">
            {stats.academic_status.suspended}
          </p>
        </div>
      </div>

      {/* GPA + fill rate */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-white border rounded-xl p-5 shadow-sm flex flex-col items-center justify-center">
          <p className="text-sm text-gray-500">GPA trung bình toàn trường</p>
          <p className="text-5xl font-bold text-blue-700 mt-2">
            {stats.avg_gpa != null ? stats.avg_gpa.toFixed(2) : "—"}
          </p>
          <p className="text-xs text-gray-400 mt-1">Thang điểm 10</p>
        </div>
        <div className="bg-white border rounded-xl p-5 shadow-sm flex flex-col items-center justify-center">
          <p className="text-sm text-gray-500">SV GPA dưới 2.0</p>
          <p className="text-5xl font-bold text-orange-600 mt-2">{stats.gpa_below_2}</p>
          <p className="text-xs text-gray-400 mt-1">Có nguy cơ cảnh báo</p>
        </div>
        <div className="bg-white border rounded-xl p-5 shadow-sm flex flex-col items-center justify-center">
          <p className="text-sm text-gray-500">Tỉ lệ lấp đầy lớp học phần</p>
          <p className="text-5xl font-bold text-green-700 mt-2">
            {stats.section_fill_rate != null ? `${stats.section_fill_rate}%` : "—"}
          </p>
          <p className="text-xs text-gray-400 mt-1">Sĩ số / Tối đa</p>
        </div>
      </div>

      {/* Charts row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Status pie */}
        <div className="bg-white border rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Trạng thái học tập toàn trường</h2>
          {statusPie.length > 0 ? (
            <ResponsiveContainer width="100%" height={230}>
              <PieChart>
                <Pie
                  data={statusPie}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={85}
                  label={({ name, percent }) =>
                    `${name}: ${(percent * 100).toFixed(0)}%`
                  }
                >
                  {statusPie.map((d, i) => (
                    <Cell key={i} fill={d.fill} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-400 text-center py-8">Chưa có dữ liệu</p>
          )}
        </div>

        {/* Grade dist */}
        <div className="bg-white border rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Phân bố điểm chữ toàn trường</h2>
          {gradeBar.length > 0 ? (
            <ResponsiveContainer width="100%" height={230}>
              <BarChart data={gradeBar} margin={{ left: -20 }}>
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" name="Số lượng" radius={[4, 4, 0, 0]}>
                  {gradeBar.map((d, i) => (
                    <Cell key={i} fill={d.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-400 text-center py-8">Chưa có dữ liệu</p>
          )}
        </div>
      </div>

      {/* By major */}
      {majorBar.length > 0 && (
        <div className="bg-white border rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Sinh viên theo ngành (top 10)</h2>
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={majorBar} margin={{ left: -10 }}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
              <Tooltip
                formatter={(val, name, props) => [val, name]}
                labelFormatter={(label: string, payload: any[]) =>
                  payload?.[0]?.payload?.fullName || label
                }
              />
              <Bar dataKey="count" name="Sinh viên" fill="#818cf8" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* By cohort */}
      {cohortBar.length > 0 && (
        <div className="bg-white border rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Sinh viên theo khoá học</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={cohortBar} margin={{ left: -10 }}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="count" name="Sinh viên" fill="#34d399" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Finance summary */}
      {fin && fin.total_fee != null && (
        <div className="bg-white border rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Tóm tắt học phí</h2>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-blue-50 rounded-xl p-4 text-center">
              <p className="text-xs text-blue-500">Tổng học phí</p>
              <p className="text-xl font-bold text-blue-700 mt-1">
                {(fin.total_fee! / 1_000_000).toFixed(1)}M
              </p>
            </div>
            <div className="bg-green-50 rounded-xl p-4 text-center">
              <p className="text-xs text-green-500">Đã thu</p>
              <p className="text-xl font-bold text-green-700 mt-1">
                {(fin.paid_amount! / 1_000_000).toFixed(1)}M
              </p>
            </div>
            <div className="bg-red-50 rounded-xl p-4 text-center">
              <p className="text-xs text-red-500">Còn nợ</p>
              <p className="text-xl font-bold text-red-700 mt-1">
                {(fin.total_debt! / 1_000_000).toFixed(1)}M
              </p>
            </div>
            <div className="bg-purple-50 rounded-xl p-4 text-center">
              <p className="text-xs text-purple-500">Tỉ lệ thu</p>
              <p className="text-xl font-bold text-purple-700 mt-1">
                {fin.paid_rate?.toFixed(1)}%
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
    </AppLayout>
  );
}
