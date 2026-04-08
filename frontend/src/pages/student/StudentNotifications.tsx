import { useEffect, useMemo, useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Bell,
  Calendar,
  GraduationCap,
  CreditCard,
  AlertTriangle,
  Info,
  CheckCircle2,
  ChevronRight,
  Loader2,
  Search,
} from 'lucide-react';
import { notificationService, GlobalNotification } from '@/services';
import { cn } from '@/lib/utils';

const typeConfig: Record<
  string,
  { icon: typeof AlertTriangle; badgeClass: string; label: string }
> = {
  important: { icon: AlertTriangle, badgeClass: 'bg-destructive/10 text-destructive', label: 'Quan trọng' },
  grade: { icon: GraduationCap, badgeClass: 'bg-green-100 text-green-700', label: 'Điểm số' },
  finance: { icon: CreditCard, badgeClass: 'bg-yellow-100 text-yellow-700', label: 'Tài chính' },
  info: { icon: Info, badgeClass: 'bg-blue-100 text-blue-700', label: 'Thông tin' },
  warning: { icon: AlertTriangle, badgeClass: 'bg-yellow-100 text-yellow-700', label: 'Cảnh báo' },
};

export default function StudentNotifications() {
  const [activeTab, setActiveTab] = useState<'all' | 'unread' | string>('all');
  const [notifications, setNotifications] = useState<GlobalNotification[]>([]);
  const [loading, setLoading] = useState(true);
  const [marking, setMarking] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    const fetchNotifications = async () => {
      setLoading(true);
      try {
        const data = await notificationService.getNotifications();
        setNotifications(data);
      } catch (error) {
        console.error('Failed to fetch notifications', error);
      } finally {
        setLoading(false);
      }
    };
    fetchNotifications();
  }, []);

  const unreadCount = useMemo(() => notifications.filter((n) => !n.is_read).length, [notifications]);

  const filteredNotifications = useMemo(() => {
    let list = notifications;
    if (activeTab === 'unread') list = list.filter((n) => !n.is_read);
    else if (activeTab !== 'all') list = list.filter((n) => n.notification_type === activeTab);
    if (searchTerm.trim()) {
      const q = searchTerm.toLowerCase();
      list = list.filter((n) => n.title.toLowerCase().includes(q) || n.content.toLowerCase().includes(q));
    }
    return list;
  }, [activeTab, notifications, searchTerm]);

  const handleMarkAllRead = async () => {
    if (!unreadCount) return;
    setMarking(true);
    try {
      await Promise.all(
        notifications.filter((n) => !n.is_read).map((n) => notificationService.markAsRead(n.id)),
      );
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch (error) {
      console.error('Failed to mark notifications as read', error);
    } finally {
      setMarking(false);
    }
  };

  const handleMarkSingleRead = async (notificationId: number) => {
    setNotifications((prev) => prev.map((n) => (n.id === notificationId ? { ...n, is_read: true } : n)));
    try {
      await notificationService.markAsRead(notificationId);
    } catch (error) {
      console.error('Failed to mark notification as read', error);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('vi-VN', {
      hour: '2-digit',
      minute: '2-digit',
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    });
  };

  const typeCounts = useMemo(() => {
    return notifications.reduce(
      (acc, notif) => {
        const key = notif.notification_type || 'info';
        acc[key] = (acc[key] || 0) + 1;
        return acc;
      },
      {} as Record<string, number>,
    );
  }, [notifications]);

  return (
    <AppLayout title="Thông báo" subtitle="Xem tất cả thông báo và cảnh báo">
      <div className="space-y-6">
        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <Bell className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{notifications.length}</p>
                  <p className="text-xs text-muted-foreground">Tổng thông báo</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-destructive/10 p-3">
                  <AlertTriangle className="h-5 w-5 text-destructive" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{unreadCount}</p>
                  <p className="text-xs text-muted-foreground">Chưa đọc</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-green-100 p-3">
                  <GraduationCap className="h-5 w-5 text-green-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{typeCounts.grade || 0}</p>
                  <p className="text-xs text-muted-foreground">Cập nhật điểm</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-yellow-100 p-3">
                  <CreditCard className="h-5 w-5 text-yellow-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{typeCounts.finance || 0}</p>
                  <p className="text-xs text-muted-foreground">Tài chính</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Notifications list */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between flex-wrap gap-3">
            <CardTitle>Danh sách thông báo</CardTitle>
            <div className="flex items-center gap-3">
              <div className="relative w-60">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Tìm thông báo..."
                  className="pl-9"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
              <Button variant="outline" size="sm" disabled={marking || unreadCount === 0} onClick={handleMarkAllRead}>
                {marking ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <CheckCircle2 className="mr-2 h-4 w-4" />}
                Đánh dấu tất cả đã đọc
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-10 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Đang tải thông báo...
              </div>
            ) : (
            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <TabsList>
                <TabsTrigger value="all">Tất cả</TabsTrigger>
                <TabsTrigger value="unread">
                  Chưa đọc
                  {unreadCount > 0 && (
                    <Badge className="ml-2 bg-destructive text-destructive-foreground">{unreadCount}</Badge>
                  )}
                </TabsTrigger>
                <TabsTrigger value="important">Quan trọng</TabsTrigger>
                <TabsTrigger value="grade">Điểm số</TabsTrigger>
                <TabsTrigger value="finance">Tài chính</TabsTrigger>
              </TabsList>

              <TabsContent value={activeTab} className="mt-4">
                <div className="space-y-3">
                  {filteredNotifications.length === 0 ? (
                    <p className="text-center text-muted-foreground py-6">Không có thông báo</p>
                  ) : (
                    filteredNotifications.map((notification) => {
                      const config = typeConfig[notification.notification_type || 'info'] || typeConfig.info;
                      const Icon = config.icon;
                      return (
                        <div
                          key={notification.id}
                          className={cn(
                            'flex items-start gap-4 p-4 rounded-lg border transition-colors hover:bg-muted/50',
                            !notification.is_read && 'bg-primary/5 border-primary/20',
                          )}
                        >
                          <div className={cn('rounded-lg p-2', config.badgeClass)}>
                            <Icon className="h-5 w-5" />
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-1">
                              <h4 className={cn('font-medium', !notification.is_read && 'font-semibold')}>
                                {notification.title}
                              </h4>
                              {!notification.is_read && <span className="w-2 h-2 rounded-full bg-primary" />}
                            </div>
                            <p className="text-sm text-muted-foreground line-clamp-2">{notification.content}</p>
                            <div className="flex items-center gap-2 mt-2 text-xs text-muted-foreground">
                              <Badge variant="outline" className="text-xs">
                                {config.label}
                              </Badge>
                              <span className="flex items-center gap-1">
                                <Calendar className="h-3 w-3" />
                                {formatDate(notification.created_at)}
                              </span>
                            </div>
                          </div>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleMarkSingleRead(notification.id)}
                            disabled={notification.is_read}
                          >
                            <ChevronRight className="h-4 w-4" />
                          </Button>
                        </div>
                      );
                    })
                  )}
                </div>
              </TabsContent>
            </Tabs>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
