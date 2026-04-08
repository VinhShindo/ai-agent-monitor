import { ReactNode, useState, useEffect, useRef } from 'react';
import { SidebarProvider, SidebarTrigger, SidebarInset } from '@/components/ui/sidebar';
import { AppSidebar } from './AppSidebar';
import { useAuth } from '@/contexts/AuthContext';
import { Navigate, Link } from 'react-router-dom';
import { Bell, Search, Moon, Sun, Check, ExternalLink } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbList,
  BreadcrumbPage,
} from '@/components/ui/breadcrumb';
import { Separator } from '@/components/ui/separator';
import { notificationService, Notification } from '@/services/notification.service';
import { useTheme } from '@/contexts/ThemeContext';
import { toast } from 'sonner';
import { FloatingChatbot } from '@/components/FloatingChatbot';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { ScrollArea } from '@/components/ui/scroll-area';
import { cn } from '@/lib/utils';
import { formatDistanceToNow } from 'date-fns';
import { vi } from 'date-fns/locale';

interface AppLayoutProps {
  children: ReactNode;
  title: string;
  subtitle?: string;
  action?: ReactNode;
}

export function AppLayout({ children, title, subtitle, action }: AppLayoutProps) {
  const { isAuthenticated, user, loading } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [isNotificationsOpen, setIsNotificationsOpen] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  const fetchNotifications = async () => {
    if (!isAuthenticated) return;
    try {
      const data = await notificationService.getNotifications();
      setNotifications(data);
      setUnreadCount(data.filter(n => !n.is_read).length);
    } catch (error) {
      console.error('Failed to fetch notifications:', error);
    }
  };

  // ──── Initial fetch ────
  useEffect(() => {
    fetchNotifications();
  }, [isAuthenticated]);

  // ──── WebSocket for real-time notification push ────
  useEffect(() => {
    if (!isAuthenticated || !user?.id) return;

    const token = localStorage.getItem('access_token');
    if (!token) return;

    const isSecure = window.location.protocol === 'https:';
    const wsBase = (import.meta.env.VITE_API_URL || '/api').startsWith('http') 
      ? (import.meta.env.VITE_API_URL || '/api').replace(/^http/, 'ws')
      : `${isSecure ? 'wss' : 'ws'}://${window.location.host}${import.meta.env.VITE_API_URL || '/api'}`;
    const url = `${wsBase}/notifications/ws/${user.id}?token=${token}`;

    const connect = () => {
      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'notification') {
            setUnreadCount(prev => prev + 1);
            setNotifications(prev => [data, ...prev]);
            toast(data.title || 'Thông báo mới', {
              description: data.content,
              duration: 5000,
            });
          }
        } catch { /* ignore parse errors */ }
      };

      ws.onclose = (e) => {
        // Auto-reconnect unless intentionally closed
        if (e.code !== 1000) {
          setTimeout(connect, 5000);
        }
      };

      // Heartbeat every 30s
      const ping = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'ping' }));
        }
      }, 30000);

      ws.addEventListener('close', () => clearInterval(ping));
    };

    connect();

    return () => {
      wsRef.current?.close(1000);
    };
  }, [isAuthenticated, user?.id]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 rounded-full border-4 border-primary border-t-transparent animate-spin" />
          <p className="text-sm text-slate-500">Đang tải...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <SidebarProvider>
      <AppSidebar />
      <SidebarInset>
        <header className="flex h-16 shrink-0 items-center gap-2 border-b bg-card px-4">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="mr-2 h-4" />
          <Breadcrumb>
            <BreadcrumbList>
              <BreadcrumbItem>
                <BreadcrumbPage>{title}</BreadcrumbPage>
              </BreadcrumbItem>
            </BreadcrumbList>
          </Breadcrumb>
          <div className="ml-auto flex items-center gap-4">
            <div className="relative hidden md:block">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Tìm kiếm..."
                className="w-64 pl-9"
              />
            </div>
            <Button variant="ghost" size="icon" onClick={toggleTheme} title={theme === 'dark' ? 'Chuyển sang sáng' : 'Chuyển sang tối'}>
              {theme === 'dark' ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </Button>
            <Popover open={isNotificationsOpen} onOpenChange={setIsNotificationsOpen}>
              <PopoverTrigger asChild>
                <Button variant="ghost" size="icon" className="relative">
                  <Bell className="h-5 w-5" />
                  {unreadCount > 0 && (
                    <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-destructive text-[10px] text-destructive-foreground">
                      {unreadCount > 9 ? '9+' : unreadCount}
                    </span>
                  )}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-80 p-0" align="end">
                <div className="flex items-center justify-between border-b p-4">
                  <h4 className="font-semibold">Thông báo</h4>
                  {unreadCount > 0 && (
                    <Button 
                      variant="ghost" 
                      size="sm" 
                      className="h-8 text-xs text-primary"
                      onClick={async () => {
                        await notificationService.markAllRead();
                        fetchNotifications();
                      }}
                    >
                      Đánh dấu tất cả đã đọc
                    </Button>
                  )}
                </div>
                <ScrollArea className="h-80">
                  {notifications.length === 0 ? (
                    <div className="flex h-32 flex-col items-center justify-center text-muted-foreground">
                      <Bell className="mb-2 h-8 w-8 opacity-20" />
                      <p className="text-sm">Không có thông báo nào</p>
                    </div>
                  ) : (
                    <div className="flex flex-col">
                      {notifications.map((n) => (
                        <div
                          key={n.id}
                          className={cn(
                            "flex flex-col gap-1 border-b p-4 text-sm transition-colors hover:bg-muted/50 cursor-pointer",
                            !n.is_read && "bg-primary/5 border-l-4 border-l-primary"
                          )}
                          onClick={async () => {
                            if (!n.is_read) {
                              await notificationService.markAsRead(n.id);
                              fetchNotifications();
                            }
                          }}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold line-clamp-1">{n.title}</span>
                            {!n.is_read && (
                              <span className="h-2 w-2 shrink-0 rounded-full bg-primary" />
                            )}
                          </div>
                          <p className="text-muted-foreground line-clamp-2 leading-relaxed">
                            {n.content}
                          </p>
                          <span className="mt-1 text-[10px] text-muted-foreground">
                            {formatDistanceToNow(new Date(n.created_at), { addSuffix: true, locale: vi })}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </ScrollArea>
                <div className="border-t p-2">
                  <Button variant="ghost" className="w-full justify-center text-xs" asChild onClick={() => setIsNotificationsOpen(false)}>
                    <Link to={`/${user?.role}/notifications`} className="flex items-center gap-1">
                      Xem tất cả thông báo
                      <ExternalLink className="h-3 w-3" />
                    </Link>
                  </Button>
                </div>
              </PopoverContent>
            </Popover>
          </div>
        </header>
        <main className="flex-1 overflow-auto p-6">
          <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-semibold text-slate-900">{title}</h1>
              {subtitle && (
                <p className="text-muted-foreground">{subtitle}</p>
              )}
            </div>
            {action && <div className="flex items-center gap-2">{action}</div>}
          </div>
          {children}
        </main>
      </SidebarInset>
      <FloatingChatbot />
    </SidebarProvider>
  );
}
