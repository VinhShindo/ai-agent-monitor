import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { FileText, Download, Users, GraduationCap, DollarSign, BarChart3, TrendingUp, Clock, Loader2, ChevronDown, ChevronRight } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { staffService } from '@/services';
import type { Term, FinanceSummary } from '@/services/staff.service';

const REPORT_TYPES = [
  { id: 'students', title: 'Báo cáo sĩ số', description: 'Thống kê số lượng sinh viên theo khóa, ngành, lớp', icon: Users },
  { id: 'academic', title: 'Báo cáo kết quả học tập', description: 'Tổng hợp điểm trung bình, tỷ lệ đỗ/trượt theo môn', icon: GraduationCap },
  { id: 'finance', title: 'Báo cáo tài chính', description: 'Tình hình thu học phí, công nợ sinh viên', icon: DollarSign },
  { id: 'enrollment', title: 'Báo cáo đăng ký học phần', description: 'Thống kê đăng ký theo môn, sĩ số các lớp HP', icon: FileText },
  { id: 'attendance', title: 'Báo cáo chuyên cần', description: 'Tỷ lệ nghỉ học, cảnh báo sinh viên vắng nhiều', icon: Clock },
  { id: 'graduation', title: 'Báo cáo tốt nghiệp', description: 'Danh sách SV đủ điều kiện tốt nghiệp, thống kê', icon: TrendingUp },
];

type ReportStats = {
  students?: number;
  sections?: number;
  courses?: number;
  finance?: FinanceSummary;
};

export default function StaffReports() {
  const [terms, setTerms] = useState<Term[]>([]);
  const [selectedTerm, setSelectedTerm] = useState('all');
  const [activeReport, setActiveReport] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<ReportStats>({});

  useEffect(() => {
    staffService.getTerms().then(setTerms).catch(() => {});
  }, []);

  const handleView = async (reportId: string) => {
    const isToggle = activeReport === reportId;
    setActiveReport(isToggle ? null : reportId);
    if (isToggle) return;

    setLoading(true);
    try {
      if (reportId === 'finance' && !stats.finance) {
        const finance = await staffService.getFinanceSummary();
        setStats(s => ({ ...s, finance }));
      } else if ((reportId === 'students' || reportId === 'academic' || reportId === 'enrollment') && stats.students === undefined) {
        const dashboard = await staffService.getDashboard();
        setStats(s => ({ ...s, students: dashboard.total_students, sections: dashboard.total_sections, courses: dashboard.total_courses }));
      }
    } catch {
      toast.error('Không thể tải dữ liệu báo cáo');
    } finally {
      setLoading(false);
    }
  };

  const renderInlineReport = () => {
    if (!activeReport) return null;

    const reportDef = REPORT_TYPES.find(r => r.id === activeReport);
    if (!reportDef) return null;

    return (
      <Card className="border-primary/30">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <reportDef.icon className="h-5 w-5 text-primary" />
            {reportDef.title}
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center gap-2 text-muted-foreground py-4">
              <Loader2 className="h-4 w-4 animate-spin" /> Đang tải dữ liệu...
            </div>
          ) : activeReport === 'finance' && stats.finance ? (
            <div className="grid gap-4 md:grid-cols-4">
              {[
                { label: 'Dự kiến thu', value: stats.finance.total_expected.toLocaleString('vi-VN') + ' đ', color: '' },
                { label: 'Đã thu', value: stats.finance.total_paid.toLocaleString('vi-VN') + ' đ', color: 'text-green-600' },
                { label: 'Còn nợ', value: stats.finance.total_debt.toLocaleString('vi-VN') + ' đ', color: 'text-red-600' },
                { label: 'Tỷ lệ thu', value: `${stats.finance.payment_rate.toFixed(1)}%`, color: 'text-blue-600' },
              ].map((item) => (
                <div key={item.label} className="text-center p-3 rounded-lg border">
                  <p className={`text-xl font-bold ${item.color}`}>{item.value}</p>
                  <p className="text-xs text-muted-foreground mt-1">{item.label}</p>
                </div>
              ))}
            </div>
          ) : activeReport === 'students' && stats.students !== undefined ? (
            <div className="grid gap-4 md:grid-cols-3">
              {[
                { label: 'Tổng sinh viên', value: stats.students },
                { label: 'Tổng lớp học phần', value: stats.sections ?? 0 },
                { label: 'Tổng môn học', value: stats.courses ?? 0 },
              ].map((item) => (
                <div key={item.label} className="text-center p-3 rounded-lg border">
                  <p className="text-2xl font-bold">{item.value}</p>
                  <p className="text-xs text-muted-foreground mt-1">{item.label}</p>
                </div>
              ))}
            </div>
          ) : activeReport === 'enrollment' && stats.sections !== undefined ? (
            <div className="grid gap-4 md:grid-cols-2">
              {[
                { label: 'Lớp học phần', value: stats.sections ?? 0 },
                { label: 'Môn học', value: stats.courses ?? 0 },
              ].map((item) => (
                <div key={item.label} className="text-center p-3 rounded-lg border">
                  <p className="text-2xl font-bold">{item.value}</p>
                  <p className="text-xs text-muted-foreground mt-1">{item.label}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="py-6 text-center text-muted-foreground text-sm">
              <p>Chức năng đang được phát triển.</p>
              <p className="mt-1">Báo cáo chi tiết sẽ được tích hợp trong phiên bản tiếp theo.</p>
            </div>
          )}
        </CardContent>
      </Card>
    );
  };

  return (
    <AppLayout title="Báo cáo" subtitle="Tạo và xuất các báo cáo đào tạo">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4">
          <Select value={selectedTerm} onValueChange={setSelectedTerm}>
            <SelectTrigger className="w-52">
              <SelectValue placeholder="Chọn học kỳ" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Tất cả học kỳ</SelectItem>
              {terms.map((t) => <SelectItem key={t.id} value={String(t.id)}>{t.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>

        {renderInlineReport()}

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {REPORT_TYPES.map((report) => {
            const Icon = report.icon;
            const isActive = activeReport === report.id;
            return (
              <Card key={report.id} className={`hover:shadow-md transition-shadow ${isActive ? 'border-primary' : ''}`}>
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="p-2 bg-primary/10 rounded-lg">
                      <Icon className="h-6 w-6 text-primary" />
                    </div>
                    <Button variant="ghost" size="icon" onClick={() => handleView(report.id)}>
                      {isActive ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
                    </Button>
                  </div>
                  <CardTitle className="text-lg">{report.title}</CardTitle>
                  <CardDescription>{report.description}</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex gap-2">
                    <Button variant={isActive ? 'default' : 'outline'} className="flex-1" onClick={() => handleView(report.id)}>
                      <BarChart3 className="h-4 w-4 mr-2" />
                      {isActive ? 'Đang xem' : 'Xem'}
                    </Button>
                    <Button className="flex-1" variant="outline" disabled>
                      <Download className="h-4 w-4 mr-2" />
                      Xuất
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>
    </AppLayout>
  );
}
