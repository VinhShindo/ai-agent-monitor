import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { AlertTriangle, Download, Loader2, Search, Send, Users } from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import { api, API_BASE_URL } from '@/lib/api';
import { advisorService, ClassAdmin } from '@/services';

interface AtRiskStudent {
  student_id: number;
  student_code: string;
  full_name: string;
  email: string;
  class_code: string;
  gpa_10: number | null;
  academic_status: string;
  failed_courses_count: number;
  risk_reasons: string[];
}

const STATUS_LABELS: Record<string, string> = {
  normal: 'Bình thường',
  warning: 'Cảnh báo',
  probation: 'Quản chế',
  suspended: 'Đình chỉ',
};

const REASON_LABELS: Record<string, string> = {
  gpa_low: 'GPA thấp',
  warning: 'Cảnh báo HT',
  probation: 'Quản chế',
  suspended: 'Đình chỉ',
  failed_courses: 'Môn trượt',
};

export default function AdvisorAtRisk() {
  const [students, setStudents] = useState<AtRiskStudent[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingClasses, setLoadingClasses] = useState(true);
  const [classes, setClasses] = useState<ClassAdmin[]>([]);
  const [selectedClass, setSelectedClass] = useState('all');
  const [error, setError] = useState<string | null>(null);
  const [riskType, setRiskType] = useState('all');
  const [search, setSearch] = useState('');
  const [sendingTo, setSendingTo] = useState<number | null>(null);
  const [replyContent, setReplyContent] = useState('');

  useEffect(() => {
    const fetchClasses = async () => {
      try {
        const classData = await advisorService.getClasses();
        setClasses(classData);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp';
        setError(message);
      } finally {
        setLoadingClasses(false);
      }
    };
    fetchClasses();
  }, []);

  const fetchAtRisk = useCallback(async (type: string, classId: string) => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string | number> = { risk_type: type };
      if (classId !== 'all') {
        params.class_id = Number(classId);
      }
      const data = await api.get<AtRiskStudent[]>('/advisors/at-risk', params);
      setStudents(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể tải danh sách sinh viên nguy cơ';
      setError(message);
      setStudents([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!loadingClasses) {
      fetchAtRisk(riskType, selectedClass);
    }
  }, [riskType, selectedClass, loadingClasses, fetchAtRisk]);

  const handleExport = () => {
    const token = localStorage.getItem('access_token');
    const url = `${API_BASE_URL}/advisors/export/students`;
    const a = document.createElement('a');
    a.href = url + (token ? `?token_override=${token}` : '');
    // Use fetch to download with auth header
    fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      .then(res => res.blob())
      .then(blob => {
        const href = URL.createObjectURL(blob);
        a.href = href;
        a.download = 'danh_sach_sv_nguy_co.csv';
        a.click();
        URL.revokeObjectURL(href);
      })
      .catch(() => toast.error('Không thể xuất file'));
  };

  const sendQuickMessage = async (studentId: number) => {
    if (!replyContent.trim()) {
      toast.error('Vui lòng nhập nội dung hỗ trợ');
      return;
    }
    try {
      await api.post('/advisors/recommendations', {
        student_ids: [studentId],
        title: 'Hỗ trợ học tập từ cố vấn',
        content: replyContent,
      });
      toast.success('Đã gửi lời khuyên thành công');
      setSendingTo(null);
      setReplyContent('');
    } catch {
      toast.error('Gửi thất bại');
    }
  };

  const filtered = students.filter(s =>
    s.full_name.toLowerCase().includes(search.toLowerCase()) ||
    s.student_code.toLowerCase().includes(search.toLowerCase()),
  );

  const getRiskBadgeColor = (reasons: string[]) => {
    if (reasons.includes('suspended')) return 'bg-red-100 text-red-700';
    if (reasons.includes('probation')) return 'bg-orange-100 text-orange-700';
    if (reasons.includes('warning')) return 'bg-yellow-100 text-yellow-700';
    return 'bg-blue-100 text-blue-700';
  };

  return (
    <AppLayout title="Sinh viên nguy cơ" subtitle="Danh sách SV cần chú ý và hỗ trợ">
      <div className="space-y-6">
        {/* Filters */}
        <Card>
          <CardContent className="pt-5">
            <div className="flex flex-wrap gap-3">
              <div className="flex-1 min-w-[200px]">
                <div className="relative">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    placeholder="Tìm theo tên hoặc mã SV..."
                    value={search}
                    onChange={e => setSearch(e.target.value)}
                    className="pl-9"
                  />
                </div>
              </div>
              <Select value={riskType} onValueChange={setRiskType}>
                <SelectTrigger className="w-[200px]">
                  <SelectValue placeholder="Loại nguy cơ" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả nguy cơ</SelectItem>
                  <SelectItem value="low_gpa">GPA thấp (&lt; 2.0)</SelectItem>
                  <SelectItem value="warning">Cảnh báo học tập</SelectItem>
                  <SelectItem value="failed_courses">Có môn trượt</SelectItem>
                </SelectContent>
              </Select>
              <Select value={selectedClass} onValueChange={setSelectedClass}>
                <SelectTrigger className="w-[220px]">
                  <SelectValue placeholder="Lọc theo lớp" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả lớp</SelectItem>
                  {classes.map((cls) => (
                    <SelectItem key={cls.id} value={String(cls.id)}>{cls.code} - {cls.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button variant="outline" onClick={() => fetchAtRisk(riskType, selectedClass)} disabled={loading}>
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Làm mới'}
              </Button>
              <Button variant="outline" onClick={handleExport}>
                <Download className="mr-2 h-4 w-4" />
                Xuất CSV
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Summary badges */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-sm text-muted-foreground">Tổng:</span>
          <Badge variant="secondary"><Users className="mr-1 h-3 w-3" />{filtered.length} sinh viên</Badge>
          {riskType === 'all' && (
            <>
              <Badge className="bg-red-100 text-red-700">{students.filter(s => s.academic_status === 'suspended').length} đình chỉ</Badge>
              <Badge className="bg-orange-100 text-orange-700">{students.filter(s => s.academic_status === 'probation').length} quản chế</Badge>
              <Badge className="bg-yellow-100 text-yellow-700">{students.filter(s => s.academic_status === 'warning').length} cảnh báo</Badge>
            </>
          )}
        </div>

        {/* Table */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-destructive" />
              Danh sách sinh viên nguy cơ
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            {loading ? (
              <div className="flex items-center justify-center py-12 text-muted-foreground">
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />Đang tải...
              </div>
            ) : error ? (
              <div className="text-center py-12 text-destructive">
                <p>{error}</p>
              </div>
            ) : filtered.length === 0 ? (
              <p className="text-center py-12 text-muted-foreground">Không có sinh viên nào trong danh mục này</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b bg-muted/50">
                      <th className="text-left py-3 px-4 font-medium">Họ và tên</th>
                      <th className="text-left py-3 px-4 font-medium">Mã SV</th>
                      <th className="text-left py-3 px-4 font-medium">Lớp</th>
                      <th className="text-center py-3 px-4 font-medium">GPA</th>
                      <th className="text-center py-3 px-4 font-medium">Tình trạng</th>
                      <th className="text-center py-3 px-4 font-medium">Nguyên nhân</th>
                      <th className="text-center py-3 px-4 font-medium">Hành động</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map(s => (
                      <>
                        <tr key={s.student_id} className="border-b hover:bg-muted/30 transition-colors">
                          <td className="py-3 px-4 font-medium">{s.full_name}</td>
                          <td className="py-3 px-4 text-muted-foreground">{s.student_code}</td>
                          <td className="py-3 px-4">{s.class_code}</td>
                          <td className="py-3 px-4 text-center">
                            <span className={`font-semibold ${s.gpa_10 !== null && s.gpa_10 < 2.0 ? 'text-red-600' : s.gpa_10 !== null && s.gpa_10 < 2.5 ? 'text-orange-500' : 'text-green-600'}`}>
                              {s.gpa_10?.toFixed(2) ?? '—'}
                            </span>
                          </td>
                          <td className="py-3 px-4 text-center">
                            <Badge className={getRiskBadgeColor(s.risk_reasons)}>
                              {STATUS_LABELS[s.academic_status] || s.academic_status}
                            </Badge>
                          </td>
                          <td className="py-3 px-4 text-center">
                            <div className="flex flex-wrap gap-1 justify-center">
                              {s.risk_reasons.map(r => (
                                <Badge key={r} variant="outline" className="text-xs">
                                  {REASON_LABELS[r] || r}
                                </Badge>
                              ))}
                              {s.failed_courses_count > 0 && (
                                <Badge variant="outline" className="text-xs text-red-600">{s.failed_courses_count} môn trượt</Badge>
                              )}
                            </div>
                          </td>
                          <td className="py-3 px-4 text-center">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => setSendingTo(sendingTo === s.student_id ? null : s.student_id)}
                            >
                              <Send className="h-3 w-3 mr-1" />Hỗ trợ
                            </Button>
                          </td>
                        </tr>
                        {sendingTo === s.student_id && (
                          <tr key={`send-${s.student_id}`} className="border-b bg-blue-50/50">
                            <td colSpan={7} className="py-3 px-4">
                              <div className="flex gap-2 items-start">
                                <Input
                                  className="flex-1"
                                  placeholder="Nhập lời khuyên / hỗ trợ cho sinh viên..."
                                  value={replyContent}
                                  onChange={e => setReplyContent(e.target.value)}
                                />
                                <Button size="sm" onClick={() => sendQuickMessage(s.student_id)}>
                                  <Send className="h-3 w-3 mr-1" />Gửi
                                </Button>
                                <Button size="sm" variant="ghost" onClick={() => { setSendingTo(null); setReplyContent(''); }}>
                                  Huỷ
                                </Button>
                              </div>
                            </td>
                          </tr>
                        )}
                      </>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
