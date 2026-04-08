import { useEffect, useRef, useState } from "react";
import { AppLayout } from "@/components/layout/AppLayout";
import {
  getLecturerStats,
  LecturerStats,
  SectionStat,
} from "@/services/analytics.service";
import { exportLecturerPDF } from "@/lib/pdfExport";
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
import { BarChart3, Users, ClipboardList, ChevronUp, ChevronDown, CheckCircle2 } from 'lucide-react';

const GRADE_ORDER = ["A+", "A", "B+", "B", "C+", "C", "D+", "D", "F"];
const GRADE_COLORS: Record<string, string> = {
  "A+": "#10b981",
  A: "#22c55e",
  "B+": "#84cc16",
  B: "#a3e635",
  "C+": "#facc15",
  C: "#fb923c",
  "D+": "#f87171",
  D: "#ef4444",
  F: "#991b1b",
  "Chưa có": "#94a3b8",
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

function GradeDistBar({ dist }: { dist: Record<string, number> }) {
  const data = GRADE_ORDER.filter((g) => dist[g] > 0).map((g) => ({
    name: g,
    count: dist[g],
    fill: GRADE_COLORS[g],
  }));
  if (data.length === 0)
    return <p className="text-xs text-gray-400">Chưa có dữ liệu điểm</p>;
  return (
    <ResponsiveContainer width="100%" height={80}>
      <BarChart data={data} margin={{ top: 0, right: 0, left: -30, bottom: 0 }}>
        <XAxis dataKey="name" tick={{ fontSize: 10 }} />
        <YAxis tick={{ fontSize: 10 }} allowDecimals={false} />
        <Tooltip />
        <Bar dataKey="count" radius={[3, 3, 0, 0]}>
          {data.map((d, i) => (
            <Cell key={i} fill={d.fill} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export default function LecturerStatistics() {
  const [stats, setStats] = useState<LecturerStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedTerm, setSelectedTerm] = useState<number | undefined>();
  const [expandedSection, setExpandedSection] = useState<number | null>(null);
  const [exporting, setExporting] = useState(false);
  const reportRef = useRef<HTMLDivElement>(null);

  const load = (termId?: number) => {
    setLoading(true);
    setError(null);
    getLecturerStats(termId)
      .then((data) => {
        setStats(data);
        // Default to first term if not selected
        if (!termId && data.terms_available.length > 0) {
          setSelectedTerm(data.terms_available[0].id);
        }
      })
      .catch((e) => setError(e?.response?.data?.detail || "Không tải được dữ liệu"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleTermChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const val = e.target.value ? Number(e.target.value) : undefined;
    setSelectedTerm(val);
    load(val);
  };

  const handleExport = async () => {
    if (!reportRef.current) return;
    setExporting(true);
    try {
      const term = stats?.terms_available.find(t => t.id === selectedTerm);
      await exportLecturerPDF(reportRef.current, term?.name);
    } finally {
      setExporting(false);
    }
  };

  if (loading)
    return (
      <AppLayout title="Thống kê giảng dạy">
        <div className="flex items-center justify-center h-64 text-gray-500">
          Đang tải thống kê...
        </div>
      </AppLayout>
    );
  if (error)
    return (
      <AppLayout title="Thống kê giảng dạy">
        <div className="p-6 text-red-600 bg-red-50 rounded-xl">{error}</div>
      </AppLayout>
    );
  if (!stats)
    return null;

  // Overall grade dist across all sections
  const overallDist: Record<string, number> = {};
  stats.sections.forEach((sec) => {
    GRADE_ORDER.forEach((g) => {
      overallDist[g] = (overallDist[g] || 0) + (sec.grade_distribution[g] || 0);
    });
  });
  const pieData = GRADE_ORDER.filter((g) => overallDist[g] > 0).map((g) => ({
    name: g,
    value: overallDist[g],
    fill: GRADE_COLORS[g],
  }));

  return (
    <AppLayout title="Thống kê giảng dạy">
    <div ref={reportRef} className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 inline-flex items-center gap-2"><BarChart3 className="h-6 w-6" /> Thống kê giảng dạy</h1>
          <p className="text-gray-500 text-sm mt-0.5">Tổng quan kết quả các lớp học phần</p>
        </div>
        <div className="flex items-center gap-3">
          <select
            className="border rounded-lg px-3 py-2 text-sm bg-white shadow-sm"
            value={selectedTerm ?? ""}
            onChange={handleTermChange}
          >
            <option value="">-- Tất cả học kỳ --</option>
            {stats.terms_available.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </select>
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
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Số lớp học phần" value={stats.total_sections} color="blue" />
        <StatCard label="Tổng sinh viên" value={stats.total_students} color="purple" />
        <StatCard
          label="Tỉ lệ đạt trung bình"
          value={stats.overall_pass_rate != null ? `${stats.overall_pass_rate}%` : "—"}
          color="green"
        />
        <StatCard
          label="Chuyên cần trung bình"
          value={stats.overall_attendance_rate != null ? `${stats.overall_attendance_rate}%` : "—"}
          color="amber"
        />
      </div>

      {/* Overall grade pie */}
      {pieData.length > 0 && (
        <div className="bg-white rounded-xl border p-5 shadow-sm">
          <h2 className="font-semibold text-gray-800 mb-4">Phân bố điểm tổng hợp</h2>
          <ResponsiveContainer width="100%" height={320}>
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={120}
                label={({ name, percent }) =>
                  `${name} ${(percent * 100).toFixed(0)}%`
                }
                labelLine={true}
              >
                {pieData.map((d, i) => (
                  <Cell key={i} fill={d.fill} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Section list */}
      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b bg-gray-50">
          <h2 className="font-semibold text-gray-800">Chi tiết từng lớp học phần</h2>
        </div>
        {stats.sections.length === 0 ? (
          <p className="p-6 text-gray-400 text-center">Không có lớp học phần nào.</p>
        ) : (
          <div className="divide-y">
            {stats.sections.map((sec) => (
              <div key={sec.section_id} className="px-5 py-4">
                <div
                  className="flex items-center justify-between cursor-pointer"
                  onClick={() =>
                    setExpandedSection(
                      expandedSection === sec.section_id ? null : sec.section_id
                    )
                  }
                >
                  <div>
                    <span className="font-medium text-gray-900">
                      {sec.section_code}
                    </span>
                    <span className="ml-2 text-gray-500 text-sm">
                      {sec.course_name}
                    </span>
                    <span className="ml-2 text-xs bg-gray-100 text-gray-600 rounded px-2 py-0.5">
                      {sec.term_name}
                    </span>
                  </div>
                  <div className="flex items-center gap-4 text-sm">
                    <span className="text-gray-600 inline-flex items-center gap-1">
                      <Users className="h-4 w-4" /> {sec.student_count}/{sec.max_students}
                    </span>
                    {sec.pass_rate != null && (
                      <span
                        className={`font-medium ${
                          sec.pass_rate >= 80
                            ? "text-green-600"
                            : sec.pass_rate >= 60
                            ? "text-amber-600"
                            : "text-red-600"
                        }`}
                      >
                        <CheckCircle2 className="inline h-3.5 w-3.5 mr-1" />{sec.pass_rate}%
                      </span>
                    )}
                    {sec.attendance_rate != null && (
                      <span className="text-blue-600 inline-flex items-center gap-1">
                        <ClipboardList className="h-4 w-4" /> {sec.attendance_rate}%
                      </span>
                    )}
                    <span className="text-gray-400 inline-flex items-center">
                      {expandedSection === sec.section_id ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                    </span>
                  </div>
                </div>

                {expandedSection === sec.section_id && (
                  <div className="mt-4 border-t pt-4">
                    <p className="text-xs font-medium text-gray-500 mb-2">
                      Phân bố điểm chữ
                    </p>
                    <GradeDistBar dist={sec.grade_distribution} />
                    <div className="mt-3 grid grid-cols-3 gap-3 text-sm">
                      <div className="bg-blue-50 rounded-lg p-3 text-center">
                        <p className="text-xs text-gray-500">Sĩ số/Giới hạn</p>
                        <p className="font-bold text-blue-700">
                          {sec.student_count}/{sec.max_students}
                        </p>
                        <p className="text-xs text-gray-400">
                          ({sec.fill_rate}% sĩ số)
                        </p>
                      </div>
                      <div className="bg-green-50 rounded-lg p-3 text-center">
                        <p className="text-xs text-gray-500">Tỉ lệ đạt</p>
                        <p className="font-bold text-green-700">
                          {sec.pass_rate != null ? `${sec.pass_rate}%` : "—"}
                        </p>
                      </div>
                      <div className="bg-amber-50 rounded-lg p-3 text-center">
                        <p className="text-xs text-gray-500">Chuyên cần</p>
                        <p className="font-bold text-amber-700">
                          {sec.attendance_rate != null
                            ? `${sec.attendance_rate}%`
                            : "—"}
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
    </AppLayout>
  );
}
