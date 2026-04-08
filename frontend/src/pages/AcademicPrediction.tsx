import { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useAuth } from '@/contexts/AuthContext';
import { academicPredictionService, type AcademicPredictionResult } from '@/services';
import { AlertTriangle, BarChart3, Bot, GraduationCap, Loader2, Search, Target } from 'lucide-react';
import { toast } from 'sonner';

export default function AcademicPredictionPage() {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const isStudent = user?.role === 'student';

  const initialStudentCode = searchParams.get('student_code') || searchParams.get('student_id') || '';
  const initialTermId = searchParams.get('term_id') || '';

  const [studentCodeInput, setStudentCodeInput] = useState(initialStudentCode);
  const [termIdInput, setTermIdInput] = useState(initialTermId);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AcademicPredictionResult | null>(null);

  const title = useMemo(() => {
    if (isStudent) return 'Dự báo học tập AI';
    return 'Tra cứu dự báo học tập AI';
  }, [isStudent]);

  const subtitle = useMemo(() => {
    if (isStudent) return 'Phân tích GPA, rủi ro học vụ, rủi ro từng môn và tư vấn chuyên ngành cho tài khoản của bạn.';
    return 'Nhập mã sinh viên để lấy dự báo học tập. Có thể thêm term_id để phân tích theo kỳ cụ thể.';
  }, [isStudent]);

  const runPrediction = async () => {
    const parsedTerm = termIdInput.trim() ? Number(termIdInput.trim()) : undefined;
    if (termIdInput.trim() && Number.isNaN(parsedTerm)) {
      toast.error('term_id không hợp lệ');
      return;
    }

    if (!isStudent) {
      if (!studentCodeInput.trim()) {
        toast.error('Vui lòng nhập mã sinh viên hợp lệ');
        return;
      }
    }

    setLoading(true);
    try {
      const data = isStudent
        ? await academicPredictionService.getMyPrediction(parsedTerm)
        : await academicPredictionService.getStudentPredictionByCode(studentCodeInput.trim(), parsedTerm);
      setResult(data);
      toast.success('Đã tải dự báo học tập');
    } catch (error: any) {
      toast.error(error?.message || 'Không thể lấy dữ liệu dự báo');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppLayout
      title={title}
      subtitle={subtitle}
      action={
        <Button onClick={runPrediction} disabled={loading}>
          {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Search className="mr-2 h-4 w-4" />}
          Phân tích
        </Button>
      }
    >
      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Bot className="h-5 w-5 text-primary" />
              Điều kiện truy vấn
            </CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 md:grid-cols-2">
            <div>
              <p className="mb-2 text-sm font-medium text-muted-foreground">Mã sinh viên</p>
              <Input
                value={isStudent ? (result?.student_code || '') : studentCodeInput}
                onChange={(e) => setStudentCodeInput(e.target.value)}
                placeholder="Ví dụ: 1771020760"
                disabled={isStudent}
              />
            </div>
            <div>
              <p className="mb-2 text-sm font-medium text-muted-foreground">term_id (tuỳ chọn)</p>
              <Input
                value={termIdInput}
                onChange={(e) => setTermIdInput(e.target.value)}
                placeholder="Ví dụ: 7"
              />
            </div>
          </CardContent>
        </Card>

        {result && (
          <>
            <div className="grid gap-4 md:grid-cols-3">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <GraduationCap className="h-4 w-4 text-indigo-600" />
                    GPA dự báo
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-3xl font-bold">{result.gpa_forecast ?? '--'}</p>
                  <p className="text-xs text-muted-foreground mt-2">MSSV: {result.student_code}</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <AlertTriangle className="h-4 w-4 text-orange-500" />
                    Rủi ro học vụ
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {result.academic_risk ? (
                    <>
                      <div className="flex items-center gap-2">
                        <Badge variant={result.academic_risk.is_alert ? 'destructive' : 'secondary'}>
                          {result.academic_risk.risk_level}
                        </Badge>
                        <span className="font-semibold">{(result.academic_risk.risk_probability * 100).toFixed(1)}%</span>
                      </div>
                      <p className="text-sm mt-2 text-muted-foreground">{result.academic_risk.recommendation}</p>
                    </>
                  ) : (
                    <p className="text-muted-foreground">Không có dữ liệu</p>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <BarChart3 className="h-4 w-4 text-emerald-600" />
                    Chuyên ngành đề xuất
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="font-semibold">{result.career_advice?.recommended_major || 'Không có dữ liệu'}</p>
                  <p className="text-xs mt-2 text-muted-foreground line-clamp-3">{result.career_advice?.analysis || ''}</p>
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Rủi ro theo môn ({result.subject_analysis.length})</CardTitle>
              </CardHeader>
              <CardContent>
                {result.subject_analysis.length === 0 ? (
                  <p className="text-muted-foreground">Không có dữ liệu môn học cho điều kiện hiện tại.</p>
                ) : (
                  <div className="space-y-3">
                    {result.subject_analysis.map((item, idx) => (
                      <div key={`${item.subject_name}-${idx}`} className="rounded-lg border p-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <p className="font-medium">{item.subject_name}</p>
                          <Badge variant={item.risk_level === 'CAO' ? 'destructive' : 'secondary'}>{item.risk_level}</Badge>
                          <span className="text-sm text-muted-foreground">{(item.fail_probability * 100).toFixed(1)}%</span>
                          {item.term_id ? <span className="text-xs text-muted-foreground">term_id: {item.term_id}</span> : null}
                        </div>
                        <p className="mt-2 text-sm text-muted-foreground">{item.recommendation}</p>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target className="h-4 w-4 text-primary" />
                  Dự đoán điểm cuối kỳ & lộ trình cải thiện
                </CardTitle>
                <p className="text-sm text-muted-foreground">{result.final_exam_projection?.summary || 'Không có dữ liệu dự đoán cuối kỳ.'}</p>
              </CardHeader>
              <CardContent>
                {!result.final_exam_projection || result.final_exam_projection.courses.length === 0 ? (
                  <p className="text-muted-foreground">Chưa có môn phù hợp để dự đoán.</p>
                ) : (
                  <div className="space-y-4">
                    {result.final_exam_projection.courses.map((item) => (
                      <div key={`${item.section_id}-${item.course_code}`} className="rounded-lg border p-4 space-y-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <p className="font-semibold">{item.course_code} - {item.course_name}</p>
                          <Badge
                            variant={item.risk_level === 'CAO' ? 'destructive' : item.risk_level === 'TRUNG_BINH' ? 'outline' : 'secondary'}
                          >
                            {item.risk_level}
                          </Badge>
                          <Badge variant="outline">confidence: {item.confidence}</Badge>
                        </div>

                        <div className="grid gap-3 md:grid-cols-3">
                          <div className="rounded-md bg-muted/40 p-3">
                            <p className="text-xs text-muted-foreground">Chuyên cần / Giữa kỳ TB</p>
                            <p className="font-medium">{item.attendance_score.toFixed(2)} / {item.midterm_avg.toFixed(2)}</p>
                          </div>
                          <div className="rounded-md bg-muted/40 p-3">
                            <p className="text-xs text-muted-foreground">Dự đoán điểm thi cuối kỳ</p>
                            <p className="font-medium">{item.predicted_final_score.toFixed(2)}</p>
                          </div>
                          <div className="rounded-md bg-muted/40 p-3">
                            <p className="text-xs text-muted-foreground">Dự đoán tổng kết (hệ 10)</p>
                            <p className="font-medium">{item.predicted_total_score.toFixed(2)}</p>
                          </div>
                        </div>

                        <div className="grid gap-3 md:grid-cols-3">
                          <div className="rounded-md border p-3">
                            <p className="text-xs text-muted-foreground">Điểm thi tối thiểu để qua môn</p>
                            <p className="font-medium">{item.required_final_for_pass === null ? 'Không khả thi' : item.required_final_for_pass.toFixed(2)}</p>
                          </div>
                          <div className="rounded-md border p-3">
                            <p className="text-xs text-muted-foreground">Điểm thi để đạt mức khá</p>
                            <p className="font-medium">{item.required_final_for_kha === null ? 'Không khả thi' : item.required_final_for_kha.toFixed(2)}</p>
                          </div>
                          <div className="rounded-md border p-3">
                            <p className="text-xs text-muted-foreground">Điểm thi để đạt mức giỏi</p>
                            <p className="font-medium">{item.required_final_for_gioi === null ? 'Không khả thi' : item.required_final_for_gioi.toFixed(2)}</p>
                          </div>
                        </div>

                        <div className="rounded-md bg-blue-50/60 p-3 border border-blue-100">
                          <p className="text-sm font-medium text-blue-900">Lời khuyên</p>
                          <p className="text-sm text-blue-900/80 mt-1">{item.advice}</p>
                        </div>

                        <div className="space-y-2">
                          <p className="text-sm font-medium">Lộ trình 4 tuần</p>
                          <div className="grid gap-2">
                            {item.roadmap.map((step, idx) => (
                              <div key={`${item.section_id}-roadmap-${idx}`} className="rounded-md border p-3">
                                <p className="font-medium text-sm">{step.week} - {step.focus}</p>
                                <p className="text-sm text-muted-foreground mt-1">{step.actions}</p>
                                <p className="text-xs text-muted-foreground mt-2">Mục tiêu: {step.target}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </AppLayout>
  );
}
