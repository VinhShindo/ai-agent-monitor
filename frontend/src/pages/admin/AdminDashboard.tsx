import { AppLayout } from '@/components/layout/AppLayout';
import { StatCard } from '@/components/ui/stat-card';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { 
  Users, 
  Shield, 
  Database, 
  Activity,
  Server,
  HardDrive,
  Cpu,
  Bot,
  Loader2,
  CheckCircle2,
  RefreshCw,
} from 'lucide-react';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { adminService, MonitoringData, SystemHealth } from '@/services/admin.service';
import type { AILog } from '@/services/admin.service';
import { toast } from 'sonner';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, Legend } from 'recharts';

interface ResourceHistory {
  time: string;
  cpu: number;
  ram: number;
  disk: number;
  online: number;
}

function ResourceRow({ icon: Icon, label, value }: { icon: React.ComponentType<{className?: string}>; label: string; value: string }) {
  const num = parseFloat(value);
  const isValid = !isNaN(num);
  const color = isValid && num > 85 ? 'text-red-600' : isValid && num > 70 ? 'text-yellow-600' : 'font-medium';
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-sm">
        <span className="flex items-center gap-2">
          <Icon className="h-4 w-4 text-muted-foreground" />
          {label}
        </span>
        <span className={color}>{isValid ? `${num.toFixed(1)}%` : value}</span>
      </div>
      <Progress value={isValid ? num : 0} className="h-2" />
    </div>
  );
}

export default function AdminDashboard() {
  const navigate = useNavigate();
  const [monitoring, setMonitoring] = useState<MonitoringData | null>(null);
  const [ragHealth, setRagHealth] = useState<SystemHealth | null>(null);
  const [recentLogs, setRecentLogs] = useState<AILog[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [historyData, setHistoryData] = useState<ResourceHistory[]>([]);

  // Background fetch flag to prevent loading screen showing multiple times
  const fetchData = async (showToast = false, isBackground = false) => {
    try {
      if (!isBackground) setRefreshing(true);
      const [mon, rag, logsData] = await Promise.all([
        adminService.getMonitoring().catch(() => null),
        adminService.getRagHealth().catch(() => null),
        adminService.getAILogs({ limit: 5, offset: 0 }).catch(() => ({ logs: [], total: 0, limit: 5, offset: 0 })),
      ]);
      setMonitoring(mon);
      setRagHealth(rag);
      setRecentLogs(logsData.logs);
      
      // Update history for charts
      if (mon) {
        if (mon.history && mon.history.length > 0) {
          // Lấy nguyên lịch sử từ backend (đã bắt từ đầu lúc chạy server)
          // Đảm bảo map key cho đúng format (userOnline -> online nếu cần, backend trả online nhưng ta sẽ fallback an toàn)
          const mappedHistory = mon.history.map(item => ({
            time: item.time,
            cpu: item.cpu,
            ram: item.ram,
            disk: item.disk,
            online: item.online ?? item.userOnline ?? 0
          }));
          setHistoryData(mappedHistory);
        } else {
          // Backup fallback
          const now = new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
          setHistoryData(prev => {
            const newPoint = {
              time: now,
              cpu: parseFloat(mon.cpu_usage || '0'),
              ram: parseFloat(mon.memory_usage || '0'),
              disk: parseFloat(mon.disk_usage || '0'),
              online: mon.online_users || 0
            };
            return [...prev.slice(-30), newPoint];
          });
        }
      }

      if (showToast) toast.success('Đã làm mới dữ liệu');
    } catch {
      if (showToast) toast.error('Lỗi khi tải dữ liệu');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => { 
    fetchData(); 
    
    // Real-time updates every 5 seconds
    const interval = setInterval(() => {
      fetchData(false, true);
    }, 5000);
    
    return () => clearInterval(interval);
  }, []);

  const handleRefresh = () => { fetchData(true); };

  if (loading) {
    return (
      <AppLayout title="Dashboard Admin">
        <div className="flex items-center justify-center py-20 text-muted-foreground">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" />Đang tải...
        </div>
      </AppLayout>
    );
  }

  const roles = monitoring ? [monitoring.users_count] : [];
  const totalAILogs = recentLogs.length;

  return (
    <AppLayout title="Dashboard Admin">
      <div className="space-y-6">
        {/* Welcome section */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-800 via-slate-700 to-gray-900 p-8 text-white shadow-xl flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="relative z-10 space-y-2">
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl text-white">
              Hệ thống Quản trị EduConnect
            </h1>
            <p className="text-slate-300 text-lg font-medium opacity-90 flex items-center gap-2">
              <Shield className="h-5 w-5 text-emerald-400" /> Vai trò: Quản trị viên (Admin)
            </p>
          </div>
          <div className="relative z-10 flex gap-3">
            <Button size="lg" variant="secondary" className="bg-slate-800/50 text-white border-slate-600 hover:bg-slate-700 backdrop-blur-sm" onClick={handleRefresh} disabled={refreshing}>
              <RefreshCw className={`mr-2 h-5 w-5 ${refreshing ? 'animate-spin' : ''}`} />
              Làm mới
            </Button>
            <Button size="lg" className="bg-emerald-600 text-white hover:bg-emerald-500 font-semibold shadow-md transition-all hover:scale-105" onClick={() => navigate('/admin/ai-logs')}>
              <Bot className="mr-2 h-5 w-5" />
              Xem AI Logs
            </Button>
          </div>
          
          {/* Abstract background shapes */}
          <div className="absolute -left-10 -top-24 h-64 w-64 rounded-full bg-slate-500/10 blur-3xl mix-blend-overlay" />
          <div className="absolute -bottom-24 right-10 h-64 w-64 rounded-full bg-emerald-500/10 blur-3xl mix-blend-overlay" />
        </div>

        {/* Stats */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-5">
          <StatCard
            title="Đang Online"
            value={monitoring?.online_users !== undefined ? monitoring.online_users.toString() : '—'}
            icon={Activity}
            iconColor="text-emerald-500"
            description="Kết nối WebSocket"
          />
          <StatCard
            title="Tổng người dùng"
            value={monitoring ? monitoring.users_count.toLocaleString('vi-VN') : '—'}
            icon={Users}
            iconColor="text-indigo-500"
            description={`SV: ${monitoring?.students_count ?? '—'} · GV: ${monitoring?.lecturers_count ?? '—'}`}
          />
          <StatCard
            title="Trạng thái DB"
            value={monitoring?.database === 'connected' ? 'Bình thường' : 'Gián đoạn'}
            icon={Database}
            iconColor={monitoring?.database === 'connected' ? 'text-emerald-500' : 'text-rose-500'}
            description="PostgreSQL / SQLite"
          />
          <StatCard
            title="Vector DB"
            value={ragHealth?.status === 'healthy' ? 'Online' : 'Lỗi'}
            icon={Bot}
            iconColor={ragHealth?.status === 'healthy' ? 'text-blue-500' : 'text-rose-500'}
            description={ragHealth?.total_chunks ? `${ragHealth.total_chunks} tài liệu` : '—'}
          />
          <StatCard
            title="Tài nguyên Server"
            value={monitoring?.cpu_usage ? `${monitoring.cpu_usage}%` : '—'}
            icon={Server}
            iconColor={parseFloat(monitoring?.cpu_usage || '0') > 80 ? 'text-rose-500' : 'text-amber-500'}
            description={`RAM: ${monitoring?.memory_usage ?? '—'}%`}
          />
        </div>

        {/* Main content grid */}
        <div className="grid gap-6 lg:grid-cols-3 xl:grid-cols-3">
          {/* System status */}
          <Card className="lg:col-span-1 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="border-b bg-muted/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg">
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                Trạng thái dịch vụ
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-6">
              <div className="space-y-4">
                {[
                  { name: 'Web Server (FastAPI)', status: monitoring?.status === 'healthy' ? 'online' : 'offline', detail: `Port 11620` },
                  { name: 'Cơ sở dữ liệu (SQLite)', status: monitoring?.database === 'connected' ? 'online' : 'offline', detail: `${monitoring?.users_count ?? 0} users` },
                  { name: 'RAG / Vector DB', status: ragHealth?.status === 'healthy' ? 'online' : ragHealth ? 'degraded' : 'offline', detail: ragHealth?.total_chunks ? `${ragHealth.total_chunks} chunks` : ragHealth?.error ?? 'N/A' },
                  { name: 'Tài nguyên CPU', status: parseFloat(monitoring?.cpu_usage ?? 'NaN') > 80 ? 'degraded' : 'online', detail: monitoring?.cpu_usage !== 'N/A' ? `${monitoring?.cpu_usage}%` : 'N/A' },
                  { name: 'Bộ nhớ RAM', status: parseFloat(monitoring?.memory_usage ?? 'NaN') > 90 ? 'degraded' : 'online', detail: monitoring?.memory_usage !== 'N/A' ? `${monitoring?.memory_usage}%` : 'N/A' },
                ].map((svc) => (
                  <div key={svc.name} className="flex flex-col sm:flex-row sm:items-center justify-between p-3 rounded-lg border bg-card">
                    <div className="mb-2 sm:mb-0">
                      <p className="text-sm font-semibold">{svc.name}</p>
                      <p className="text-xs text-muted-foreground">{svc.detail}</p>
                    </div>
                    <Badge className={
                      svc.status === 'online' ? 'bg-emerald-500 hover:bg-emerald-600' :
                      svc.status === 'degraded' ? 'bg-amber-500 hover:bg-amber-600' : 'bg-rose-500 hover:bg-rose-600'
                    }>
                      {svc.status === 'online' ? 'Online' : svc.status === 'degraded' ? 'Nguy cơ' : 'Offline'}
                    </Badge>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* System resources Chart */}
          <Card className="lg:col-span-2 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="border-b bg-muted/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg">
                <Server className="h-5 w-5 text-amber-500" />
                Biểu đồ Thời gian thực (Real-time X-Ray)
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-6 h-[350px]">
              {historyData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={historyData} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.3} vertical={false} />
                    <XAxis dataKey="time" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                    <YAxis yAxisId="left" tick={{ fontSize: 12, fill: '#64748b' }} domain={[0, 100]} axisLine={false} tickLine={false} />
                    <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                    <RechartsTooltip 
                      contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} 
                      labelStyle={{ fontWeight: 'bold', color: '#334155', marginBottom: '4px' }}
                    />
                    <Legend iconType="circle" wrapperStyle={{ paddingTop: '20px' }} />
                    <Line yAxisId="left" type="monotone" dataKey="cpu" name="CPU (%)" stroke="#ef4444" strokeWidth={3} dot={false} activeDot={{ r: 6, strokeWidth: 0 }} />
                    <Line yAxisId="left" type="monotone" dataKey="ram" name="RAM (%)" stroke="#3b82f6" strokeWidth={3} dot={false} activeDot={{ r: 6, strokeWidth: 0 }} />
                    <Line yAxisId="left" type="monotone" dataKey="disk" name="Disk (%)" stroke="#10b981" strokeWidth={3} dot={false} activeDot={{ r: 6, strokeWidth: 0 }} />
                    <Line yAxisId="right" type="monotone" dataKey="online" name="Users Online" stroke="#f59e0b" strokeWidth={3} dot={false} activeDot={{ r: 6, strokeWidth: 0 }} />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex items-center justify-center h-full text-muted-foreground">
                  <Loader2 className="h-6 w-6 animate-spin mr-2" /> Đang thu thập dữ liệu...
                </div>
              )}
            </CardContent>
          </Card>

          {/* Recent AI logs */}
          <Card className="lg:col-span-3">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <Bot className="h-5 w-5 text-primary" />
                AI Tương tác gần đây
              </CardTitle>
              <Button variant="outline" size="sm" onClick={() => navigate('/admin/ai-logs')}>Xem tất cả</Button>
            </CardHeader>
            <CardContent>
              {recentLogs.length === 0 ? (
                <p className="text-center text-muted-foreground py-8">Chưa có dữ liệu tương tác AI</p>
              ) : (
                <div className="space-y-3">
                  {recentLogs.map((log) => (
                    <div key={log.id} className="flex items-start gap-4 pb-3 border-b last:border-0 last:pb-0">
                      <div className="rounded-lg p-2 bg-primary/10 shrink-0 mt-0.5">
                        <Bot className="h-4 w-4 text-primary" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium truncate">{log.query || '—'}</p>
                        <p className="text-xs text-muted-foreground truncate">{log.response}</p>
                        <p className="text-xs text-muted-foreground mt-0.5">{new Date(log.created_at).toLocaleString('vi-VN')}</p>
                      </div>
                      <Badge variant="outline" className="shrink-0">{log.agent_type}</Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}
