import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Activity, Server, Database, Cpu, HardDrive, Users, CheckCircle, XCircle, Loader2, RefreshCw, Brain, Bot } from 'lucide-react';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';
import { StatCard } from '@/components/ui/stat-card';
import { useState, useEffect } from 'react';
import { adminService, MonitoringData, SystemHealth, DetailedHealth } from '@/services/admin.service';
import { toast } from 'sonner';

interface ServiceStatus {
  name: string;
  status: 'online' | 'offline' | 'degraded';
  detail?: string;
}

export default function AdminMonitoring() {
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [monitoring, setMonitoring] = useState<MonitoringData | null>(null);
  const [ragHealth, setRagHealth] = useState<SystemHealth | null>(null);
  const [detailedHealth, setDetailedHealth] = useState<DetailedHealth | null>(null);

  const fetchData = async (showToast = false, isBackground = false) => {
    try {
      if (!isBackground) setRefreshing(true);
      const [monitoringData, ragData, detailedData] = await Promise.all([
        adminService.getMonitoring().catch(() => null),
        adminService.getRagHealth().catch(() => null),
        adminService.getDetailedHealth().catch(() => null),
      ]);
      
      setMonitoring(monitoringData);
      setRagHealth(ragData);
      setDetailedHealth(detailedData);
      
      if (showToast) {
        toast.success('Đã cập nhật dữ liệu giám sát');
      }
    } catch (error) {
      console.error('Error fetching monitoring data:', error);
      if (showToast) {
        toast.error('Lỗi khi tải dữ liệu');
      }
    } finally {
      if (!isBackground) setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Auto refresh every 5 seconds for real-time vibe
    const interval = setInterval(() => fetchData(false, true), 5000);
    return () => clearInterval(interval);
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    await fetchData(true);
  };

  const getServices = (): ServiceStatus[] => {
    const services: ServiceStatus[] = [
      {
        name: 'Web Server',
        status: detailedHealth?.status === 'healthy' ? 'online' : 'offline',
        detail: detailedHealth?.status || 'Unknown'
      },
      {
        name: 'Database',
        status: detailedHealth?.database === 'connected' ? 'online' : 'offline',
        detail: detailedHealth?.database || 'Unknown'
      },
      {
        name: 'RAG Service',
        status: ragHealth?.status === 'healthy' ? 'online' : 
                ragHealth?.status === 'degraded' ? 'degraded' : 'offline',
        detail: ragHealth?.total_chunks ? `${ragHealth.total_chunks} chunks` : ragHealth?.error || 'Unknown'
      },
      {
        name: 'AI Service (OpenRouter)',
        status: detailedHealth?.openrouter_api === 'configured' ? 'online' : 'degraded',
        detail: detailedHealth?.openrouter_api || 'Unknown'
      },
    ];
    return services;
  };

  const getStatusBadge = (status: 'online' | 'offline' | 'degraded') => {
    switch (status) {
      case 'online':
        return <Badge className="bg-green-500"><CheckCircle className="h-3 w-3 mr-1" />Online</Badge>;
      case 'degraded':
        return <Badge className="bg-yellow-500"><XCircle className="h-3 w-3 mr-1" />Degraded</Badge>;
      case 'offline':
        return <Badge variant="destructive"><XCircle className="h-3 w-3 mr-1" />Offline</Badge>;
    }
  };

  if (loading) {
    return (
      <AppLayout title="Monitoring" subtitle="Theo dõi trạng thái hệ thống">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Monitoring" subtitle="Theo dõi trạng thái hệ thống">
      <div className="space-y-6">
        {/* Refresh button */}
        <div className="flex justify-end">
          <Button onClick={handleRefresh} disabled={refreshing} variant="outline">
            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Làm mới
          </Button>
        </div>

        {/* System stats */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-5">
          <StatCard
            title="Đang Online"
            value={monitoring?.online_users !== undefined ? monitoring.online_users.toString() : '—'}
            icon={Activity}
            iconColor="text-emerald-500"
            description="Lượt truy cập"
          />
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-sm font-medium text-muted-foreground">Tài nguyên CPU</p>
                  <p className="text-3xl font-bold">{monitoring?.cpu_usage || '0'}%</p>
                </div>
                <div className="rounded-xl p-3 bg-indigo-500/10 text-indigo-500">
                  <Cpu className="h-6 w-6" />
                </div>
              </div>
              <Progress value={parseInt(monitoring?.cpu_usage || '0') || 0} className="h-2 mt-4" />
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-sm font-medium text-muted-foreground">Bộ nhớ RAM</p>
                  <p className="text-3xl font-bold">{monitoring?.memory_usage || '0'}%</p>
                </div>
                <div className="rounded-xl p-3 bg-blue-500/10 text-blue-500">
                  <HardDrive className="h-6 w-6" />
                </div>
              </div>
              <Progress value={parseInt(monitoring?.memory_usage || '0') || 0} className="h-2 mt-4" />
            </CardContent>
          </Card>
          
          <StatCard
            title="RAG Chunks"
            value={ragHealth?.total_chunks?.toLocaleString() || '0'}
            icon={Database}
            iconColor="text-fuchsia-500"
            description="Dữ liệu vector"
          />
          
          <StatCard
            title="Tổng người dùng"
            value={monitoring?.users_count?.toString() || '0'}
            icon={Users}
            iconColor="text-sky-500"
            description={`${monitoring?.students_count || 0} SV, ${monitoring?.lecturers_count || 0} GV`}
          />
        </div>

        {/* RAG Service Details */}
        {ragHealth && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Brain className="h-5 w-5" />
                RAG Service Details
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-3">
                <div className="p-4 border rounded-lg">
                  <div className="flex items-center gap-2">
                    <Bot className="h-5 w-5 text-muted-foreground" />
                    <span className="font-medium">Embedding Model</span>
                  </div>
                  <p className="mt-2 text-sm">
                    {ragHealth.embedding_model === 'ok' ? (
                      <Badge className="bg-green-500">Operational</Badge>
                    ) : (
                      <Badge variant="destructive">Error</Badge>
                    )}
                  </p>
                </div>
                <div className="p-4 border rounded-lg">
                  <div className="flex items-center gap-2">
                    <Database className="h-5 w-5 text-muted-foreground" />
                    <span className="font-medium">ChromaDB</span>
                  </div>
                  <p className="mt-2 text-sm">
                    {ragHealth.chroma_db === 'ok' ? (
                      <Badge className="bg-green-500">Operational</Badge>
                    ) : (
                      <Badge variant="destructive">Error</Badge>
                    )}
                  </p>
                </div>
                <div className="p-4 border rounded-lg">
                  <div className="flex items-center gap-2">
                    <Activity className="h-5 w-5 text-muted-foreground" />
                    <span className="font-medium">Overall Status</span>
                  </div>
                  <p className="mt-2 text-sm">
                    {ragHealth.status === 'healthy' ? (
                      <Badge className="bg-green-500">Healthy</Badge>
                    ) : ragHealth.status === 'degraded' ? (
                      <Badge className="bg-yellow-500">Degraded</Badge>
                    ) : (
                      <Badge variant="destructive">Unhealthy</Badge>
                    )}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Services status */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Activity className="h-5 w-5" />
              Trạng thái dịch vụ
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {getServices().map((service) => (
                <div key={service.name} className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex items-center gap-3">
                    <Server className="h-5 w-5 text-muted-foreground" />
                    <div>
                      <span className="font-medium">{service.name}</span>
                      {service.detail && (
                        <p className="text-xs text-muted-foreground">{service.detail}</p>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    {getStatusBadge(service.status)}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
