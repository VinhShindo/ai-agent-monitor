import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  User, GraduationCap, Calendar, Phone, Mail,
  BookOpen, AlertTriangle, MessageCircle, ArrowLeft, Loader2, Send, BarChart3,
} from 'lucide-react';
import { useParams, useNavigate } from 'react-router-dom';
import { useState, useEffect, useRef } from 'react';
import { advisorService, type StudentDetail, type AdvisingSession } from '@/services';
import { messageService, type DirectMessage } from '@/services/message.service';
import { useAuth } from '@/contexts/AuthContext';
import { toast } from 'sonner';

export default function AdvisorStudentDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const studentId = Number(id);

  const [detail, setDetail] = useState<StudentDetail | null>(null);
  const [history, setHistory] = useState<AdvisingSession[]>([]);
  const [loading, setLoading] = useState(true);

  // Chat state
  const [chatMessages, setChatMessages] = useState<DirectMessage[]>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatInput, setChatInput] = useState('');
  const [chatSending, setChatSending] = useState(false);
  const [studentUserId, setStudentUserId] = useState<number | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const chatPollingRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (!studentId) return;
    const fetchData = async () => {
      setLoading(true);
      try {
        const [detailData, historyData] = await Promise.all([
          advisorService.getStudentDetail(studentId),
          advisorService.getAdvisingHistory(studentId),
        ]);
        setDetail(detailData);
        setHistory(historyData);
      } catch {
        toast.error('Không thể tải thông tin sinh viên');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [studentId]);

  const handleAdvise = () => navigate('/advisor/advising-session');

  const loadChat = async (targetUserId: number) => {
    setChatLoading(true);
    try {
      const msgs = await messageService.getMessages(targetUserId);
      setChatMessages(msgs);
      setTimeout(() => chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }), 100);
    } catch {
      toast.error('Không thể tải tin nhắn');
    } finally {
      setChatLoading(false);
    }
  };

  const handleTabChange = async (tab: string) => {
    if (tab === 'chat' && detail) {
      if (chatPollingRef.current) clearInterval(chatPollingRef.current);
      const targetId = detail.profile.user_id ?? null;
      if (!targetId) { toast.error('Không có user_id của sinh viên'); return; }
      setStudentUserId(targetId);
      await loadChat(targetId);
      chatPollingRef.current = setInterval(async () => {
        try {
          const msgs = await messageService.getMessages(targetId);
          setChatMessages(msgs);
        } catch { /* ignore */ }
      }, 10000);
    } else if (tab !== 'chat' && chatPollingRef.current) {
      clearInterval(chatPollingRef.current);
    }
  };

  const handleSendChat = async () => {
    if (!chatInput.trim() || !studentUserId || chatSending) return;
    const content = chatInput.trim();
    setChatInput('');
    setChatSending(true);
    try {
      const msg = await messageService.sendMessage(studentUserId, content);
      setChatMessages(prev => [...prev, msg]);
      setTimeout(() => chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }), 100);
    } catch {
      toast.error('Gửi tin nhắn thất bại');
      setChatInput(content);
    } finally {
      setChatSending(false);
    }
  };

  if (loading) {
    return (
      <AppLayout title="Chi tiết sinh viên" subtitle="">
        <div className="flex items-center justify-center py-20 text-muted-foreground">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" />
          Đang tải thông tin...
        </div>
      </AppLayout>
    );
  }

  if (!detail) {
    return (
      <AppLayout title="Chi tiết sinh viên" subtitle="">
        <div className="text-center py-20">
          <p className="text-muted-foreground">Không tìm thấy sinh viên</p>
          <Button variant="outline" className="mt-4" onClick={() => navigate(-1)}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Quay lại
          </Button>
        </div>
      </AppLayout>
    );
  }

  const p = detail.profile;
  const gpa4 = p.gpa_4 ?? 0;
  const isAtRisk = gpa4 < 1.0 || p.academic_status === 'Cảnh báo';

  return (
    <AppLayout title="Chi tiết sinh viên" subtitle="Hồ sơ tổng hợp sinh viên">
      <div className="space-y-6">
        <Button variant="outline" size="sm" onClick={() => navigate(-1)}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          Quay lại
        </Button>

        {/* Header */}
        <Card>
          <CardContent className="p-6">
            <div className="flex flex-col md:flex-row gap-6">
              <Avatar className="h-24 w-24">
                <AvatarFallback className="bg-primary text-primary-foreground text-2xl">
                  {p.full_name.split(' ').slice(-2).map((n: string) => n[0]).join('')}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1">
                <div className="flex items-start justify-between">
                  <div>
                    <h2 className="text-2xl font-bold">{p.full_name}</h2>
                    <p className="text-muted-foreground">{p.student_code} • {p.class_code || p.cohort}</p>
                    {isAtRisk && (
                      <Badge className="mt-2 bg-destructive/10 text-destructive">
                        <AlertTriangle className="h-3 w-3 mr-1" />
                        SV nguy cơ
                      </Badge>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <Button variant="outline" onClick={() => navigate(`/advisor/academic-prediction?student_code=${encodeURIComponent(p.student_code)}`)}>
                      <BarChart3 className="mr-2 h-4 w-4" />
                      Dự báo AI
                    </Button>
                    <Button onClick={handleAdvise}>
                      <MessageCircle className="mr-2 h-4 w-4" />
                      Tư vấn
                    </Button>
                  </div>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-4">
                  <div className="flex items-center gap-2 text-sm">
                    <Mail className="h-4 w-4 text-muted-foreground" />
                    {p.email}
                  </div>
                  {p.phone && (
                    <div className="flex items-center gap-2 text-sm">
                      <Phone className="h-4 w-4 text-muted-foreground" />
                      {p.phone}
                    </div>
                  )}
                  <div className="flex items-center gap-2 text-sm">
                    <BookOpen className="h-4 w-4 text-muted-foreground" />
                    {p.major}
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Stats */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className={`rounded-lg p-3 ${isAtRisk ? 'bg-destructive/10' : 'bg-primary/10'}`}>
                  <GraduationCap className={`h-5 w-5 ${isAtRisk ? 'text-destructive' : 'text-primary'}`} />
                </div>
                <div>
                  <p className={`text-2xl font-bold ${isAtRisk ? 'text-destructive' : ''}`}>
                    {p.gpa_10?.toFixed(2) ?? '—'}
                  </p>
                  <p className="text-xs text-muted-foreground">GPA tích lũy (hệ 10)</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-yellow-100 p-3">
                  <BookOpen className="h-5 w-5 text-yellow-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{p.credits_earned}</p>
                  <p className="text-xs text-muted-foreground">Tín chỉ tích lũy</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-blue-100 p-3">
                  <User className="h-5 w-5 text-blue-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{detail.enrollments_count}</p>
                  <p className="text-xs text-muted-foreground">Môn đang học</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className={`rounded-lg p-3 ${isAtRisk ? 'bg-destructive/10' : 'bg-green-100'}`}>
                  <Calendar className={`h-5 w-5 ${isAtRisk ? 'text-destructive' : 'text-green-600'}`} />
                </div>
                <div>
                  <p className={`text-sm font-bold ${isAtRisk ? 'text-destructive' : 'text-green-700'}`}>
                    {p.academic_status || 'Bình thường'}
                  </p>
                  <p className="text-xs text-muted-foreground">Trạng thái học vụ</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <Tabs defaultValue="info" onValueChange={handleTabChange}>
          <TabsList>
            <TabsTrigger value="info">Thông tin</TabsTrigger>
            <TabsTrigger value="history">Lịch sử tư vấn ({history.length})</TabsTrigger>
            <TabsTrigger value="chat">Nhắn tin</TabsTrigger>
          </TabsList>

          <TabsContent value="info" className="mt-4">
            <Card>
              <CardContent className="p-6 grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-muted-foreground">Mã sinh viên</p>
                  <p className="font-medium">{p.student_code}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Email</p>
                  <p className="font-medium">{p.email}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Ngành học</p>
                  <p className="font-medium">{p.major}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Khóa</p>
                  <p className="font-medium">{p.cohort}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">GPA hệ 4</p>
                  <p className="font-medium">{p.gpa_4?.toFixed(2) ?? '—'}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Số môn đã học</p>
                  <p className="font-medium">{detail.grades_count}</p>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="history" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <MessageCircle className="h-5 w-5 text-primary" />
                  Lịch sử tư vấn
                </CardTitle>
              </CardHeader>
              <CardContent>
                {history.length === 0 ? (
                  <p className="text-muted-foreground text-center py-6">Chưa có buổi tư vấn nào</p>
                ) : (
                  <div className="space-y-4">
                    {history.map((session) => (
                      <div key={session.id} className="flex gap-4 pb-4 border-b last:border-0">
                        <div className="rounded-lg bg-primary/10 p-2 h-fit">
                          <MessageCircle className="h-4 w-4 text-primary" />
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <Badge variant="outline">{session.topic}</Badge>
                            <span className="text-sm text-muted-foreground">
                              {new Date(session.created_at).toLocaleDateString('vi-VN')}
                            </span>
                          </div>
                          {session.summary && (
                            <p className="text-sm mt-1">{session.summary}</p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* ─── Chat Tab ─── */}
          <TabsContent value="chat" className="mt-4">
            <Card className="flex flex-col" style={{ height: '60vh' }}>
              <CardHeader className="py-3 border-b shrink-0">
                <CardTitle className="flex items-center gap-2 text-base">
                  <MessageCircle className="h-5 w-5 text-primary" />
                  Nhắn tin với {detail?.profile?.full_name || 'sinh viên'}
                </CardTitle>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto p-4 space-y-3">
                {chatLoading ? (
                  <div className="flex justify-center py-8"><Loader2 className="h-5 w-5 animate-spin" /></div>
                ) : chatMessages.length === 0 ? (
                  <p className="text-center text-muted-foreground py-8">Chưa có tin nhắn nào</p>
                ) : (
                  chatMessages.map(msg => {
                    const isMine = String(msg.sender_id) === user?.id;
                    return (
                      <div key={msg.id} className={`flex ${isMine ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[72%] px-4 py-2 rounded-2xl text-sm shadow-sm ${isMine ? 'bg-primary text-primary-foreground rounded-br-sm' : 'bg-muted rounded-bl-sm'}`}>
                          <p className="whitespace-pre-wrap">{msg.content}</p>
                          <p className={`text-[11px] mt-1 ${isMine ? 'text-primary-foreground/70' : 'text-muted-foreground'}`}>
                            {new Date(msg.created_at).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
                          </p>
                        </div>
                      </div>
                    );
                  })
                )}
                <div ref={chatEndRef} />
              </CardContent>
              <div className="p-3 border-t shrink-0 flex gap-2">
                <textarea
                  className="flex-1 resize-none rounded-lg border px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary bg-background"
                  rows={2}
                  placeholder="Nhập tin nhắn..."
                  value={chatInput}
                  onChange={e => setChatInput(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSendChat(); }
                  }}
                />
                <Button size="icon" className="self-end" onClick={handleSendChat} disabled={!chatInput.trim() || chatSending || !studentUserId}>
                  {chatSending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                </Button>
              </div>
            </Card>
          </TabsContent>

        </Tabs>
      </div>
    </AppLayout>
  );
}
