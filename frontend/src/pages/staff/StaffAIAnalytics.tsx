import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { Brain, AlertTriangle, Loader2, Send, RefreshCw } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { staffService, type StaffDashboard } from '@/services';
import type { RiskAnalysis } from '@/services/staff.service';
import { ChatMarkdown } from '@/components/chat/ChatMarkdown';

const SUGGESTED_QUERIES = [
  'Sinh viên nào có nguy cơ bị cảnh báo học tập?',
  'Tỷ lệ đỗ/trượt các môn học kỳ này như thế nào?',
  'Những sinh viên nào chưa đăng ký học phần?',
  'Tình hình học phí như thế nào?',
];

export default function StaffAIAnalytics() {
  const [dashboard, setDashboard] = useState<StaffDashboard | null>(null);
  const [riskData, setRiskData] = useState<RiskAnalysis | null>(null);
  const [loadingDash, setLoadingDash] = useState(true);
  const [loadingRisk, setLoadingRisk] = useState(false);

  const [query, setQuery] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<string>('');

  useEffect(() => {
    const fetchDashboard = async () => {
      setLoadingDash(true);
      try {
        setDashboard(await staffService.getDashboard());
      } catch {
        // dashboard is optional — don't error out
      } finally {
        setLoadingDash(false);
      }
    };
    fetchDashboard();
  }, []);

  const loadRiskAnalysis = async () => {
    setLoadingRisk(true);
    try {
      const data = await staffService.analyzeRisk({});
      setRiskData(data);
    } catch (error) {
      const msg = error instanceof Error ? error.message : 'Không thể phân tích rủi ro';
      toast.error(msg);
    } finally {
      setLoadingRisk(false);
    }
  };

  const handleAnalyze = async () => {
    if (!query.trim()) { toast.error('Vui lòng nhập câu hỏi'); return; }
    setAnalyzing(true);
    setAnalysisResult('');
    try {
      const res = await staffService.analyzeData(query);
      setAnalysisResult(res.response);
    } catch {
      toast.error('Phân tích thất bại');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <AppLayout title="AI Analytics" subtitle="Phân tích dữ liệu và cảnh báo sớm bằng AI">
      <div className="space-y-6">
        {/* Overview stats */}
        {!loadingDash && dashboard && (
          <div className="grid gap-4 md:grid-cols-4">
            {[
              { label: 'Sinh viên', value: dashboard.total_students },
              { label: 'Giảng viên', value: dashboard.total_lecturers },
              { label: 'Môn học', value: dashboard.total_courses },
              { label: 'Lớp học phần', value: dashboard.total_sections },
            ].map((stat) => (
              <Card key={stat.label}>
                <CardContent className="p-4 text-center">
                  <p className="text-2xl font-bold">{stat.value}</p>
                  <p className="text-xs text-muted-foreground mt-1">{stat.label}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        <div className="grid gap-6 md:grid-cols-2">
          {/* AI Query */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-primary" />
                Hỏi đáp dữ liệu AI
              </CardTitle>
              <CardDescription>Đặt câu hỏi tự nhiên về dữ liệu đào tạo</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {SUGGESTED_QUERIES.map((q) => (
                  <button
                    key={q}
                    onClick={() => setQuery(q)}
                    className="text-xs border rounded-full px-3 py-1 hover:bg-primary/10 hover:border-primary transition-colors text-left"
                  >
                    {q}
                  </button>
                ))}
              </div>
              <Textarea
                placeholder="Nhập câu hỏi về dữ liệu..."
                rows={3}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <Button onClick={handleAnalyze} disabled={analyzing} className="w-full">
                {analyzing ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
                Phân tích
              </Button>
              {analysisResult && (
                <div className="rounded-xl border border-primary/20 bg-gradient-to-b from-white to-primary/5 p-5 shadow-sm">
                  <div className="mb-3 flex items-center gap-2">
                    <span className="inline-flex h-7 items-center rounded-full border border-primary/30 bg-primary/10 px-3 text-xs font-semibold text-primary">
                      Kết quả phân tích AI
                    </span>
                    <span className="text-xs text-muted-foreground">Markdown thông minh</span>
                  </div>
                  <div className="rounded-lg border border-border/70 bg-background/70 p-4">
                    <ChatMarkdown content={analysisResult} />
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Risk Analysis */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-yellow-500" />
                  Cảnh báo rủi ro
                </CardTitle>
                <CardDescription>Sinh viên có nguy cơ học tập</CardDescription>
              </div>
              <Button size="sm" variant="outline" onClick={loadRiskAnalysis} disabled={loadingRisk}>
                <RefreshCw className={`h-4 w-4 ${loadingRisk ? 'animate-spin' : ''}`} />
              </Button>
            </CardHeader>
            <CardContent>
              {!riskData ? (
                <div className="flex flex-col items-center justify-center py-8 text-muted-foreground gap-3">
                  <AlertTriangle className="h-10 w-10 opacity-30" />
                  <p className="text-sm">Nhấn nút làm mới để tải phân tích rủi ro</p>
                </div>
              ) : loadingRisk ? (
                <div className="flex items-center justify-center py-8 text-muted-foreground">
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />Đang phân tích...
                </div>
              ) : (
                <div className="space-y-3">
                  {riskData.risk_students.length === 0 ? (
                    <p className="text-sm text-muted-foreground text-center py-4">Không có sinh viên rủi ro</p>
                  ) : (
                    riskData.risk_students.map((s, i) => (
                      <div key={i} className="p-3 rounded-lg border space-y-1">
                        <div className="flex items-center justify-between">
                          <p className="font-medium text-sm">{s.full_name}</p>
                          <Badge className={`text-xs ${s.risk_level === 'high' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700'}`}>
                            {s.risk_level === 'high' ? 'Cao' : 'Trung bình'}
                          </Badge>
                        </div>
                        <p className="text-xs text-muted-foreground">{s.student_code}</p>
                        <div className="flex flex-wrap gap-1">
                          {s.reasons.map((r, j) => (
                            <span key={j} className="text-xs bg-muted px-2 py-0.5 rounded">{r}</span>
                          ))}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}
