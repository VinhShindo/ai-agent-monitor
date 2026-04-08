import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { MessageCircle, Bot, User, Calendar, ChevronRight, Filter, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { advisorService, type AdvisingSession } from '@/services';
import { toast } from 'sonner';

const typeConfig: Record<string, { label: string; className: string }> = {
  academic: { label: 'Học tập', className: 'bg-blue-100 text-blue-700' },
  attendance: { label: 'Chuyên cần', className: 'bg-yellow-100 text-yellow-700' },
  finance: { label: 'Tài chính', className: 'bg-green-100 text-green-700' },
  career: { label: 'Hướng nghiệp', className: 'bg-purple-100 text-purple-700' },
  personal: { label: 'Cá nhân', className: 'bg-primary/10 text-primary' },
  ai: { label: 'AI', className: 'bg-blue-100 text-blue-700' },
  direct: { label: 'Trực tiếp', className: 'bg-green-100 text-green-700' },
};

function getTypeBadge(session: AdvisingSession) {
  const key = typeConfig[session.session_type] ? session.session_type : 'academic';
  return typeConfig[key];
}

export default function AdvisorAdvisingHistory() {
  const [typeFilter, setTypeFilter] = useState('all');
  const [methodFilter, setMethodFilter] = useState('all');
  const [sessions, setSessions] = useState<AdvisingSession[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const data = await advisorService.getAdvisingHistory();
        setSessions(data);
      } catch {
        toast.error('Không thể tải lịch sử tư vấn');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const directCount = sessions.filter((s) => s.session_type !== 'ai').length;
  const aiCount = sessions.filter((s) => s.session_type === 'ai').length;
  const uniqueStudents = new Set(sessions.map((s) => s.student_id)).size;

  const filtered = sessions.filter((s) => {
    const matchType = typeFilter === 'all' || s.session_type === typeFilter;
    const matchMethod =
      methodFilter === 'all' ||
      (methodFilter === 'ai' ? s.session_type === 'ai' : s.session_type !== 'ai');
    return matchType && matchMethod;
  });

  return (
    <AppLayout title="Lịch sử tư vấn" subtitle="Xem lại các buổi tư vấn đã thực hiện">
      <div className="space-y-6">
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{sessions.length}</p>
              <p className="text-xs text-muted-foreground">Tổng buổi tư vấn</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-green-600">{directCount}</p>
              <p className="text-xs text-muted-foreground">Trực tiếp</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-blue-600">{aiCount}</p>
              <p className="text-xs text-muted-foreground">Qua AI</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{uniqueStudents}</p>
              <p className="text-xs text-muted-foreground">SV được tư vấn</p>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <MessageCircle className="h-5 w-5 text-primary" />
              Danh sách buổi tư vấn
            </CardTitle>
            <div className="flex gap-3">
              <Select value={typeFilter} onValueChange={setTypeFilter}>
                <SelectTrigger className="w-[140px]">
                  <SelectValue placeholder="Loại" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả loại</SelectItem>
                  <SelectItem value="academic">Học tập</SelectItem>
                  <SelectItem value="attendance">Chuyên cần</SelectItem>
                  <SelectItem value="finance">Tài chính</SelectItem>
                  <SelectItem value="career">Hướng nghiệp</SelectItem>
                  <SelectItem value="ai">AI</SelectItem>
                </SelectContent>
              </Select>
              <Select value={methodFilter} onValueChange={setMethodFilter}>
                <SelectTrigger className="w-[140px]">
                  <SelectValue placeholder="Hình thức" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả</SelectItem>
                  <SelectItem value="direct">Trực tiếp</SelectItem>
                  <SelectItem value="ai">AI</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-10 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Đang tải...
              </div>
            ) : filtered.length === 0 ? (
              <p className="text-center text-muted-foreground py-10">Không có lịch sử tư vấn</p>
            ) : (
              <div className="space-y-4">
                {filtered.map((session) => {
                  const isAI = session.session_type === 'ai';
                  const badge = getTypeBadge(session);
                  return (
                    <div
                      key={session.id}
                      className="flex items-start gap-4 p-4 rounded-lg border hover:bg-muted/50 transition-colors"
                    >
                      <Avatar className={`h-10 w-10 ${isAI ? 'bg-primary' : 'bg-green-100'}`}>
                        <AvatarFallback>
                          {isAI ? (
                            <Bot className="h-5 w-5 text-primary-foreground" />
                          ) : (
                            <User className="h-5 w-5 text-green-600" />
                          )}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <h4 className="font-semibold">{session.student_name || 'Sinh viên'}</h4>
                          {session.student_code && (
                            <Badge variant="secondary" className="text-xs">{session.student_code}</Badge>
                          )}
                          <Badge className={badge.className}>{badge.label}</Badge>
                          <Badge variant={isAI ? 'default' : 'outline'}>{isAI ? 'AI' : 'Trực tiếp'}</Badge>
                        </div>
                        <p className="text-sm font-medium">{session.topic}</p>
                        {session.summary && (
                          <p className="text-sm text-muted-foreground">{session.summary}</p>
                        )}
                        <p className="text-xs text-muted-foreground mt-1 flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          {new Date(session.created_at).toLocaleDateString('vi-VN')}
                        </p>
                      </div>
                      <Button variant="ghost" size="sm">
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
