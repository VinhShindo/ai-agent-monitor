import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Bell, Send, Loader2, Edit2, Trash2, Save, X, Calendar, Users } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { notificationService, advisorService, type AdvisedStudent } from '@/services';

export default function AdvisorNotifications() {
  const [students, setStudents] = useState<AdvisedStudent[]>([]);
  const [loadingStudents, setLoadingStudents] = useState(true);
  const [sending, setSending] = useState(false);

  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [mode, setMode] = useState<'all' | 'selected'>('all');

  // Sent notifications
  const [sentNotifications, setSentNotifications] = useState<Awaited<ReturnType<typeof notificationService.getSentNotifications>>>([]);
  const [loadingSent, setLoadingSent] = useState(true);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [editContent, setEditContent] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const fetchSent = async () => {
    setLoadingSent(true);
    try {
      setSentNotifications(await notificationService.getSentNotifications());
    } catch {
      // silently ignore
    } finally {
      setLoadingSent(false);
    }
  };

  useEffect(() => {
    const fetchStudents = async () => {
      setLoadingStudents(true);
      try {
        setStudents(await advisorService.getStudents());
      } catch {
        toast.error('Không thể tải danh sách sinh viên');
      } finally {
        setLoadingStudents(false);
      }
    };
    fetchStudents();
    fetchSent();
  }, []);

  const toggleStudent = (id: number) => {
    setSelectedIds((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]);
  };

  const handleSend = async () => {
    if (!title || !content) {
      toast.error('Vui lòng điền tiêu đề và nội dung');
      return;
    }
    if (mode === 'selected' && selectedIds.length === 0) {
      toast.error('Vui lòng chọn ít nhất một sinh viên');
      return;
    }
    setSending(true);
    try {
      await notificationService.sendNotification({
        title,
        content,
        notification_type: 'advisor',
        target_role: 'student',
        recipient_ids: mode === 'selected' ? selectedIds : undefined,
      });
      toast.success('Đã gửi thông báo thành công!');
      setTitle('');
      setContent('');
      setSelectedIds([]);
      fetchSent();
    } catch {
      toast.error('Gửi thông báo thất bại');
    } finally {
      setSending(false);
    }
  };

  const startEdit = (n: typeof sentNotifications[0]) => {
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
      fetchSent();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Cập nhật thất bại');
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Bạn có chắc muốn xóa thông báo này?')) return;
    setDeletingId(id);
    try {
      await notificationService.deleteNotification(id);
      toast.success('Đã xóa thông báo');
      fetchSent();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Xóa thất bại');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <AppLayout title="Gửi thông báo" subtitle="Gửi thông báo đến sinh viên trong lớp">
      <div className="max-w-3xl mx-auto space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-primary" />
              Soạn thông báo
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-5">
            {/* Recipient mode */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Người nhận</label>
              <div className="flex gap-3">
                <Button
                  size="sm"
                  variant={mode === 'all' ? 'default' : 'outline'}
                  onClick={() => { setMode('all'); setSelectedIds([]); }}
                >
                  Tất cả sinh viên ({students.length})
                </Button>
                <Button
                  size="sm"
                  variant={mode === 'selected' ? 'default' : 'outline'}
                  onClick={() => setMode('selected')}
                >
                  Chọn từng sinh viên
                </Button>
              </div>
            </div>

            {/* Student checkboxes when mode = selected */}
            {mode === 'selected' && (
              <div className="border rounded-lg p-3 max-h-48 overflow-y-auto space-y-2">
                {loadingStudents ? (
                  <div className="flex items-center justify-center py-4 text-muted-foreground">
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />Đang tải...
                  </div>
                ) : students.map((s) => (
                  <label key={s.id} className="flex items-center gap-2 cursor-pointer text-sm hover:bg-muted/50 rounded p-1">
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(s.id)}
                      onChange={() => toggleStudent(s.id)}
                    />
                    <span>{s.full_name}</span>
                    <span className="text-muted-foreground">({s.student_code})</span>
                    {s.academic_status && s.academic_status !== 'Bình thường' && (
                      <Badge className="ml-auto text-xs bg-yellow-100 text-yellow-700">{s.academic_status}</Badge>
                    )}
                  </label>
                ))}
              </div>
            )}

            <div className="space-y-2">
              <label className="text-sm font-medium">Tiêu đề</label>
              <Input placeholder="Nhập tiêu đề thông báo..." value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Nội dung</label>
              <Textarea placeholder="Nhập nội dung thông báo..." rows={5} value={content} onChange={(e) => setContent(e.target.value)} />
            </div>

            <div className="flex justify-end pt-2 border-t">
              <Button onClick={handleSend} disabled={sending || loadingStudents}>
                {sending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
                Gửi thông báo
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Sent notifications list with edit/delete */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-primary" />
              Thông báo đã gửi
            </CardTitle>
            <Button variant="outline" size="sm" onClick={fetchSent} disabled={loadingSent}>
              {loadingSent ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Làm mới'}
            </Button>
          </CardHeader>
          <CardContent>
            {loadingSent ? (
              <div className="flex items-center justify-center py-8 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />Đang tải...
              </div>
            ) : sentNotifications.length === 0 ? (
              <p className="text-center py-8 text-muted-foreground">Chưa có thông báo nào đã gửi</p>
            ) : (
              <div className="space-y-3">
                {sentNotifications.map(n => (
                  <div key={n.id} className="pb-3 border-b last:border-0 last:pb-0">
                    {editingId === n.id ? (
                      <div className="space-y-2">
                        <Input value={editTitle} onChange={e => setEditTitle(e.target.value)} placeholder="Tiêu đề" />
                        <Textarea value={editContent} onChange={e => setEditContent(e.target.value)} rows={3} placeholder="Nội dung" />
                        <div className="flex gap-2 justify-end">
                          <Button size="sm" onClick={() => handleSaveEdit(n.id)} disabled={savingEdit}>
                            {savingEdit ? <Loader2 className="h-3 w-3 animate-spin" /> : <Save className="h-3 w-3 mr-1" />}Lưu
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
                          <p className="font-medium text-sm">{n.title}</p>
                          <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">{n.content}</p>
                          <p className="text-xs text-muted-foreground mt-1 flex items-center gap-2">
                            <Calendar className="h-3 w-3" />
                            {new Date(n.created_at).toLocaleString('vi-VN')}
                            {n.recipient_count != null && (
                              <><Users className="h-3 w-3 ml-1" />{n.recipient_count} người nhận</>
                            )}
                          </p>
                        </div>
                        <div className="flex gap-1 shrink-0">
                          <Button variant="ghost" size="icon" title="Chỉnh sửa" onClick={() => startEdit(n)}>
                            <Edit2 className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            title="Xóa"
                            disabled={deletingId === n.id}
                            onClick={() => handleDelete(n.id)}
                            className="text-destructive hover:text-destructive"
                          >
                            {deletingId === n.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                          </Button>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
