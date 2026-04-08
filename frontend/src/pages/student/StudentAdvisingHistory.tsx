import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  MessageCircle, Bot, User, Calendar, ChevronRight, Clock, Loader2, Send, CalendarClock, MapPin, Video, X,
} from 'lucide-react';
import { useState, useEffect, useRef } from 'react';
import { studentService, type AdvisingSession } from '@/services';
import { messageService, type DirectMessage } from '@/services/message.service';
import { useAuth } from '@/contexts/AuthContext';
import { toast } from 'sonner';

const MEETING_TYPE_LABELS: Record<string, string> = {
  academic_advising: 'Tư vấn học tập',
  career_counseling: 'Hướng nghiệp',
  project_review: 'Đánh giá dự án',
  personal: 'Cá nhân',
  other: 'Khác',
};

const MEETING_STATUS_COLORS: Record<string, string> = {
  scheduled: 'bg-blue-100 text-blue-700',
  confirmed: 'bg-green-100 text-green-700',
  completed: 'bg-gray-100 text-gray-600',
  cancelled: 'bg-red-100 text-red-700',
  no_show: 'bg-orange-100 text-orange-700',
};

export default function StudentAdvisingHistory() {
  const [typeFilter, setTypeFilter] = useState('all');
  const { user } = useAuth();
  const [sessions, setSessions] = useState<AdvisingSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);
  const [topic, setTopic] = useState('');
  const [sending, setSending] = useState(false);

  // Schedule booking state
  const [scheduleData, setScheduleData] = useState<Awaited<ReturnType<typeof studentService.getAdvisorSchedule>> | null>(null);
  const [scheduleLoading, setScheduleLoading] = useState(false);
  const [scheduleError, setScheduleError] = useState<string | null>(null);
  const [selectedSlot, setSelectedSlot] = useState<{ schedule_id: number; date: string; start_time: string; day_name: string } | null>(null);
  const [bookTopic, setBookTopic] = useState('');
  const [bookType, setBookType] = useState('academic_advising');
  const [bookNotes, setBookNotes] = useState('');
  const [booking, setBooking] = useState(false);
  const [cancelling, setCancelling] = useState<number | null>(null);

  // Chat state
  const [advisorUserId, setAdvisorUserId] = useState<number | null>(null);
  const [advisorName, setAdvisorName] = useState<string>('CVHT');
  const [chatMessages, setChatMessages] = useState<DirectMessage[]>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatInput, setChatInput] = useState('');
  const [chatSending, setChatSending] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const chatPollingRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const data = await studentService.getAdvisingHistory();
        setSessions(data);
      } catch {
        toast.error('Không thể tải lịch sử tư vấn');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const fetchSchedule = async () => {
    setScheduleLoading(true);
    setScheduleError(null);
    try {
      const data = await studentService.getAdvisorSchedule();
      setScheduleData(data);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'Không thể tải lịch tư vấn của CVHT';
      setScheduleError(msg);
    } finally {
      setScheduleLoading(false);
    }
  };

  const loadChat = async (advisorId: number) => {
    setChatLoading(true);
    try {
      const msgs = await messageService.getMessages(advisorId);
      setChatMessages(msgs);
      setTimeout(() => chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }), 100);
    } catch {
      toast.error('Không thể tải tin nhắn');
    } finally {
      setChatLoading(false);
    }
  };

  const startChatPolling = (advisorId: number) => {
    if (chatPollingRef.current) clearInterval(chatPollingRef.current);
    chatPollingRef.current = setInterval(async () => {
      try {
        const msgs = await messageService.getMessages(advisorId);
        setChatMessages(msgs);
      } catch { /* ignore */ }
    }, 10000);
  };

  const handleTabChange = async (tab: string) => {
    if (tab === 'book' && !scheduleData && !scheduleLoading) {
      fetchSchedule();
    }
    if (tab === 'chat') {
      if (chatPollingRef.current) clearInterval(chatPollingRef.current);
      try {
        if (!advisorUserId) {
          const info = await studentService.getAdvisorUserId();
          setAdvisorUserId(info.advisor_user_id);
          setAdvisorName(info.advisor_name || 'CVHT');
          await loadChat(info.advisor_user_id);
          startChatPolling(info.advisor_user_id);
        } else {
          await loadChat(advisorUserId);
          startChatPolling(advisorUserId);
        }
      } catch {
        toast.error('Không tìm thấy thông tin CVHT');
      }
    } else if (chatPollingRef.current) {
      clearInterval(chatPollingRef.current);
    }
  };

  const handleSendChat = async () => {
    if (!chatInput.trim() || !advisorUserId || chatSending) return;
    const content = chatInput.trim();
    setChatInput('');
    setChatSending(true);
    try {
      const msg = await messageService.sendMessage(advisorUserId, content);
      setChatMessages(prev => [...prev, msg]);
      setTimeout(() => chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }), 100);
    } catch {
      toast.error('Gửi tin nhắn thất bại');
      setChatInput(content);
    } finally {
      setChatSending(false);
    }
  };

  const handleSend = async () => {
    if (!topic.trim()) return;
    setSending(true);
    try {
      const newSession = await studentService.sendAdvisingRequest(topic.trim());
      setSessions((prev) => [newSession, ...prev]);
      toast.success('Đã gửi yêu cầu tư vấn tới CVHT');
      setTopic('');
      setShowDialog(false);
    } catch {
      toast.error('Gửi yêu cầu thất bại');
    } finally {
      setSending(false);
    }
  };

  const handleBook = async () => {
    if (!selectedSlot || !bookTopic.trim()) return;
    setBooking(true);
    try {
      const res = await studentService.bookMeeting({
        schedule_id: selectedSlot.schedule_id,
        slot_date: selectedSlot.date,
        topic: bookTopic.trim(),
        meeting_type: bookType,
        student_notes: bookNotes.trim(),
      });
      toast.success(res.message);
      setSelectedSlot(null);
      setBookTopic('');
      setBookNotes('');
      fetchSchedule(); // refresh
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Đặt lịch thất bại');
    } finally {
      setBooking(false);
    }
  };

  const handleCancel = async (meetingId: number) => {
    setCancelling(meetingId);
    try {
      await studentService.cancelMeeting(meetingId);
      toast.success('Đã hủy lịch hẹn thành công');
      fetchSchedule();
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Hủy lịch thất bại');
    } finally {
      setCancelling(null);
    }
  };

  const aiCount = sessions.filter((s) => s.session_type === 'ai').length;
  const advisorCount = sessions.filter((s) => s.session_type !== 'ai').length;

  const filtered = sessions.filter((s) => {
    if (typeFilter === 'all') return true;
    if (typeFilter === 'ai') return s.session_type === 'ai';
    return s.session_type !== 'ai';
  });

  const availableSlots = scheduleData?.available_slots.filter((s) => !s.is_booked) ?? [];

  return (
    <AppLayout title="Tư vấn học tập" subtitle="Lịch sử tư vấn và đặt lịch hẹn với CVHT">
      <div className="space-y-6">
        {/* Stats */}
        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <MessageCircle className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{sessions.length}</p>
                  <p className="text-xs text-muted-foreground">Tổng buổi tư vấn</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-blue-100 p-3">
                  <Bot className="h-5 w-5 text-blue-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{aiCount}</p>
                  <p className="text-xs text-muted-foreground">Với AI Cố vấn</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-green-100 p-3">
                  <User className="h-5 w-5 text-green-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{advisorCount}</p>
                  <p className="text-xs text-muted-foreground">Với CVHT</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <Tabs defaultValue="history" onValueChange={handleTabChange}>
          <TabsList>
            <TabsTrigger value="history">Lịch sử tư vấn</TabsTrigger>
            <TabsTrigger value="book">Đặt lịch với CVHT</TabsTrigger>
            <TabsTrigger value="chat">Nhắn tin với CVHT</TabsTrigger>
          </TabsList>

          {/* ── Tab 1: History ── */}
          <TabsContent value="history">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Lịch sử chi tiết</CardTitle>
                <div className="flex items-center gap-3">
                  <Button onClick={() => setShowDialog(true)}>
                    <Send className="h-4 w-4 mr-2" />
                    Gửi yêu cầu tư vấn
                  </Button>
                  <Select value={typeFilter} onValueChange={setTypeFilter}>
                    <SelectTrigger className="w-[180px]">
                      <SelectValue placeholder="Lọc theo loại" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">Tất cả</SelectItem>
                      <SelectItem value="ai">AI Cố vấn</SelectItem>
                      <SelectItem value="advisor">CVHT</SelectItem>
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
                  <p className="text-center text-muted-foreground py-10">Chưa có lịch sử tư vấn</p>
                ) : (
                  <div className="space-y-4">
                    {filtered.map((session) => {
                      const isAI = session.session_type === 'ai';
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
                              <h4 className="font-semibold">{session.topic}</h4>
                              <Badge variant={isAI ? 'default' : 'secondary'}>{isAI ? 'AI' : 'CVHT'}</Badge>
                              <Badge variant="outline" className="text-xs">{session.status}</Badge>
                            </div>
                            {!isAI && session.advisor_name && (
                              <p className="text-sm text-muted-foreground">Cố vấn: {session.advisor_name}</p>
                            )}
                            {session.summary && (
                              <p className="text-sm text-muted-foreground mt-1">{session.summary}</p>
                            )}
                            <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
                              <span className="flex items-center gap-1">
                                <Calendar className="h-3 w-3" />
                                {new Date(session.created_at).toLocaleDateString('vi-VN')}
                              </span>
                              <span className="flex items-center gap-1">
                                <Clock className="h-3 w-3" />
                                {new Date(session.created_at).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
                              </span>
                            </div>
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
          </TabsContent>

          {/* ── Tab 2: Book ── */}
          <TabsContent value="book">
            <div className="space-y-4">
              {scheduleLoading && (
                <div className="flex items-center justify-center py-16 text-muted-foreground">
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                  Đang tải lịch tư vấn của CVHT...
                </div>
              )}

              {!scheduleLoading && scheduleError && (
                <Card>
                  <CardContent className="py-12 text-center text-muted-foreground">
                    <CalendarClock className="h-10 w-10 mx-auto mb-3 opacity-30" />
                    <p>{scheduleError}</p>
                  </CardContent>
                </Card>
              )}

              {!scheduleLoading && scheduleData && (
                <>
                  {/* Booked Meetings */}
                  {scheduleData.my_meetings.length > 0 && (
                    <Card>
                      <CardHeader>
                        <CardTitle className="text-base">Lịch hẹn của bạn với {scheduleData.advisor_name}</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-3">
                          {scheduleData.my_meetings.map((m) => (
                            <div key={m.meeting_id} className="flex items-center gap-4 p-3 rounded-lg border">
                              <div className="rounded-lg bg-primary/10 p-2">
                                <CalendarClock className="h-5 w-5 text-primary" />
                              </div>
                              <div className="flex-1">
                                <div className="flex items-center gap-2">
                                  <p className="font-medium">{m.topic}</p>
                                  <Badge className={MEETING_STATUS_COLORS[m.status] || 'bg-gray-100'}>
                                    {m.status === 'scheduled' ? 'Đã lên lịch' : m.status === 'confirmed' ? 'Đã xác nhận' : m.status === 'completed' ? 'Hoàn thành' : m.status === 'cancelled' ? 'Đã hủy' : m.status}
                                  </Badge>
                                </div>
                                <p className="text-sm text-muted-foreground">
                                  <Calendar className="inline h-3.5 w-3.5 mr-1" />{m.date} &nbsp;
                                  <Clock className="inline h-3.5 w-3.5 mr-1" />{m.start_time}–{m.end_time}
                                  {m.location && <span> &nbsp;<MapPin className="inline h-3.5 w-3.5 mr-1" />{m.location}</span>}
                                </p>
                              </div>
                              {(m.status === 'scheduled' || m.status === 'confirmed') && (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-destructive hover:text-destructive"
                                  disabled={cancelling === m.meeting_id}
                                  onClick={() => handleCancel(m.meeting_id)}
                                >
                                  {cancelling === m.meeting_id ? <Loader2 className="h-4 w-4 animate-spin" /> : <X className="h-4 w-4" />}
                                </Button>
                              )}
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  )}

                  {/* Available Slots */}
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-base">Khung giờ trống của {scheduleData.advisor_name}</CardTitle>
                    </CardHeader>
                    <CardContent>
                      {availableSlots.length === 0 ? (
                        <p className="text-center text-muted-foreground py-8">CVHT chưa có khung giờ trống trong 4 tuần tới</p>
                      ) : (
                        <div className="grid gap-3 md:grid-cols-2">
                          {availableSlots.map((slot, i) => (
                            <button
                              key={i}
                              type="button"
                              onClick={() => setSelectedSlot({ schedule_id: slot.schedule_id, date: slot.date, start_time: slot.start_time, day_name: slot.day_name })}
                              className={`text-left p-4 rounded-lg border transition-all hover:border-primary hover:bg-primary/5 ${selectedSlot?.date === slot.date && selectedSlot?.schedule_id === slot.schedule_id ? 'border-primary bg-primary/10 ring-1 ring-primary' : ''}`}
                            >
                              <div className="flex items-center gap-2 mb-1">
                                <Calendar className="h-4 w-4 text-primary" />
                                <span className="font-medium">{slot.day_name}, {new Date(slot.date).toLocaleDateString('vi-VN')}</span>
                              </div>
                              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                                <Clock className="h-3.5 w-3.5" />
                                {slot.start_time} – {slot.end_time} ({slot.slot_duration} phút)
                              </div>
                              {slot.location && (
                                <div className="flex items-center gap-2 text-sm text-muted-foreground mt-1">
                                  {slot.meeting_mode === 'online' ? <Video className="h-3.5 w-3.5" /> : <MapPin className="h-3.5 w-3.5" />}
                                  {slot.location}
                                </div>
                              )}
                            </button>
                          ))}
                        </div>
                      )}
                    </CardContent>
                  </Card>

                  {/* Booking Form */}
                  {selectedSlot && (
                    <Card className="border-primary">
                      <CardHeader>
                        <CardTitle className="text-base text-primary">
                          Đặt lịch: {selectedSlot.day_name}, {new Date(selectedSlot.date).toLocaleDateString('vi-VN')} lúc {selectedSlot.start_time}
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        <div>
                          <label className="text-sm font-medium mb-1 block">Chủ đề buổi gặp *</label>
                          <Textarea
                            placeholder="Mô tả ngắn gọn nội dung bạn muốn trao đổi..."
                            value={bookTopic}
                            onChange={(e) => setBookTopic(e.target.value)}
                            rows={2}
                          />
                        </div>
                        <div>
                          <label className="text-sm font-medium mb-1 block">Loại tư vấn</label>
                          <Select value={bookType} onValueChange={setBookType}>
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              {Object.entries(MEETING_TYPE_LABELS).map(([v, l]) => (
                                <SelectItem key={v} value={v}>{l}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <label className="text-sm font-medium mb-1 block">Ghi chú thêm</label>
                          <Textarea
                            placeholder="Câu hỏi cụ thể hoặc thông tin thêm (không bắt buộc)..."
                            value={bookNotes}
                            onChange={(e) => setBookNotes(e.target.value)}
                            rows={2}
                          />
                        </div>
                        <div className="flex gap-2">
                          <Button className="flex-1" disabled={!bookTopic.trim() || booking} onClick={handleBook}>
                            {booking ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <CalendarClock className="h-4 w-4 mr-2" />}
                            Xác nhận đặt lịch
                          </Button>
                          <Button variant="outline" onClick={() => setSelectedSlot(null)}>
                            Hủy chọn
                          </Button>
                        </div>
                      </CardContent>
                    </Card>
                  )}
                </>
              )}
            </div>
          </TabsContent>

          {/* ─── TAB: Nhắn tin với CVHT ─── */}
          <TabsContent value="chat" className="mt-4">
            <Card className="flex flex-col" style={{ height: '65vh' }}>
              <CardHeader className="py-3 border-b shrink-0">
                <CardTitle className="flex items-center gap-2 text-base">
                  <MessageCircle className="h-5 w-5 text-primary" />
                  Nhắn tin với {advisorName}
                </CardTitle>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto p-4 space-y-3">
                {chatLoading ? (
                  <div className="flex justify-center py-8"><Loader2 className="h-5 w-5 animate-spin" /></div>
                ) : chatMessages.length === 0 ? (
                  <p className="text-center text-muted-foreground py-8">Chưa có tin nhắn nào. Hãy bắt đầu cuộc trò chuyện!</p>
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
                <Button size="icon" className="self-end" onClick={handleSendChat} disabled={!chatInput.trim() || chatSending || !advisorUserId}>
                  {chatSending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                </Button>
              </div>
            </Card>
          </TabsContent>

        </Tabs>
      </div>

      {/* Dialog gửi yêu cầu tư vấn */}
      <Dialog open={showDialog} onOpenChange={setShowDialog}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Gửi yêu cầu tư vấn tới CVHT</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <p className="text-sm text-muted-foreground">
              Nhập nội dung bạn muốn trao đổi với Cố vấn học tập. CVHT sẽ liên hệ lại với bạn sớm nhất.
            </p>
            <Textarea
              placeholder="Ví dụ: Em muốn hỏi về kế hoạch học tập học kỳ tới..."
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              rows={4}
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowDialog(false)} disabled={sending}>
              Hủy
            </Button>
            <Button onClick={handleSend} disabled={!topic.trim() || sending}>
              {sending ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Send className="h-4 w-4 mr-2" />}
              Gửi yêu cầu
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
