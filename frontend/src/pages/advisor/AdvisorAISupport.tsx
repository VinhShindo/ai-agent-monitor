import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Bot, AlertTriangle, ChevronRight, RefreshCw, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { advisorService, RiskAnalysis } from '@/services';
import { ChatMarkdown } from '@/components/chat/ChatMarkdown';

export default function AdvisorAISupport() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState<RiskAnalysis | null>(null);

  const handleAnalyze = async () => {
    setLoading(true);
    try {
      const data = await advisorService.analyzeRisk({});
      setAnalysis(data);
      toast.success('Phân tích hoàn tất');
    } catch (error) {
      console.error('Error analyzing risk:', error);
      toast.error('Không thể phân tích. Vui lòng thử lại.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppLayout title="AI Phân tích SV" subtitle="Phân tích và dự báo sinh viên có nguy cơ bằng AI">
      <div className="space-y-6">
        {/* AI Analysis trigger */}
        <Card className="border-primary/20 bg-primary/5">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Bot className="h-5 w-5 text-primary" />
              AI Phân tích Sinh viên Nguy cơ
            </CardTitle>
            <Button variant="outline" size="sm" onClick={handleAnalyze} disabled={loading}>
              {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <RefreshCw className="mr-2 h-4 w-4" />}
              {loading ? 'Đang phân tích...' : 'Phân tích ngay'}
            </Button>
          </CardHeader>
          <CardContent>
            {!analysis ? (
              <div className="text-center py-8 text-muted-foreground">
                <Bot className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>Nhấn "Phân tích ngay" để AI phân tích sinh viên có nguy cơ</p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="rounded-xl border border-primary/20 bg-gradient-to-b from-white to-primary/5 p-5 shadow-sm">
                  <div className="mb-3 flex items-center gap-2">
                    <span className="inline-flex h-7 items-center rounded-full border border-primary/30 bg-primary/10 px-3 text-xs font-semibold text-primary">
                      Phân tích tổng quan
                    </span>
                    <span className="text-xs text-muted-foreground">Định dạng thông minh từ AI</span>
                  </div>
                  <div className="rounded-lg border border-border/70 bg-background/70 p-4">
                    <ChatMarkdown content={analysis.analysis} />
                  </div>
                </div>
                {analysis.recommendations.length > 0 && (
                  <div className="rounded-xl border border-amber-300/40 bg-gradient-to-b from-amber-50/70 to-white p-5 shadow-sm">
                    <h4 className="mb-3 text-sm font-semibold uppercase tracking-wide text-amber-700">Đề xuất hành động</h4>
                    <ul className="list-disc list-inside text-sm space-y-2 leading-relaxed marker:text-amber-500">
                      {analysis.recommendations.map((rec, i) => (
                        <li key={i}>{rec}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* At-risk students from AI */}
        {analysis && analysis.risk_students.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-destructive" />
                Sinh viên có nguy cơ ({analysis.risk_students.length})
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {analysis.risk_students.map((student) => (
                  <div
                    key={student.student_code}
                    className="p-4 rounded-lg border border-destructive/20 bg-destructive/5"
                  >
                    <div className="flex items-start gap-4">
                      <Avatar className="h-12 w-12">
                        <AvatarFallback className="bg-destructive text-destructive-foreground">
                          {student.full_name.split(' ').slice(-2).map(n => n[0]).join('')}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-2">
                          <h4 className="font-semibold">{student.full_name}</h4>
                          <Badge variant="secondary">{student.student_code}</Badge>
                          <Badge className={
                            student.risk_level === 'high' ? 'bg-destructive text-destructive-foreground' :
                            student.risk_level === 'medium' ? 'bg-yellow-500 text-white' : 'bg-blue-500 text-white'
                          }>
                            {student.risk_level === 'high' ? 'Nguy cơ cao' : 
                             student.risk_level === 'medium' ? 'Nguy cơ TB' : 'Cần theo dõi'}
                          </Badge>
                        </div>
                        
                        <div className="flex flex-wrap gap-2 mb-3">
                          {student.reasons.map((reason, i) => (
                            <Badge key={i} variant="outline" className="text-destructive border-destructive/30">
                              {reason}
                            </Badge>
                          ))}
                        </div>
                      </div>
                      <Button size="sm" onClick={() => navigate('/advisor/advising-session')}>
                        Tư vấn
                        <ChevronRight className="ml-1 h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </AppLayout>
  );
}
