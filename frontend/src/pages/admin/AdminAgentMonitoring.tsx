import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { 
  Bot, 
  Activity, 
  CheckCircle2, 
  AlertCircle, 
  Clock, 
  ExternalLink, 
  RefreshCw,
  Cpu,
  Zap,
  ChevronRight,
  Terminal,
  History,
  Loader2
} from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { adminService } from '@/services/admin.service';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';
import { formatDistanceToNow } from 'date-fns';
import { vi } from 'date-fns/locale';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface AgentMission {
  id: number;
  title: string;
  task_type: string;
  status: string;
  priority: string;
  student_name: string;
  created_at: string;
  updated_at: string;
  thoughts_count: number;
  latest_thought: string | null;
  tools_used: string[];
  result_preview: string | null;
  has_trace: boolean;
}

interface MissionStats {
  active: number;
  completed: number;
  failed: number;
}

export default function AdminAgentMonitoring() {
  const [missions, setMissions] = useState<AgentMission[]>([]);
  const [stats, setStats] = useState<MissionStats>({ active: 0, completed: 0, failed: 0 });
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedMissionId, setSelectedMissionId] = useState<number | null>(null);
  const [missionThoughts, setMissionThoughts] = useState<any>(null);
  const [loadingThoughts, setLoadingThoughts] = useState(false);
  const [expandedThoughts, setExpandedThoughts] = useState<Record<number, boolean>>({});
  const [expandedFinalResult, setExpandedFinalResult] = useState(false);

  const fetchMissions = useCallback(async (isSilent = false) => {
    if (!isSilent) setRefreshing(true);
    try {
      const data = await adminService.getAgentMissions({ limit: 20 });
      setMissions(data.missions);
      setStats(data.stats);
    } catch (error) {
      console.error('Error fetching missions:', error);
      if (!isSilent) toast.error('Không thể tải danh sách sứ mệnh');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  const fetchThoughts = async (id: number) => {
    setLoadingThoughts(true);
    setSelectedMissionId(id);
    setExpandedThoughts({});
    setExpandedFinalResult(false);
    try {
      const data = await adminService.getMissionThoughts(id);
      setMissionThoughts(data);
    } catch (error) {
      toast.error('Không thể tải luồng suy nghĩ');
    } finally {
      setLoadingThoughts(false);
    }
  };

  useEffect(() => {
    fetchMissions();
    const interval = setInterval(() => fetchMissions(true), 10000);
    return () => clearInterval(interval);
  }, [fetchMissions]);

  const getStatusConfig = (status: string) => {
    switch (status) {
      case 'acting': return { color: 'bg-blue-500', icon: Zap, label: 'Đang chạy' };
      case 'done': return { color: 'bg-emerald-500', icon: CheckCircle2, label: 'Hoàn thành' };
      case 'failed': return { color: 'bg-rose-500', icon: AlertCircle, label: 'Thất bại' };
      case 'open': return { color: 'bg-sky-500', icon: Clock, label: 'Chờ xử lý' };
      default: return { color: 'bg-slate-500', icon: History, label: status };
    }
  };

  const formatActionInput = (value: unknown): string => {
    if (value === null || value === undefined || value === '') return 'None';
    if (typeof value === 'string') return value;
    if (typeof value === 'number' || typeof value === 'boolean') return String(value);
    try {
      return JSON.stringify(value);
    } catch {
      return String(value);
    }
  };

  const formatAiText = (value: unknown): string => {
    let text = '';
    if (value === null || value === undefined) return '';
    if (typeof value === 'string') text = value;
    else if (typeof value === 'number' || typeof value === 'boolean') text = String(value);
    else {
      try {
        text = JSON.stringify(value, null, 2);
      } catch {
        text = String(value);
      }
    }

    // Normalize AI output to avoid huge vertical gaps.
    return text
      .replace(/\r\n/g, '\n')
      .replace(/\n{3,}/g, '\n\n')
      .trim();
  };

  const truncateText = (value: string, maxLen = 120): string => {
    if (value.length <= maxLen) return value;
    return `${value.slice(0, maxLen)}...`;
  };

  const toggleThoughtExpand = (index: number) => {
    setExpandedThoughts((prev) => ({
      ...prev,
      [index]: !prev[index],
    }));
  };

  return (
    <AppLayout 
      title="Giám sát Agent Tự trị" 
      subtitle="Theo dõi thời gian thực các sứ mệnh và luồng suy nghĩ của Agent"
    >
      <div className="space-y-6">
        {/* Stats Header */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card className="bg-slate-900 border-slate-800 text-white overflow-hidden relative">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-slate-400 text-sm font-medium">Trạng thái Agent</p>
                  <h3 className="text-2xl font-bold mt-1 text-emerald-400 flex items-center gap-2">
                    <Activity className="h-5 w-5 animate-pulse" />
                    LIVE
                  </h3>
                </div>
                <Bot className="h-10 w-10 text-slate-700 opacity-50" />
              </div>
            </CardContent>
            <div className="absolute bottom-0 left-0 h-1 bg-emerald-500 w-full animate-progress" />
          </Card>

          <Card className="bg-blue-600 border-none text-white">
            <CardContent className="p-6">
              <p className="text-blue-100 text-sm font-medium">Đang xử lý ngầm</p>
              <h3 className="text-3xl font-bold mt-1">{stats.active}</h3>
              <p className="text-blue-100 text-xs mt-2 flex items-center gap-1 italic">
                <Zap className="h-3 w-3" /> Tự động thực thi
              </p>
            </CardContent>
          </Card>

          <Card className="bg-emerald-600 border-none text-white">
            <CardContent className="p-6">
              <p className="text-emerald-100 text-sm font-medium">Đã hoàn tất tự động</p>
              <h3 className="text-3xl font-bold mt-1">{stats.completed}</h3>
              <p className="text-emerald-100 text-xs mt-2 flex items-center gap-1 italic">
                <CheckCircle2 className="h-3 w-3" /> Thành công 100%
              </p>
            </CardContent>
          </Card>

          <Card className="bg-slate-100 border-none">
            <CardContent className="p-6">
              <div className="flex justify-between items-start">
                <div>
                  <p className="text-slate-500 text-sm font-medium">Làm mới sau</p>
                  <h3 className="text-2xl font-bold mt-1">10s</h3>
                </div>
                <Button 
                  variant="outline" 
                  size="icon" 
                  onClick={() => fetchMissions()}
                  disabled={refreshing}
                  className="rounded-full h-10 w-10"
                >
                  <RefreshCw className={cn("h-5 w-5", refreshing && "animate-spin")} />
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Mission List */}
          <div className="lg:col-span-4 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-bold flex items-center gap-2">
                <Terminal className="h-4 w-4" />
                Sứ mệnh gần đây
              </h3>
              <Badge variant="outline" className="text-[10px]">{missions.length} Tasks</Badge>
            </div>
            
            <div className="space-y-3 max-h-[calc(100vh-350px)] overflow-y-auto pr-2 custom-scrollbar">
              {loading && !refreshing ? (
                Array(5).fill(0).map((_, i) => (
                  <div key={i} className="h-24 bg-slate-100 rounded-xl animate-pulse" />
                ))
              ) : missions.length === 0 ? (
                <div className="py-12 text-center text-muted-foreground bg-slate-50 rounded-xl border-2 border-dashed">
                  Chưa có sứ mệnh tự động nào
                </div>
              ) : (
                missions.map((m) => {
                  const config = getStatusConfig(m.status);
                  const Icon = config.icon;
                  const isActive = selectedMissionId === m.id;

                  return (
                    <Card 
                      key={m.id} 
                      className={cn(
                        "cursor-pointer transition-all border-none shadow-sm hover:shadow-md",
                        isActive ? "ring-2 ring-blue-500 bg-blue-50/30" : "bg-white"
                      )}
                      onClick={() => fetchThoughts(m.id)}
                    >
                      <CardContent className="p-4">
                        <div className="flex justify-between items-start mb-2">
                          <Icon className={cn("h-5 w-5", config.color.replace('bg-', 'text-'))} />
                          <Badge className={cn("text-[10px]", config.color)}>{config.label}</Badge>
                        </div>
                        <h4 className="font-bold text-sm line-clamp-1">{m.title}</h4>
                        <p className="text-xs text-muted-foreground mt-1">SV: {m.student_name}</p>
                        
                        <div className="flex items-center gap-3 mt-3 text-[10px] text-slate-400">
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {formatDistanceToNow(new Date(m.updated_at), { addSuffix: true, locale: vi })}
                          </span>
                          {m.thoughts_count > 0 && (
                            <span className="flex items-center gap-1 text-blue-500 font-medium">
                              <Cpu className="h-3 w-3" />
                              {m.thoughts_count} Bước suy nghĩ
                            </span>
                          )}
                        </div>
                      </CardContent>
                    </Card>
                  );
                })
              )}
            </div>
          </div>

          {/* Thought Trace Viewer */}
          <div className="lg:col-span-8">
            {selectedMissionId ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold flex items-center gap-2">
                    <Zap className="h-4 w-4 text-blue-500" />
                    Luồng suy nghĩ & Thực thi
                  </h3>
                  <Badge variant="secondary" className="font-mono">SỨ MỆNH #{selectedMissionId}</Badge>
                </div>

                {loadingThoughts ? (
                  <Card className="h-[500px] flex items-center justify-center border-dashed">
                    <div className="flex flex-col items-center gap-2">
                      <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
                      <p className="text-sm text-muted-foreground">Đang truy xuất "bộ nhớ" Agent...</p>
                    </div>
                  </Card>
                ) : missionThoughts && (
                  <div className="space-y-4">
                    {/* Mission Header Card */}
                    <Card className="bg-slate-900 border-none text-white overflow-hidden">
                      <CardHeader className="p-4 pb-2">
                         <div className="flex justify-between items-center">
                            <CardTitle className="text-base flex items-center gap-2">
                              <Bot className="h-5 w-5 text-blue-400" />
                              {missionThoughts.title}
                            </CardTitle>
                            <Badge 
                              variant={missionThoughts.status === 'done' ? 'default' : 'destructive'}
                              className={missionThoughts.status === 'done' ? 'bg-emerald-500' : ''}
                            >
                              {missionThoughts.status.toUpperCase()}
                            </Badge>
                         </div>
                      </CardHeader>
                      <CardContent className="p-4 pt-0">
                         {missionThoughts.result && (
                           <div className="mt-2 text-sm bg-slate-800 p-3 rounded-lg border border-slate-700 text-slate-300 line-clamp-2">
                             <ReactMarkdown
                               remarkPlugins={[remarkGfm]}
                               className="text-slate-300 leading-6 break-words [&_p]:my-1 [&_ul]:my-1 [&_ol]:my-1 [&_li]:my-0.5"
                             >
                               {formatAiText(missionThoughts.result)}
                             </ReactMarkdown>
                           </div>
                         )}
                      </CardContent>
                    </Card>

                    {/* Timeline of Thoughts */}
                    <div className="space-y-4 relative before:absolute before:left-[17px] before:top-2 before:bottom-2 before:w-[2px] before:bg-slate-200 max-h-[calc(100vh-280px)] overflow-y-auto pr-2 custom-scrollbar">
                      {missionThoughts.thoughts.length === 0 ? (
                        <div className="pl-12 py-8 text-slate-400 italic text-sm">
                          Hành động này được thực hiện nhanh chóng, không ghi nhận các bước suy nghĩ trung gian.
                        </div>
                      ) : (
                        missionThoughts.thoughts.map((thought: any, idx: number) => (
                          <div key={idx} className="relative pl-12 group">
                            {(() => {
                              const isExpanded = !!expandedThoughts[idx];
                              const actionInputText = formatActionInput(thought.action_input);
                              return (
                                <>
                            <div className="absolute left-0 top-0 h-9 w-9 bg-white border-2 border-slate-200 rounded-full flex items-center justify-center z-10 group-hover:border-blue-500 transition-colors">
                              <span className="text-xs font-bold text-slate-500 group-hover:text-blue-500">{idx + 1}</span>
                            </div>
                            
                            <Card className="border-none shadow-sm group-hover:shadow-md transition-shadow">
                              <CardContent className="p-4">
                                <div className="flex items-center justify-between gap-2 mb-2">
                                  <div className="flex items-center gap-2">
                                  <Badge variant="outline" className="text-[10px] bg-blue-50 text-blue-600 border-blue-100 uppercase tracking-tighter">SUY NGHĨ</Badge>
                                  <span className="text-[10px] text-slate-400 font-mono">STEP {idx + 1}</span>
                                  </div>
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-6 px-2 text-[10px] text-slate-500"
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      toggleThoughtExpand(idx);
                                    }}
                                  >
                                    {isExpanded ? 'Thu gọn' : 'Xem đầy đủ'}
                                  </Button>
                                </div>
                                <div className={cn('relative', !isExpanded && 'max-h-44 overflow-hidden')}>
                                  <ReactMarkdown
                                    remarkPlugins={[remarkGfm]}
                                    className="text-sm text-slate-700 leading-6 break-words [&_p]:my-1 [&_ul]:my-1 [&_ol]:my-1 [&_li]:my-0.5 [&_strong]:font-semibold [&_em]:italic"
                                  >
                                    {formatAiText(thought.thought)}
                                  </ReactMarkdown>
                                  {!isExpanded && (
                                    <div className="absolute bottom-0 left-0 right-0 h-10 bg-gradient-to-t from-white to-transparent" />
                                  )}
                                </div>
                                
                                {thought.action && (
                                  <div className="mt-3 p-3 bg-slate-50 rounded-lg border border-slate-100 flex items-center justify-between">
                                    <div className="flex items-center gap-3">
                                      <div className="h-8 w-8 bg-white rounded-md border flex items-center justify-center">
                                        <Zap className="h-4 w-4 text-amber-500" />
                                      </div>
                                      <div>
                                        <p className="text-[10px] uppercase text-slate-400 font-bold">Hành động đã thực hiện</p>
                                        <p className="text-xs font-mono font-bold text-slate-600">{thought.action}</p>
                                      </div>
                                    </div>
                                    <Badge
                                      title={actionInputText}
                                      className="bg-slate-200 text-slate-700 font-mono text-[9px] hover:bg-slate-200 max-w-[360px] truncate"
                                    >
                                      {truncateText(actionInputText, 90)}
                                    </Badge>
                                  </div>
                                )}
                              </CardContent>
                            </Card>
                                </>
                              );
                            })()}
                          </div>
                        ))
                      )}

                      {/* Final Result Milestone */}
                      <div className="relative pl-12">
                        <div className="absolute left-0 top-0 h-9 w-9 bg-emerald-100 border-2 border-emerald-500 rounded-full flex items-center justify-center z-10 text-emerald-600 shadow-sm">
                          <CheckCircle2 className="h-5 w-5" />
                        </div>
                        <div className="p-4 bg-white rounded-xl border border-emerald-100 shadow-sm">
                          <div className="flex items-center justify-between gap-2 mb-2">
                            <p className="text-[10px] uppercase text-emerald-600 font-bold">Kết quả cuối cùng</p>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="h-6 px-2 text-[10px] text-slate-500"
                              onClick={(e) => {
                                e.stopPropagation();
                                setExpandedFinalResult((prev) => !prev);
                              }}
                            >
                              {expandedFinalResult ? 'Thu gọn' : 'Xem đầy đủ'}
                            </Button>
                          </div>

                          <div
                            className={cn(
                              'rounded-lg border border-slate-100 bg-slate-50 p-3',
                              expandedFinalResult ? 'max-h-[420px] overflow-y-auto custom-scrollbar' : 'max-h-44 overflow-hidden relative'
                            )}
                          >
                            <ReactMarkdown
                              remarkPlugins={[remarkGfm]}
                              className="text-sm text-slate-800 leading-6 break-words [&_p]:my-1 [&_ul]:my-1 [&_ol]:my-1 [&_li]:my-0.5 [&_strong]:font-semibold [&_em]:italic"
                            >
                              {formatAiText(missionThoughts.result || "Nhiệm vụ đã hoàn thành thành công.")}
                            </ReactMarkdown>
                            {!expandedFinalResult && (
                              <div className="absolute bottom-0 left-0 right-0 h-10 bg-gradient-to-t from-slate-50 to-transparent" />
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="h-[500px] flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-200 bg-slate-50/50">
                <div className="bg-white p-4 rounded-full shadow-sm mb-4">
                  <Bot className="h-10 w-10 text-slate-300" />
                </div>
                <h3 className="font-bold text-slate-400">Chọn một sứ mệnh để xem bộ não Agent</h3>
                <p className="text-xs text-slate-400 mt-1 max-w-xs text-center">
                  Mọi hành động tự động đều đi kèm với luồng suy nghĩ logic được ghi lại tại đây.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>

      <style>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 4px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: transparent;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: #e2e8f0;
          border-radius: 10px;
        }
        .animate-progress {
          animation: progress 10s linear infinite;
        }
        @keyframes progress {
          0% { width: 0%; }
          100% { width: 100%; }
        }
      `}</style>
    </AppLayout>
  );
}
