import { useEffect, useMemo, useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Bell, Send, Users, Calendar, Loader2, Mail, Edit2, Trash2, Save, X } from 'lucide-react';
import { toast } from 'sonner';
import { lecturerService, notificationService, NotificationTargetRole, GlobalNotification } from '@/services';

export default function LecturerNotifications() {
  const [sections, setSections] = useState<{ id: number; code: string; course_id: number; course?: { name: string } | null }[]>([]);
  const [selectedSection, setSelectedSection] = useState<string>('');
  const [sectionStudents, setSectionStudents] = useState<number[]>([]);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [targetRole, setTargetRole] = useState<NotificationTargetRole>('student');
  const [sendEmail, setSendEmail] = useState(true);
  const [recentNotifications, setRecentNotifications] = useState<GlobalNotification[]>([]);
  const [loadingSections, setLoadingSections] = useState(true);
  const [sending, setSending] = useState(false);
  const [loadingRecent, setLoadingRecent] = useState(true);

  // Edit/delete state
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [editContent, setEditContent] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const fetchSentNotifications = async () => {
    setLoadingRecent(true);
    try {
      const sentData = await notificationService.getSentNotifications();
      setRecentNotifications(sentData.slice(0, 10));
    } catch (error) {
      console.error('Failed to load sent notifications', error);
    } finally {
      setLoadingRecent(false);
    }
  };

  useEffect(() => {
    const fetchData = async () => {
      setLoadingSections(true);
      try {
        const sectionsData = await lecturerService.getSections();
        setSections(sectionsData);
      } catch (error) {
        console.error('Failed to load sections', error);
      } finally {
        setLoadingSections(false);
      }
    };
    fetchData();
    fetchSentNotifications();
  }, []);

  useEffect(() => {
    if (!selectedSection) {
      setSectionStudents([]);
      return;
    }
    const section = sections.find((s) => `${s.id}` === selectedSection);
    if (!section) return;
    lecturerService.getSectionStudents(section.id)
      .then((students) => setSectionStudents(students.map((s) => s.student_id)))
      .catch((error) => {
        console.error('Failed to fetch students', error);
        toast.error('Không thể tải danh sách sinh viên của lớp');
      });
  }, [selectedSection, sections]);

  const recipientSummary = useMemo(() => {
    if (sectionStudents.length > 0) {
      return `${sectionStudents.length} sinh viên trong lớp đã chọn`;
    }
    if (targetRole === 'student') return 'Toàn bộ sinh viên';
    if (targetRole === 'lecturer') return 'Tất cả giảng viên';
    if (targetRole === 'advisor') return 'Tất cả cố vấn học tập';
    if (targetRole === 'staff') return 'Toàn bộ giáo vụ';
    if (targetRole === 'admin') return 'Quản trị viên hệ thống';
    return '';
  }, [sectionStudents.length, targetRole]);

  const handleSend = async () => {
    if (!title.trim() || !content.trim()) {
      toast.error('Vui lòng nhập tiêu đề và nội dung');
      return;
    }

    const payload = {
      title,
      content,
      notification_type: 'announcement',
      target_role: targetRole,
      recipient_ids: sectionStudents.length ? sectionStudents : undefined,
      send_email: sendEmail,
    };

    setSending(true);
    try {
      await notificationService.sendNotification(payload);
      toast.success('Đã gửi thông báo thành công!');
      setTitle('');
      setContent('');
      setSelectedSection('');
      setSectionStudents([]);
      fetchSentNotifications();
    } catch (error) {
      console.error('Failed to send notification', error);
      toast.error('Gửi thông báo thất bại');
    } finally {
      setSending(false);
    }
  };

  const startEdit = (n: GlobalNotification) => {
    setEditingId(n.id);
    setEditTitle(n.title);
    setEditContent(n.content);
  };

  const handleSaveEdit = async (id: number) => {
    if (!editTitle.trim() || !editContent.trim()) {
      toast.error('Tiêu đề và nội dung không được để trống');
      return;
    }
    setSavingEdit(true);
    try {
      await notificationService.updateNotification(id, { title: editTitle, content: editContent });
      toast.success('Đã cập nhật thông báo');
      setEditingId(null);
      fetchSentNotifications();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Cập nhật thất bại');
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Bạn có chắc muốn xóa thông báo này không?')) return;
    setDeletingId(id);
    try {
      await notificationService.deleteNotification(id);
      toast.success('Đã xóa thông báo');
      fetchSentNotifications();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Xóa thất bại');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <AppLayout title="Gửi thông báo" subtitle="Gửi thông báo cho sinh viên hoặc role khác trong trường">
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Send className="h-5 w-5 text-primary" />
              Tạo thông báo mới
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <label className="text-sm font-medium">Gửi đến role</label>
                <Select value={targetRole} onValueChange={(value: NotificationTargetRole) => setTargetRole(value)}>
                  <SelectTrigger>
                    <SelectValue placeholder="Chọn role nhận" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="student">Sinh viên</SelectItem>
                    <SelectItem value="lecturer">Giảng viên</SelectItem>
                    <SelectItem value="advisor">Cố vấn học tập</SelectItem>
                    <SelectItem value="staff">Giáo vụ</SelectItem>
                    <SelectItem value="admin">Quản trị viên</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Lọc theo lớp học phần (tuỳ chọn)</label>
                <Select value={selectedSection} onValueChange={setSelectedSection} disabled={loadingSections || targetRole !== 'student'}>
                  <SelectTrigger>
                    <SelectValue placeholder={targetRole === 'student' ? 'Chọn lớp học phần' : 'Chỉ dùng cho sinh viên'} />
                  </SelectTrigger>
                  <SelectContent>
                    {sections.map((section) => (
                      <SelectItem key={section.id} value={`${section.id}`}>
                        {section.code} - {section.course?.name || 'N/A'}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Tiêu đề</label>
              <Input
                placeholder="Nhập tiêu đề thông báo..."
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Nội dung</label>
              <Textarea
                placeholder="Nhập nội dung thông báo..."
                rows={6}
                value={content}
                onChange={(e) => setContent(e.target.value)}
              />
            </div>
            <div className="flex justify-between items-center pt-4 text-sm text-muted-foreground">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4" />
                {recipientSummary}
              </div>
              <div className="flex items-center gap-3">
                <label className="flex items-center gap-2 text-xs font-medium">
                  <input
                    type="checkbox"
                    className="rounded border border-muted bg-background text-primary focus-visible:ring-primary"
                    checked={sendEmail}
                    onChange={(e) => setSendEmail(e.target.checked)}
                  />
                  <span className="flex items-center gap-1 text-muted-foreground">
                    <Mail className="h-3 w-3" />
                    Gửi qua email
                  </span>
                </label>
                <Button onClick={handleSend} disabled={sending}>
                  {sending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
                  Gửi thông báo
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-primary" />
              Thông báo nhận được gần đây
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loadingRecent ? (
              <div className="flex items-center justify-center py-6 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Đang tải thông báo...
              </div>
            ) : (
              <div className="space-y-4">
                {recentNotifications.length === 0 ? (
                  <p className="text-center text-muted-foreground py-4">Chưa có thông báo nào</p>
                ) : (
                  recentNotifications.map((notification) => (
                    <div
                      key={notification.id}
                      className="pb-3 border-b last:border-0 last:pb-0"
                    >
                      {editingId === notification.id ? (
                        <div className="space-y-2">
                          <Input
                            value={editTitle}
                            onChange={e => setEditTitle(e.target.value)}
                            placeholder="Tiêu đề"
                          />
                          <Textarea
                            value={editContent}
                            onChange={e => setEditContent(e.target.value)}
                            rows={3}
                            placeholder="Nội dung"
                          />
                          <div className="flex gap-2 justify-end">
                            <Button size="sm" onClick={() => handleSaveEdit(notification.id)} disabled={savingEdit}>
                              {savingEdit ? <Loader2 className="h-3 w-3 animate-spin" /> : <Save className="h-3 w-3 mr-1" />}
                              Lưu
                            </Button>
                            <Button size="sm" variant="ghost" onClick={() => setEditingId(null)}>
                              <X className="h-3 w-3 mr-1" />Huỷ
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <div className="flex items-start gap-3">
                          <div className="rounded-lg bg-primary/10 p-2 shrink-0">
                            <Bell className="h-4 w-4 text-primary" />
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="font-medium text-sm">{notification.title}</p>
                            <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">{notification.content}</p>
                            <p className="text-xs text-muted-foreground mt-1 flex items-center gap-2">
                              <span className="flex items-center gap-1">
                                <Calendar className="h-3 w-3" />
                                {new Date(notification.created_at).toLocaleString('vi-VN')}
                              </span>
                              {notification.recipient_count != null && (
                                <span className="flex items-center gap-1">
                                  <Users className="h-3 w-3" />
                                  {notification.recipient_count} người nhận
                                </span>
                              )}
                            </p>
                          </div>
                          <div className="flex gap-1 shrink-0">
                            <Button variant="ghost" size="icon" title="Chỉnh sửa" onClick={() => startEdit(notification)}>
                              <Edit2 className="h-3.5 w-3.5" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              title="Xóa"
                              disabled={deletingId === notification.id}
                              onClick={() => handleDelete(notification.id)}
                              className="text-destructive hover:text-destructive"
                            >
                              {deletingId === notification.id
                                ? <Loader2 className="h-3.5 w-3.5 animate-spin" />
                                : <Trash2 className="h-3.5 w-3.5" />
                              }
                            </Button>
                          </div>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
