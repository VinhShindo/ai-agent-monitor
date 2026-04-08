import { useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  ListTodo,
  Clock,
  CheckCircle2,
  AlertTriangle,
  BarChart3,
  RefreshCw,
  PauseCircle,
  Sparkles,
  Cpu,
  History,
  ShieldCheck,
  Zap,
  Network,
  Eye,
  Settings2,
  AlertCircle,
} from 'lucide-react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuth } from '@/contexts/AuthContext';
import { taskService } from '@/services';
import { TaskList } from '@/components/TaskList';

export default function StudentTasks() {
  const { user } = useAuth();
  const studentId = user?.studentId ? Number(user.studentId) : undefined;
  const queryClient = useQueryClient();

  // Fetch task stats
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['task-stats', studentId],
    queryFn: () => taskService.getTaskStats({ student_id: studentId }),
    enabled: !!studentId,
  });

  // Fetch my tasks counts for tab badges
  const { data: myTasks, refetch: refetchMyTasks } = useQuery({
    queryKey: ['my-tasks'],
    queryFn: () => taskService.getMyTasks({ limit: 100 }),
  });

  const handleRefresh = () => {
    queryClient.invalidateQueries({ queryKey: ['my-tasks'] });
    queryClient.invalidateQueries({ queryKey: ['tasks'] });
    queryClient.invalidateQueries({ queryKey: ['tasks-pending'] });
    queryClient.invalidateQueries({ queryKey: ['task-stats'] });
  };

  // Count by status
  const waitingCount = myTasks?.filter((t) => t.status === 'waiting_approval').length || 0;
  const actingCount = myTasks?.filter((t) => ['acting', 'collecting_context', 'planning'].includes(t.status)).length || 0;
  const doneCount = myTasks?.filter((t) => t.status === 'done').length || 0;

  return (
    <AppLayout title="AI Agent Tasks">
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold flex items-center gap-3">
              <ListTodo className="w-8 h-8" />
              AI Agent Tasks
            </h1>
            <p className="text-muted-foreground mt-2">
              Quản lý các kế hoạch từ AI Agent — duyệt để thực thi tự động
            </p>
          </div>
          <Button onClick={handleRefresh} variant="outline">
            <RefreshCw className="w-4 h-4 mr-2" />
            Làm mới
          </Button>
        </div>

        {/* Agentic Control Center */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          {/* Agent 1: Guardian */}
          <Card className="bg-gradient-to-br from-blue-50 to-indigo-50 border-blue-100 shadow-sm relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-3 opacity-10 group-hover:scale-110 transition-transform">
              <ShieldCheck className="w-16 h-16 text-indigo-600" />
            </div>
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <Badge variant="outline" className="bg-green-100 text-green-700 border-green-200 gap-1">
                  <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" /> ONLINE
                </Badge>
                <Cpu className="w-5 h-5 text-indigo-500" />
              </div>
              <CardTitle className="text-lg mt-2 flex items-center gap-2">
                FIT-Guardian
                <span className="text-[10px] bg-indigo-200 text-indigo-800 px-1.5 py-0.5 rounded font-mono uppercase">Advisor</span>
              </CardTitle>
              <CardDescription className="text-xs">Chuyên gia giám sát học vụ & rủi ro</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 mt-2">
                <div className="flex justify-between text-[11px]">
                  <span className="text-muted-foreground">Tình trạng:</span>
                  <span className="font-medium text-indigo-700">Đang trực (Scanning...)</span>
                </div>
                <div className="flex justify-between text-[11px]">
                  <span className="text-muted-foreground">Lần quét cuối:</span>
                  <span className="font-medium">Vừa xong</span>
                </div>
                <div className="pt-2 border-t border-indigo-100 mt-2">
                  <p className="text-[10px] text-indigo-600 font-mono italic">
                    "Đang kiểm tra tiến độ học thuật cho bạn..."
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Agent 2: Analytics Agent */}
          <Card className="bg-gradient-to-br from-amber-50 to-orange-50 border-amber-100 shadow-sm relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-3 opacity-10 group-hover:scale-110 transition-transform">
              <Network className="w-16 h-16 text-amber-600" />
            </div>
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <Badge variant="outline" className="bg-amber-100 text-amber-700 border-amber-200 gap-1">
                  <span className="w-2 h-2 rounded-full bg-amber-500" /> STANDBY
                </Badge>
                <Zap className="w-5 h-5 text-amber-500" />
              </div>
              <CardTitle className="text-lg mt-2 flex items-center gap-2">
                GPA-Optimizer
                <span className="text-[10px] bg-amber-200 text-amber-800 px-1.5 py-0.5 rounded font-mono uppercase">Analytics</span>
              </CardTitle>
              <CardDescription className="text-xs">Phân tích xu hướng & dự báo kết quả</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 mt-2">
                <div className="flex justify-between text-[11px]">
                  <span className="text-muted-foreground">Hành động:</span>
                  <span className="font-medium text-amber-700">Chờ dữ liệu điểm mới</span>
                </div>
                <div className="flex justify-between text-[11px]">
                  <span className="text-muted-foreground">Khả năng:</span>
                  <span className="font-medium">Dự báo GPA, Cảnh báo sớm</span>
                </div>
                <div className="pt-2 border-t border-amber-100 mt-2">
                  <p className="text-[10px] text-amber-600 font-mono italic">
                    "Sẵn sàng lập lộ trình học tập tối ưu."
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* System Activity Feed */}
          <Card className="bg-slate-900 border-slate-800 text-slate-100 shadow-xl border-t-4 border-t-indigo-500">
            <CardHeader className="pb-1">
              <CardTitle className="text-xs flex items-center gap-2 text-slate-400">
                <History className="w-3.5 h-3.5" />
                AGENTIC LIVE FEED
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2.5 max-h-[140px] overflow-y-auto pr-1 text-[10px] font-mono leading-tight">
                <div className="flex gap-2 border-l border-indigo-500 pl-2 py-0.5">
                  <span className="text-slate-500">[{new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}]</span>
                  <span className="text-indigo-400">FIT-GUA:</span>
                  <span className="text-slate-300">Quét rủi ro học vụ... OK.</span>
                </div>
                <div className="flex gap-2 border-l border-amber-500 pl-2 py-0.5">
                  <span className="text-slate-500">[{new Date(Date.now() - 1500000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}]</span>
                  <span className="text-amber-400">GPA-OPT:</span>
                  <span className="text-slate-300">Phân tích xu hướng GPA kỳ này.</span>
                </div>
                <div className="flex gap-2 border-l border-emerald-500 pl-2 py-0.5">
                  <span className="text-slate-500">[{new Date(Date.now() - 3600000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}]</span>
                  <span className="text-emerald-400">SYSTEM:</span>
                  <span className="text-slate-300">Zalo OA Connector: Active.</span>
                </div>
                <div className="flex gap-2 border-l border-indigo-500 pl-2 py-0.5 opacity-60">
                  <span className="text-slate-500">[{new Date(Date.now() - 7200000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}]</span>
                  <span className="text-indigo-400">FIT-GUA:</span>
                  <span className="text-slate-300">Check graduation prerequisites.</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Agentic Workflow Visualization */}
        <div className="mb-10 bg-white/60 backdrop-blur-md border border-indigo-100 rounded-2xl p-6 shadow-sm overflow-x-auto">
          <div className="flex items-center justify-between min-w-[800px]">
            {[
              { icon: Eye, label: 'SCAN', desc: 'Agent tự quét dữ liệu', color: 'bg-blue-100 text-blue-600' },
              { icon: AlertCircle, label: 'DETECT', desc: 'Phát hiện rủi ro/cơ hội', color: 'bg-amber-100 text-amber-600' },
              { icon: Settings2, label: 'PLAN', desc: 'Lập kế hoạch hành động', color: 'bg-indigo-100 text-indigo-600' },
              { icon: CheckCircle2, label: 'APPROVE', desc: 'Bạn duyệt để thực thi', color: 'bg-emerald-100 text-emerald-600' },
              { icon: Zap, label: 'EXECUTE', desc: 'Agent tự thực thi tự chủ', color: 'bg-indigo-600 text-white' },
            ].map((item, idx, arr) => (
              <div key={item.label} className="flex items-center flex-1 last:flex-none">
                <div className="flex flex-col items-center gap-2 relative z-10">
                  <div className={`w-12 h-12 rounded-2xl ${item.color} flex items-center justify-center shadow-sm`}>
                    <item.icon className="w-6 h-6" />
                  </div>
                  <div className="text-center">
                    <p className="text-[12px] font-bold tracking-tight">{item.label}</p>
                    <p className="text-[10px] text-muted-foreground leading-tight w-24 mx-auto">{item.desc}</p>
                  </div>
                </div>
                {idx < arr.length - 1 && (
                  <div className="flex-1 h-[2px] bg-slate-100 mx-2 mb-8 relative">
                    <div className="absolute inset-0 bg-gradient-to-r from-transparent via-indigo-200 to-transparent" />
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Task Tabs */}
        <Tabs defaultValue={waitingCount > 0 ? 'waiting' : 'all'} className="space-y-4">
          <TabsList className="bg-white/50 border border-slate-200">
            <TabsTrigger value="all" className="flex items-center gap-2">
              <ListTodo className="w-4 h-4" />
              Tất cả
              {myTasks && <Badge variant="secondary" className="ml-1">{myTasks.length}</Badge>}
            </TabsTrigger>
            <TabsTrigger value="waiting" className="flex items-center gap-2">
              <PauseCircle className="w-4 h-4" />
              Chờ duyệt
              {waitingCount > 0 && (
                <Badge variant="default" className="bg-amber-500 ml-1">
                  {waitingCount}
                </Badge>
              )}
            </TabsTrigger>
            <TabsTrigger value="active" className="flex items-center gap-2">
              <Clock className="w-4 h-4" />
              Đang xử lý
              {actingCount > 0 && <Badge variant="secondary" className="ml-1">{actingCount}</Badge>}
            </TabsTrigger>
            <TabsTrigger value="done" className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4" />
              Hoàn thành
              {doneCount > 0 && <Badge variant="secondary" className="ml-1">{doneCount}</Badge>}
            </TabsTrigger>
          </TabsList>

          <TabsContent value="all" className="mt-6">
            <TaskList showMyTasks={true} />
          </TabsContent>

          <TabsContent value="waiting" className="mt-6">
            <TaskList showMyTasks={true} />
          </TabsContent>

          <TabsContent value="active" className="mt-6">
            <TaskList showMyTasks={true} />
          </TabsContent>

          <TabsContent value="done" className="mt-6">
            <TaskList showMyTasks={true} />
          </TabsContent>
        </Tabs>
      </div>
    </AppLayout>
  );
}
