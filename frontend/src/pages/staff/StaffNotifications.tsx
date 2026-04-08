import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Bell, Send, Loader2, RefreshCw } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { notificationService } from '@/services';
import type { Notification, UserRole } from '@/services/notification.service';

const TARGET_ROLES: { value: UserRole; label: string }[] = [
  { value: 'student', label: 'Tất cả sinh viên' },
  { value: 'lecturer', label: 'Tất cả giảng viên' },
  { value: 'advisor', label: 'Tất cả cố vấn' },
  { value: 'staff', label: 'Nhân viên phòng ban' },
  { value: 'admin', label: 'Quản trị viên' },
];

export default function StaffNotifications() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [targetRole, setTargetRole] = useState<UserRole>('student');

  const fetchNotifications = async () => {
    setLoading(true);
    try {
      setNotifications(await notificationService.getNotifications());
    } catch {
      toast.error('Không thể tải danh sách thông báo');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchNotifications(); }, []);

  const handleSend = async () => {
    if (!title || !content) {
      toast.error('Vui lòng nhập tiêu đề và nội dung');
      return;
    }
    setSending(true);
    try {
      await notificationService.sendNotification({
        title,
        content,
        notification_type: 'announcement',
        target_role: targetRole,
      });
      toast.success('Đã gửi thông báo thành công!');
      setTitle('');
      setContent('');
      fetchNotifications();
    } catch {
      toast.error('Gửi thông báo thất bại');
    } finally {
      setSending(false);
    }
  };

  return (
    <AppLayout title="Quản lý thông báo" subtitle="Gửi thông báo đến sinh viên và giảng viên">
      <div className="space-y-6">
        {/* Compose card */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-primary" />
              Soạn thông báo mới
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <label className="text-sm font-medium">Tiêu đề</label>
                <Input placeholder="Nhập tiêu đề thông báo..." value={title} onChange={(e) => setTitle(e.target.value)} />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Gửi đến</label>
                <Select value={targetRole} onValueChange={(v) => setTargetRole(v as UserRole)}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {TARGET_ROLES.map((r) => <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Nội dung</label>
              <Textarea placeholder="Nhập nội dung thông báo..." rows={4} value={content} onChange={(e) => setContent(e.target.value)} />
            </div>
            <div className="flex justify-end">
              <Button onClick={handleSend} disabled={sending}>
                {sending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
                Gửi ngay
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Recent notifications */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <CardTitle>Thông báo gần đây</CardTitle>
            <Button size="sm" variant="ghost" onClick={fetchNotifications} disabled={loading}>
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </Button>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-12 text-muted-foreground">
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />Đang tải...
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Tiêu đề</TableHead>
                    <TableHead>Loại</TableHead>
                    <TableHead>Thời gian</TableHead>
                    <TableHead>Đọc</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {notifications.map((n) => (
                    <TableRow key={n.id}>
                      <TableCell className="font-medium">{n.title}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className="text-xs">{n.notification_type ?? 'Thông báo'}</Badge>
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground">
                        {new Date(n.created_at).toLocaleString('vi-VN')}
                      </TableCell>
                      <TableCell>
                        {n.is_read ? (
                          <span className="text-xs text-green-600">Đã đọc</span>
                        ) : (
                          <span className="text-xs text-muted-foreground">Chưa đọc</span>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                  {notifications.length === 0 && (
                    <TableRow><TableCell colSpan={4} className="text-center text-muted-foreground">Chưa có thông báo</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
