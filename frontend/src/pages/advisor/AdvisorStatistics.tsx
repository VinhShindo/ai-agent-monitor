import { useEffect, useRef, useState } from "react";
import { AppLayout } from "@/components/layout/AppLayout";
import { getAdvisorStats, AdvisorStats, ClassStat } from "@/services/analytics.service";
import { exportAdvisorPDF } from "@/lib/pdfExport";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  ResponsiveContainer,
} from "recharts";
import { BarChart3, Users, AlertTriangle, ChevronUp, ChevronDown } from 'lucide-react';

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

function StatCard({
  label,
  value,
  sub,
  color = "blue",
}: {
  label: string;
  value: string | number;
  sub?: string;
  color?: string;
}) {
  const colors: Record<string, string> = {
    blue: "bg-blue-50 border-blue-200 text-blue-700",
    green: "bg-green-50 border-green-200 text-green-700",
    amber: "bg-amber-50 border-amber-200 text-amber-700",
    red: "bg-red-50 border-red-200 text-red-700",
    purple: "bg-purple-50 border-purple-200 text-purple-700",
  };
  return (
    <div className={`rounded-xl border p-5 ${colors[color] || colors.blue}`}>
      <p className="text-sm font-medium opacity-70">{label}</p>
      <p className="text-3xl font-bold mt-1">{value}</p>
      {sub && <p className="text-xs mt-1 opacity-60">{sub}</p>}
    </div>
  );
}

function ClassCard({ cls }: { cls: ClassStat }) {
  const [open, setOpen] = useState(false);
  const total = cls.student_count || 1;
  const warningPct = Math.round((cls.warning_count / total) * 100);

  return (
    <div className="border rounded-xl overflow-hidden">
      <div
        className="flex items-center justify-between px-5 py-4 cursor-pointer hover:bg-gray-50"
        onClick={() => setOpen(!open)}
      >
        <div>
          <span className="font-semibold text-gray-900">{cls.class_code}</span>
          <span className="ml-2 text-gray-500 text-sm">{cls.class_name}</span>
          <span className="ml-2 text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
            {cls.major_name}
          </span>
          <span className="ml-1 text-xs bg-blue-50 text-blue-600 px-2 py-0.5 rounded">
            {cls.cohort_name}
          </span>
        </div>
        <div className="flex items-center gap-4 text-sm">
          <span className="text-gray-600 inline-flex items-center gap-1"><Users className="h-4 w-4" /> {cls.student_count}</span>
          <span className="text-blue-700 font-medium">
            GPA: {cls.avg_gpa != null ? cls.avg_gpa.toFixed(2) : "—"}
          </span>
          {cls.warning_count > 0 && (
            <span className="text-amber-600 font-medium inline-flex items-center gap-1">
              <AlertTriangle className="h-4 w-4" /> {cls.warning_count} ({warningPct}%)
            </span>
          )}
          <span className="text-gray-400">{open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}</span>
        </div>
      </div>
      {open && (
        <div className="px-5 pb-4 border-t bg-gray-50">
          <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-3">
            {Object.entries(cls.status_breakdown).map(([k, v]) => (
              <div key={k} className="rounded-lg bg-white border p-3 text-center">
                <p className="text-xs text-gray-500">{STATUS_LABELS[k] || k}</p>
                <p
                  className="text-2xl font-bold mt-1"
                  style={{
                    color: STATUS_COLORS[k as keyof typeof STATUS_COLORS] || "#64748b",
                  }}
                >
                  {v}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function AdvisorStatistics() {
  const [stats, setStats] = useState<AdvisorStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const reportRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getAdvisorStats()
      .then(setStats)
      .catch((e) => setError(e?.response?.data?.detail || "Không tải được dữ liệu"))
      .finally(() => setLoading(false));
  }, []);

  const handleExport = async () => {
    if (!reportRef.current) return;
    setExporting(true);
    try {
      await exportAdvisorPDF(reportRef.current);
    } finally {
      setExporting(false);
    }
  };

  if (loading)
    return (
      <AppLayout title="Thống kê cố vấn học tập">
        <div className="flex items-center justify-center h-64 text-gray-500">
          Đang tải thống kê...
        </div>
      </AppLayout>
    );
  if (error)
    return <AppLayout title="Thống kê cố vấn học tập"><div className="p-6 text-red-600 bg-red-50 rounded-xl">{error}</div></AppLayout>;
  if (!stats) return null;

  const pieData = Object.entries(stats.academic_status)
    .filter(([, v]) => v > 0)
    .map(([k, v]) => ({
      name: STATUS_LABELS[k] || k,
      value: v,
      fill: STATUS_COLORS[k as keyof typeof STATUS_COLORS] || "#94a3b8",
    }));

  const gpaBarData = stats.classes.map((c) => ({
    name: c.class_code,
    gpa: c.avg_gpa ?? 0,
    warnings: c.warning_count,
  }));

  return (
    <AppLayout title="Thống kê cố vấn học tập">
    <div ref={reportRef} className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-start justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 inline-flex items-center gap-2"><BarChart3 className="h-6 w-6" /> Thống kê cố vấn học tập</h1>
          <p className="text-gray-500 text-sm mt-0.5">
            Tổng quan tình hình học tập của sinh viên thuộc các lớp quản lý
          </p>
        </div>
        <button
          onClick={handleExport}
          disabled={exporting}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 active:scale-95 transition-all shadow-sm disabled:opacity-60"
        >
          {exporting ? (
            <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeDasharray="40" strokeDashoffset="10"/></svg>
          ) : (
            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path d="M12 5v14M5 12l7 7 7-7"/></svg>
          )}
          {exporting ? 'Đang xuất...' : 'Xuất PDF'}
        </button>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Số lớp quản lý" value={stats.total_classes} color="blue" />
        <StatCard label="Tổng sinh viên" value={stats.total_students} color="purple" />
        <StatCard
          label="GPA trung bình"
          value={stats.avg_gpa != null ? stats.avg_gpa.toFixed(2) : "—"}
          color="green"
        />
        <StatCard
          label="SV cần chú ý"
          value={
            (stats.academic_status.warning || 0) +
            (stats.academic_status.probation || 0) +
            (stats.academic_status.suspended || 0)
          }
          sub="Cảnh báo + Học thử + Đình chỉ"
          color="amber"
        />
      </div>

      {/* GPA risk */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-orange-50 border border-orange-200 rounded-xl p-5">
          <p className="text-sm text-orange-600 font-medium">SV GPA dưới 2.0</p>
          <p className="text-3xl font-bold text-orange-700 mt-1">
            {stats.gpa_risk.below_2}
          </p>
          <p className="text-xs text-orange-400 mt-0.5">Có nguy cơ học cảnh báo</p>
        </div>
        <div className="bg-red-50 border border-red-200 rounded-xl p-5">
          <p className="text-sm text-red-600 font-medium">SV GPA dưới 1.0</p>
          <p className="text-3xl font-bold text-red-700 mt-1">
            {stats.gpa_risk.below_1}
          </p>
          <p className="text-xs text-red-400 mt-0.5">Nguy cơ đình chỉ học tập</p>
        </div>
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Academic status pie */}
        <div className="bg-white border rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Trạng thái học tập</h2>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ name, percent }) =>
                    `${name}: ${(percent * 100).toFixed(0)}%`
                  }
                >
                  {pieData.map((d, i) => (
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

        {/* GPA by class bar */}
        <div className="bg-white border rounded-xl p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">GPA trung bình từng lớp</h2>
          {gpaBarData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={gpaBarData} margin={{ left: -10 }}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 4]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="gpa" name="GPA TB" fill="#60a5fa" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-400 text-center py-8">Chưa có dữ liệu</p>
          )}
        </div>
      </div>

      {/* Class list */}
      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b bg-gray-50">
          <h2 className="font-semibold text-gray-800">Chi tiết từng lớp</h2>
        </div>
        <div className="p-4 space-y-3">
          {stats.classes.length === 0 ? (
            <p className="text-gray-400 text-center py-4">Chưa có lớp quản lý</p>
          ) : (
            stats.classes.map((cls) => <ClassCard key={cls.class_id} cls={cls} />)
          )}
        </div>
      </div>
    </div>
    </AppLayout>
  );
}
