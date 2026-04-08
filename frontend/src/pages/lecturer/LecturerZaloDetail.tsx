import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  Loader2,
  ArrowLeft,
  Users,
  MessageSquare,
  Calendar,
  Send,
  Plus,
  Sparkles,
  Trash2,
  Clock,
  CalendarDays,
  Bell
} from 'lucide-react';
import { zaloService, ZaloGroup, ZaloMember, ZaloMessage, ZaloEvent } from '@/services/zalo.service';
import { useToast } from '@/hooks/use-toast';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';

export default function LecturerZaloDetail() {
  const { groupId } = useParams<{ groupId: string }>();
  const navigate = useNavigate();
  const { toast } = useToast();

  const [group, setGroup] = useState<ZaloGroup | null>(null);
  const [members, setMembers] = useState<ZaloMember[]>([]);
  const [messages, setMessages] = useState<ZaloMessage[]>([]);
  const [events, setEvents] = useState<ZaloEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  // Message form
  const [newMessage, setNewMessage] = useState('');

  // Event form
  const [eventForm, setEventForm] = useState({
    title: '',
    event_type: 'deadline' as 'schedule' | 'deadline' | 'exam' | 'meeting',
    event_date: '',
    event_time: '',
    description: '',
    remind_before_minutes: 60,
    recurrence: 'once' as 'once' | 'daily' | 'weekly' | 'monthly'
  });
  const [eventDialogOpen, setEventDialogOpen] = useState(false);
  const [creatingEvent, setCreatingEvent] = useState(false);
  const [scanningEvents, setScanningEvents] = useState(false);

  // Ref for auto-scroll to bottom
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (groupId) {
      loadGroupData();
    }
  }, [groupId]);

  const loadGroupData = async () => {
    try {
      setLoading(true);
      const id = parseInt(groupId!);
      const [groupData, membersData, messagesData, eventsData] = await Promise.all([
        zaloService.getGroupDetail(id),
        zaloService.getGroupMembers(id),
        zaloService.getGroupMessages(id, 50, 0),
        zaloService.getGroupEvents(id, true)
      ]);
      setGroup(groupData);
      setMembers(membersData);
      setMessages(messagesData); // Keep original order (oldest first)
      setEvents(eventsData);
      
      // Scroll to bottom after loading messages
      setTimeout(scrollToBottom, 100);
    } catch (error: any) {
      toast({
        title: 'Lỗi',
        description: error.response?.data?.detail || 'Không thể tải dữ liệu',
        variant: 'destructive'
      });
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!newMessage.trim() || !groupId) return;

    try {
      setSending(true);
      await zaloService.sendMessage(parseInt(groupId), newMessage);
      
      // Add message to local state
      const newMsg: ZaloMessage = {
        id: Date.now(),
        sender_name: 'Bạn',
        content: newMessage,
        message_type: 'text',
        is_from_student: false,
        created_at: new Date().toISOString()
      };
      setMessages([...messages, newMsg]);
      setNewMessage('');
      
      // Scroll to bottom after sending
      setTimeout(scrollToBottom, 100);

      toast({
        title: 'Thành công',
        description: 'Đã gửi tin nhắn'
      });
    } catch (error: any) {
      toast({
        title: 'Lỗi',
        description: error.response?.data?.detail || 'Không thể gửi tin nhắn',
        variant: 'destructive'
      });
    } finally {
      setSending(false);
    }
  };

  const handleCreateEvent = async () => {
    if (!eventForm.title || !eventForm.event_date || !groupId) return;

    try {
      setCreatingEvent(true);
      await zaloService.createEvent(parseInt(groupId), eventForm);
      
      toast({
        title: 'Thành công',
        description: 'Đã tạo sự kiện mới'
      });

      // Reload events
      const eventsData = await zaloService.getGroupEvents(parseInt(groupId), true);
      setEvents(eventsData);

      // Reset form
      setEventForm({
        title: '',
        event_type: 'deadline',
        event_date: '',
        event_time: '',
        description: '',
        remind_before_minutes: 60,
        recurrence: 'once'
      });
      setEventDialogOpen(false);
    } catch (error: any) {
      toast({
        title: 'Lỗi',
        description: error.response?.data?.detail || 'Không thể tạo sự kiện',
        variant: 'destructive'
      });
    } finally {
      setCreatingEvent(false);
    }
  };

  const handleScanEvents = async () => {
    if (!groupId) return;

    try {
      setScanningEvents(true);
      
      toast({
        title: 'Đang quét...',
        description: 'AI đang phân tích tin nhắn để tìm lịch hẹn và deadline'
      });

      // Call AI to scan messages
      const result = await zaloService.scanGroupForEvents(parseInt(groupId));
      
      if (result.success && result.events_found > 0) {
        toast({
          title: 'Quét thành công!',
          description: `Đã tìm thấy và tạo ${result.events_found} sự kiện mới`
        });
        
        // Reload events
        const eventsData = await zaloService.getGroupEvents(parseInt(groupId), true);
        setEvents(eventsData);
      } else {
        toast({
          title: 'Hoàn thành',
          description: result.message || 'Không tìm thấy sự kiện mới'
        });
      }
      
    } catch (error: any) {
      toast({
        title: 'Lỗi',
        description: error.response?.data?.detail || 'Không thể quét sự kiện',
        variant: 'destructive'
      });
    } finally {
      setScanningEvents(false);
    }
  };

  const handleDeleteEvent = async (eventId: number) => {
    if (!groupId) return;
    
    if (!confirm('Bạn có chắc muốn xóa sự kiện này?')) return;

    try {
      await zaloService.deleteEvent(parseInt(groupId), eventId);
      
      toast({
        title: 'Thành công',
        description: 'Đã xóa sự kiện'
      });

      // Reload events
      const eventsData = await zaloService.getGroupEvents(parseInt(groupId), true);
      setEvents(eventsData);
    } catch (error: any) {
      toast({
        title: 'Lỗi',
        description: error.response?.data?.detail || 'Không thể xóa sự kiện',
        variant: 'destructive'
      });
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin" />
      </div>
    );
  }

  if (!group) {
    return (
      <div className="container mx-auto p-6">
        <p>Không tìm thấy nhóm</p>
      </div>
    );
  }

  const getEventTypeLabel = (type: string) => {
    const labels: Record<string, string> = {
      schedule: 'Lịch học',
      deadline: 'Deadline',
      exam: 'Thi',
      meeting: 'Họp'
    };
    return labels[type] || type;
  };

  const getEventTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      schedule: 'bg-blue-500',
      deadline: 'bg-red-500',
      exam: 'bg-orange-500',
      meeting: 'bg-green-500'
    };
    return colors[type] || 'bg-gray-500';
  };

  const formatRemindTime = (event: ZaloEvent) => {
    const minutes = event.remind_before_minutes || 60;
    const eventDate = new Date(event.event_date);
    
    // Calculate remind time
    const remindDate = new Date(eventDate);
    if (event.event_time) {
      const [hours, mins] = event.event_time.split(':');
      remindDate.setHours(parseInt(hours), parseInt(mins));
    } else {
      // Default to 23:59 if no time specified
      remindDate.setHours(23, 59);
    }
    remindDate.setMinutes(remindDate.getMinutes() - minutes);
    
    // Format time difference
    let timeText = '';
    if (minutes < 60) {
      timeText = `${minutes} phút trước`;
    } else if (minutes < 1440) {
      const hours = Math.floor(minutes / 60);
      timeText = `${hours} giờ trước`;
    } else {
      const days = Math.floor(minutes / 1440);
      timeText = `${days} ngày trước`;
    }
    
    return {
      remindDate,
      timeText
    };
  };

  return (
    <AppLayout 
      title={group?.name || 'Chi tiết nhóm'} 
      subtitle={`${group?.class_code || ''} • ${group?.member_count || 0} thành viên`}
      action={
        <Button variant="outline" onClick={() => navigate('/lecturer/zalo')}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Quay lại
        </Button>
      }
    >
      <div className="space-y-6">

      {/* Tabs */}
      <Tabs defaultValue="overview" className="w-full">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview">Tổng quan</TabsTrigger>
          <TabsTrigger value="chat">
            <MessageSquare className="h-4 w-4 mr-2" />
            Chat
          </TabsTrigger>
          <TabsTrigger value="members">
            <Users className="h-4 w-4 mr-2" />
            Thành viên
          </TabsTrigger>
          <TabsTrigger value="events">
            <Calendar className="h-4 w-4 mr-2" />
            Lịch hẹn
          </TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-6">
          <Card className="border-2">
            <CardHeader className="bg-gradient-to-r from-primary/5 to-primary/10">
              <CardTitle className="text-xl">Thông tin nhóm</CardTitle>
              <CardDescription>Chi tiết về nhóm Zalo và cấu hình</CardDescription>
            </CardHeader>
            <CardContent className="pt-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <div>
                    <Label className="text-sm font-semibold text-muted-foreground">Tên nhóm</Label>
                    <p className="text-base font-medium mt-1">{group.name}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-semibold text-muted-foreground">Mô tả</Label>
                    <p className="text-sm text-muted-foreground mt-1 leading-relaxed">
                      {group.description || 'Không có mô tả'}
                    </p>
                  </div>
                </div>
                
                <div className="space-y-4">
                  <div>
                    <Label className="text-sm font-semibold text-muted-foreground">Ngày tạo</Label>
                    <p className="text-base font-medium mt-1">
                      {new Date(group.created_at).toLocaleString('vi-VN', {
                        weekday: 'long',
                        day: '2-digit',
                        month: '2-digit',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </p>
                  </div>
                  <div>
                    <Label className="text-sm font-semibold text-muted-foreground">Zalo Group ID</Label>
                    <p className="text-sm font-mono text-muted-foreground mt-1">
                      {group.zalo_group_id}
                    </p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="border-l-4 border-l-blue-500 hover:shadow-lg transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-center gap-3">
                  <div className="h-12 w-12 rounded-full bg-blue-100 dark:bg-blue-900/20 flex items-center justify-center">
                    <Users className="h-6 w-6 text-blue-600 dark:text-blue-400" />
                  </div>
                  <CardTitle className="text-sm font-medium text-muted-foreground">Thành viên</CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-4xl font-bold text-blue-600 dark:text-blue-400">{members.length}</p>
                <p className="text-xs text-muted-foreground mt-2">Sinh viên trong nhóm</p>
              </CardContent>
            </Card>
            
            <Card className="border-l-4 border-l-purple-500 hover:shadow-lg transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-center gap-3">
                  <div className="h-12 w-12 rounded-full bg-purple-100 dark:bg-purple-900/20 flex items-center justify-center">
                    <MessageSquare className="h-6 w-6 text-purple-600 dark:text-purple-400" />
                  </div>
                  <CardTitle className="text-sm font-medium text-muted-foreground">Tin nhắn</CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-4xl font-bold text-purple-600 dark:text-purple-400">{messages.length}</p>
                <p className="text-xs text-muted-foreground mt-2">Tin nhắn đã trao đổi</p>
              </CardContent>
            </Card>
            
            <Card className="border-l-4 border-l-orange-500 hover:shadow-lg transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-center gap-3">
                  <div className="h-12 w-12 rounded-full bg-orange-100 dark:bg-orange-900/20 flex items-center justify-center">
                    <Calendar className="h-6 w-6 text-orange-600 dark:text-orange-400" />
                  </div>
                  <CardTitle className="text-sm font-medium text-muted-foreground">Sự kiện</CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-4xl font-bold text-orange-600 dark:text-orange-400">{events.length}</p>
                <p className="text-xs text-muted-foreground mt-2">Lịch hẹn sắp tới</p>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Chat Tab */}
        <TabsContent value="chat" className="space-y-0">
          <Card className="border-0 shadow-none">
            <CardContent className="p-0">
              <div className="flex flex-col h-[600px]">
                {/* Messages Container */}
                <div className="flex-1 overflow-y-auto p-6 space-y-4 bg-slate-50 dark:bg-slate-900">
                  {messages.length === 0 ? (
                    <div className="flex items-center justify-center h-full">
                      <div className="text-center">
                        <MessageSquare className="h-16 w-16 text-muted-foreground mx-auto mb-3 opacity-50" />
                        <p className="text-muted-foreground text-lg">Chưa có tin nhắn nào</p>
                        <p className="text-muted-foreground text-sm mt-1">Hãy gửi tin nhắn đầu tiên</p>
                      </div>
                    </div>
                  ) : (
                    <>
                      {messages.map((msg) => (
                        <div
                          key={msg.id}
                          className={`flex ${msg.is_from_student ? 'justify-start' : 'justify-end'} animate-in fade-in slide-in-from-bottom-2 duration-300`}
                        >
                          <div className={`flex flex-col ${msg.is_from_student ? 'items-start' : 'items-end'} max-w-[75%]`}>
                            <span className="text-xs text-muted-foreground mb-1 px-1">
                              {msg.sender_name}
                            </span>
                            <div
                              className={`rounded-2xl px-4 py-3 ${
                                msg.is_from_student
                                  ? 'bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm'
                                  : 'bg-blue-600 text-white shadow-md'
                              }`}
                            >
                              <p className="text-[15px] leading-relaxed whitespace-pre-wrap break-words">
                                {msg.content}
                              </p>
                            </div>
                            <span className="text-xs text-muted-foreground mt-1 px-1">
                              {new Date(msg.created_at).toLocaleTimeString('vi-VN', {
                                hour: '2-digit',
                                minute: '2-digit'
                              })}
                            </span>
                          </div>
                        </div>
                      ))}
                      <div ref={messagesEndRef} />
                    </>
                  )}
                </div>

                {/* Input Area */}
                <div className="border-t bg-white dark:bg-slate-950 p-4">
                  <div className="flex gap-3 items-end">
                    <Textarea
                      placeholder="Aa"
                      value={newMessage}
                      onChange={(e) => setNewMessage(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey) {
                          e.preventDefault();
                          handleSendMessage();
                        }
                      }}
                      className="flex-1 min-h-[44px] max-h-[120px] resize-none rounded-full px-4 py-3 text-[15px]"
                      rows={1}
                    />
                    <Button
                      onClick={handleSendMessage}
                      disabled={sending || !newMessage.trim()}
                      size="icon"
                      className="h-11 w-11 rounded-full shrink-0"
                    >
                      {sending ? (
                        <Loader2 className="h-5 w-5 animate-spin" />
                      ) : (
                        <Send className="h-5 w-5" />
                      )}
                    </Button>
                  </div>
                  <p className="text-xs text-muted-foreground mt-2 text-center">
                    Nhấn Enter để gửi, Shift + Enter để xuống dòng
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Members Tab */}
        <TabsContent value="members" className="space-y-4">
          <Card className="border-2">
            <CardHeader className="bg-gradient-to-r from-green-500/5 to-green-500/10">
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-xl">Danh sách thành viên</CardTitle>
                  <CardDescription className="mt-1">
                    {members.length} sinh viên trong nhóm
                  </CardDescription>
                </div>
                <div className="h-12 w-12 rounded-full bg-green-100 dark:bg-green-900/20 flex items-center justify-center">
                  <Users className="h-6 w-6 text-green-600 dark:text-green-400" />
                </div>
              </div>
            </CardHeader>
            <CardContent className="pt-6">
              {members.length === 0 ? (
                <div className="text-center py-12">
                  <Users className="h-16 w-16 text-muted-foreground mx-auto mb-4 opacity-50" />
                  <p className="text-muted-foreground">Chưa có thành viên nào</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {members.map((member) => (
                    <div
                      key={member.id}
                      className="flex items-center gap-4 p-4 border-2 rounded-xl hover:shadow-md hover:border-primary/50 transition-all duration-200"
                    >
                      <div className="h-12 w-12 rounded-full bg-gradient-to-br from-primary/20 to-primary/10 flex items-center justify-center flex-shrink-0">
                        <span className="text-lg font-bold text-primary">
                          {member.full_name.charAt(0).toUpperCase()}
                        </span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-base truncate">{member.full_name}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <p className="text-sm text-muted-foreground font-mono">
                            {member.student_code}
                          </p>
                          {member.zalo_phone && (
                            <>
                              <span className="text-muted-foreground">•</span>
                              <p className="text-sm text-muted-foreground">
                                {member.zalo_phone}
                              </p>
                            </>
                          )}
                        </div>
                      </div>
                      <Badge variant={member.role === 'admin' ? 'default' : 'outline'} className="flex-shrink-0">
                        {member.role === 'admin' ? 'Quản trị' : 'Thành viên'}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Events Tab */}
        <TabsContent value="events" className="space-y-4">
          <Card className="border-2">
            <CardHeader className="bg-gradient-to-r from-orange-500/5 to-orange-500/10">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div className="h-12 w-12 rounded-full bg-orange-100 dark:bg-orange-900/20 flex items-center justify-center">
                    <Calendar className="h-6 w-6 text-orange-600 dark:text-orange-400" />
                  </div>
                  <div>
                    <CardTitle className="text-xl">Lịch hẹn & Deadline</CardTitle>
                    <CardDescription className="mt-1">
                      {events.length} sự kiện sắp tới
                    </CardDescription>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    onClick={handleScanEvents}
                    disabled={scanningEvents}
                    className="flex-1 sm:flex-none"
                  >
                    {scanningEvents ? (
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <Sparkles className="h-4 w-4 mr-2" />
                    )}
                    Quét AI
                  </Button>
                  <Dialog open={eventDialogOpen} onOpenChange={setEventDialogOpen}>
                    <DialogTrigger asChild>
                      <Button className="flex-1 sm:flex-none">
                        <Plus className="h-4 w-4 mr-2" />
                        Tạo sự kiện
                      </Button>
                    </DialogTrigger>
                  <DialogContent>
                    <DialogHeader>
                      <DialogTitle>Tạo sự kiện mới</DialogTitle>
                      <DialogDescription>
                        Tạo lịch hẹn hoặc deadline cho nhóm
                      </DialogDescription>
                    </DialogHeader>
                    <div className="space-y-4">
                      <div>
                        <Label>Tiêu đề *</Label>
                        <Input
                          value={eventForm.title}
                          onChange={(e) =>
                            setEventForm({ ...eventForm, title: e.target.value })
                          }
                          placeholder="Ví dụ: Nộp bài tập lớn"
                        />
                      </div>
                      
                      <div>
                        <Label>Loại sự kiện *</Label>
                        <Select
                          value={eventForm.event_type}
                          onValueChange={(value: any) =>
                            setEventForm({ ...eventForm, event_type: value })
                          }
                        >
                          <SelectTrigger>
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="schedule">Lịch học</SelectItem>
                            <SelectItem value="deadline">Deadline</SelectItem>
                            <SelectItem value="exam">Thi</SelectItem>
                            <SelectItem value="meeting">Họp</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                      
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <Label>Ngày *</Label>
                          <Input
                            type="date"
                            value={eventForm.event_date}
                            onChange={(e) =>
                              setEventForm({ ...eventForm, event_date: e.target.value })
                            }
                          />
                        </div>
                        <div>
                          <Label>Giờ</Label>
                          <Input
                            type="time"
                            value={eventForm.event_time}
                            onChange={(e) =>
                              setEventForm({ ...eventForm, event_time: e.target.value })
                            }
                          />
                        </div>
                      </div>
                      
                      <div>
                        <Label>Mô tả</Label>
                        <Textarea
                          value={eventForm.description}
                          onChange={(e) =>
                            setEventForm({ ...eventForm, description: e.target.value })
                          }
                          placeholder="Mô tả chi tiết về sự kiện"
                          rows={3}
                        />
                      </div>
                      
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <Label>Nhắc trước (phút) *</Label>
                          <Select
                            value={eventForm.remind_before_minutes.toString()}
                            onValueChange={(value) =>
                              setEventForm({
                                ...eventForm,
                                remind_before_minutes: parseInt(value)
                              })
                            }
                          >
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="15">15 phút trước</SelectItem>
                              <SelectItem value="30">30 phút trước</SelectItem>
                              <SelectItem value="60">1 giờ trước</SelectItem>
                              <SelectItem value="120">2 giờ trước</SelectItem>
                              <SelectItem value="360">6 giờ trước</SelectItem>
                              <SelectItem value="720">12 giờ trước</SelectItem>
                              <SelectItem value="1440">1 ngày trước</SelectItem>
                              <SelectItem value="2880">2 ngày trước</SelectItem>
                              <SelectItem value="10080">1 tuần trước</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        
                        <div>
                          <Label>Tần xuất *</Label>
                          <Select
                            value={eventForm.recurrence}
                            onValueChange={(value: any) =>
                              setEventForm({ ...eventForm, recurrence: value })
                            }
                          >
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="once">Một lần</SelectItem>
                              <SelectItem value="daily">Hàng ngày</SelectItem>
                              <SelectItem value="weekly">Hàng tuần</SelectItem>
                              <SelectItem value="monthly">Hàng tháng</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                    </div>
                    <DialogFooter>
                      <Button
                        variant="outline"
                        onClick={() => setEventDialogOpen(false)}
                      >
                        Hủy
                      </Button>
                      <Button onClick={handleCreateEvent} disabled={creatingEvent}>
                        {creatingEvent ? (
                          <Loader2 className="h-4 w-4 animate-spin mr-2" />
                        ) : null}
                        Tạo sự kiện
                      </Button>
                    </DialogFooter>
                  </DialogContent>
                </Dialog>
                </div>
              </div>
            </CardHeader>
            <CardContent className="pt-6">
              {events.length === 0 ? (
                <div className="text-center py-16">
                  <div className="h-20 w-20 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <Calendar className="h-10 w-10 text-muted-foreground" />
                  </div>
                  <h3 className="text-lg font-semibold mb-2">Chưa có sự kiện nào</h3>
                  <p className="text-muted-foreground mb-6">
                    Tạo sự kiện mới hoặc dùng AI để quét tin nhắn tự động
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  {events.map((event) => {
                    const remindInfo = formatRemindTime(event);
                    return (
                    <div
                      key={event.id}
                      className="group relative flex flex-col sm:flex-row items-start gap-4 p-6 border-2 rounded-2xl hover:shadow-xl hover:border-primary/40 transition-all duration-300 bg-gradient-to-br from-card to-card/50"
                    >
                      {/* Event Type Indicator */}
                      <div className={`flex-shrink-0 w-14 h-14 rounded-xl ${getEventTypeColor(event.event_type)} bg-opacity-15 flex items-center justify-center shadow-sm`}>
                        <div className={`w-4 h-4 rounded-full ${getEventTypeColor(event.event_type)} shadow-md`} />
                      </div>
                      
                      <div className="flex-1 min-w-0 w-full">
                        {/* Title and Badge */}
                        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-3">
                          <h4 className="font-bold text-lg leading-tight text-foreground">{event.title}</h4>
                          <Badge variant="outline" className="flex-shrink-0 font-medium w-fit">
                            {getEventTypeLabel(event.event_type)}
                          </Badge>
                        </div>
                        
                        {/* Event Date & Time */}
                        <div className="flex flex-wrap items-center gap-2 text-sm font-medium text-foreground/80 mb-2">
                          <div className="flex items-center gap-2">
                            <CalendarDays className="h-4 w-4 flex-shrink-0 text-primary" />
                            <span>
                              {new Date(event.event_date).toLocaleDateString('vi-VN', {
                                weekday: 'short',
                                day: '2-digit',
                                month: '2-digit',
                                year: 'numeric'
                              })}
                            </span>
                          </div>
                          {event.event_time && (
                            <div className="flex items-center gap-1">
                              <Clock className="h-3.5 w-3.5 text-primary" />
                              <span>{event.event_time}</span>
                            </div>
                          )}
                        </div>
                        
                        {/* Reminder Info */}
                        <div className="flex items-center gap-2 text-sm text-muted-foreground">
                          <Bell className="h-4 w-4 flex-shrink-0 text-amber-500" />
                          <span>
                            Nhắc lúc {remindInfo.remindDate.toLocaleString('vi-VN', {
                              day: '2-digit',
                              month: '2-digit',
                              hour: '2-digit',
                              minute: '2-digit'
                            })}
                            <span className="text-primary font-semibold ml-1.5">({remindInfo.timeText})</span>
                          </span>
                        </div>
                        
                        {/* Description */}
                        {event.description && (
                          <p className="text-sm text-muted-foreground line-clamp-2 mt-3 leading-relaxed">
                            {event.description}
                          </p>
                        )}
                      </div>
                      
                      {/* Delete Button */}
                      <Button
                        variant="ghost"
                        size="icon"
                        className="absolute top-4 right-4 h-9 w-9 opacity-0 group-hover:opacity-100 transition-all duration-200 text-muted-foreground hover:text-destructive hover:bg-destructive/10 hover:scale-110"
                        onClick={() => handleDeleteEvent(event.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  )})}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
      </div>
    </AppLayout>
  );
}
