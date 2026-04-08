import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { ChatMarkdown } from '@/components/chat/ChatMarkdown';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  CheckCircle2,
  Clock,
  AlertTriangle,
  XCircle,
  Circle,
  PlayCircle,
  PauseCircle,
  FileText,
  Calendar,
  ThumbsUp,
  ThumbsDown,
  Loader2,
  Sparkles,
  ArrowRight,
  Brain,
  Terminal,
  Activity,
  Zap,
  Wrench,
  BarChart3,
} from 'lucide-react';
import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Task, TaskStatus, TaskPriority, taskService } from '@/services';
import { formatDistanceToNow } from 'date-fns';
import { vi } from 'date-fns/locale';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';

// Helper functions (moved to top to avoid 'cannot find name' errors)
function getTaskStatusConfig(status: TaskStatus) {
  const configs = {
    open: {
      label: 'Mới',
      icon: <Circle className="w-5 h-5 text-gray-400" />,
      className: 'text-gray-600',
    },
    collecting_context: {
      label: 'Thu thập thông tin',
      icon: <PlayCircle className="w-5 h-5 text-blue-500" />,
      className: 'text-blue-600',
    },
    planning: {
      label: 'Lập kế hoạch',
      icon: <FileText className="w-5 h-5 text-purple-500" />,
      className: 'text-purple-600',
    },
    acting: {
      label: 'Đang thực hiện',
      icon: <PlayCircle className="w-5 h-5 text-blue-500 animate-pulse" />,
      className: 'text-blue-600',
    },
    waiting_approval: {
      label: 'Chờ duyệt',
      icon: <PauseCircle className="w-5 h-5 text-amber-500" />,
      className: 'text-amber-600 font-semibold',
    },
    follow_up: {
      label: 'Theo dõi',
      icon: <Clock className="w-5 h-5 text-orange-500" />,
      className: 'text-orange-600',
    },
    done: {
      label: 'Hoàn thành',
      icon: <CheckCircle2 className="w-5 h-5 text-green-500" />,
      className: 'text-green-600',
    },
    failed: {
      label: 'Thất bại',
      icon: <XCircle className="w-5 h-5 text-red-500" />,
      className: 'text-red-600',
    },
    cancelled: {
      label: 'Đã hủy',
      icon: <XCircle className="w-5 h-5 text-gray-500" />,
      className: 'text-gray-600',
    },
  };

  return configs[status] || configs.open;
}

function getPriorityConfig(priority: TaskPriority) {
  const configs = {
    low: {
      label: 'Thấp',
      variant: 'secondary' as const,
      className: 'text-gray-600',
    },
    normal: {
      label: 'Bình thường',
      variant: 'outline' as const,
      className: 'text-blue-600',
    },
    medium: {
      label: 'Bình thường',
      variant: 'outline' as const,
      className: 'text-blue-600',
    },
    high: {
      label: 'Cao',
      variant: 'default' as const,
      className: 'bg-orange-500',
    },
    critical: {
      label: 'Khẩn cấp',
      variant: 'destructive' as const,
      className: 'bg-red-500',
    },
    urgent: {
      label: 'Khẩn cấp',
      variant: 'destructive' as const,
      className: 'bg-red-500',
    },
  };

  return configs[priority] || configs.normal;
}

interface TaskListProps {
  studentId?: number;
  showMyTasks?: boolean;
}

export function TaskList({ studentId, showMyTasks = false }: TaskListProps) {
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const queryClient = useQueryClient();

  const { data: tasks, isLoading } = useQuery({
    queryKey: showMyTasks ? ['my-tasks'] : ['tasks', studentId],
    queryFn: () =>
      showMyTasks ? taskService.getMyTasks() : taskService.getTasks({ student_id: studentId }),
  });

  const handleRefreshAll = () => {
    queryClient.invalidateQueries({ queryKey: ['my-tasks'] });
    queryClient.invalidateQueries({ queryKey: ['tasks'] });
    queryClient.invalidateQueries({ queryKey: ['tasks-pending'] });
    queryClient.invalidateQueries({ queryKey: ['task-stats'] });
  };

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-32" />
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-20 w-full" />
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  if (!tasks || tasks.length === 0) {
    return (
      <Card>
        <CardContent className="pt-6 text-center text-muted-foreground">
          <FileText className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p>Chưa có task nào.</p>
          <p className="text-sm mt-2">Hãy chat với AI để tạo task mới!</p>
        </CardContent>
      </Card>
    );
  }

  // Sort: waiting_approval first, then acting, then open, then done/failed
  const statusOrder: Record<string, number> = {
    waiting_approval: 0,
    acting: 1,
    collecting_context: 2,
    planning: 2,
    open: 3,
    follow_up: 4,
    done: 5,
    failed: 6,
    cancelled: 7,
  };

  const sortedTasks = [...tasks].sort((a, b) => {
    const aOrder = statusOrder[a.status] ?? 10;
    const bOrder = statusOrder[b.status] ?? 10;
    if (aOrder !== bOrder) return aOrder - bOrder;
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
  });

  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle>Danh sách Tasks</CardTitle>
          <CardDescription>
            {tasks.length} task{tasks.length > 1 ? 's' : ''}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ScrollArea className="h-[600px] pr-4">
            <div className="space-y-3">
              {sortedTasks.map((task) => (
                <TaskCard
                  key={task.id}
                  task={task}
                  onClick={() => setSelectedTask(task)}
                  onRefresh={handleRefreshAll}
                />
              ))}
            </div>
          </ScrollArea>
        </CardContent>
      </Card>

      {/* Task Detail Dialog */}
      <Dialog open={!!selectedTask} onOpenChange={() => setSelectedTask(null)}>
        <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
          {selectedTask && (
            <TaskDetail
              task={selectedTask}
              onRefresh={() => {
                handleRefreshAll();
                setSelectedTask(null);
              }}
            />
          )}
        </DialogContent>
      </Dialog>
    </>
  );
}

// Individual Task Card
interface TaskCardProps {
  task: Task;
  onClick: () => void;
  onRefresh: () => void;
}

function TaskCard({ task, onClick, onRefresh }: TaskCardProps) {
  const statusConfig = getTaskStatusConfig(task.status);
  const priorityConfig = getPriorityConfig(task.priority);
  const [loading, setLoading] = useState(false);
  const planData = task.plan_data;
  const isWaiting = task.status === ('waiting_approval' as TaskStatus);

  const handleApprove = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setLoading(true);
    try {
      await taskService.approveTask(task.id);
      toast.success('Kế hoạch đã được duyệt. AI Agent đang thực hiện...');
      onRefresh();
    } catch (err: any) {
      toast.error(err?.message || 'Không thể duyệt task');
    } finally {
      setLoading(false);
    }
  };

  const handleReject = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setLoading(true);
    try {
      await taskService.rejectTask(task.id);
      toast.info('Kế hoạch đã bị từ chối.');
      onRefresh();
    } catch (err: any) {
      toast.error(err?.message || 'Không thể từ chối task');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className={`border rounded-lg p-4 hover:shadow-md transition-all cursor-pointer ${isWaiting
        ? 'bg-amber-50 border-amber-300 ring-2 ring-amber-200'
        : task.status === ('acting' as TaskStatus)
          ? 'bg-blue-50 border-blue-200'
          : task.status === ('done' as TaskStatus)
            ? 'bg-green-50 border-green-200'
            : task.status === ('failed' as TaskStatus)
              ? 'bg-red-50 border-red-200'
              : 'bg-white'
        }`}
      onClick={onClick}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          {statusConfig.icon}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <h4 className="font-semibold truncate">{task.title}</h4>
              <Badge variant={priorityConfig.variant} className={priorityConfig.className}>
                {priorityConfig.label}
              </Badge>
            </div>

            {/* Show plan preview for waiting_approval */}
            {isWaiting && planData?.steps && (
              <div className="mt-2 space-y-1">
                <p className="text-xs font-medium text-amber-700 flex items-center gap-1">
                  <Sparkles className="w-3 h-3" />
                  Kế hoạch ({planData.steps.length} bước):
                </p>
                {planData.steps.slice(0, 3).map((step: any, i: number) => (
                  <p key={i} className="text-xs text-amber-600 flex items-center gap-1 ml-4">
                    <ArrowRight className="w-3 h-3 flex-shrink-0" />
                    {step.description}
                  </p>
                ))}
                {planData.steps.length > 3 && (
                  <p className="text-xs text-amber-500 ml-4">... và {planData.steps.length - 3} bước nữa</p>
                )}
              </div>
            )}

            {/* Show result preview for done */}
            {task.status === ('done' as TaskStatus) && task.result && (
              <p className="text-xs text-green-600 mt-1 line-clamp-2 flex items-center gap-1">
                <CheckCircle2 className="w-3 h-3" /> {String(task.result).slice(0, 100)}...
              </p>
            )}

            {/* Show error for failed */}
            {task.status === ('failed' as TaskStatus) && task.failure_reason && (
              <p className="text-xs text-red-600 mt-1 line-clamp-1 flex items-center gap-1">
                <XCircle className="w-3 h-3" /> {task.failure_reason}
              </p>
            )}

            <div className="flex items-center gap-4 text-xs text-muted-foreground mt-2">
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3" />
                {formatDistanceToNow(new Date(task.created_at), {
                  addSuffix: true,
                  locale: vi,
                })}
              </span>
              <Badge variant="outline" className={statusConfig.className}>
                {statusConfig.label}
              </Badge>
            </div>
          </div>
        </div>

        {/* Approve / Reject buttons */}
        {isWaiting && (
          <div className="flex flex-col gap-2 flex-shrink-0">
            <Button
              size="sm"
              onClick={handleApprove}
              disabled={loading}
              className="bg-green-600 hover:bg-green-700 text-white"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <ThumbsUp className="w-4 h-4 mr-1" /> Duyệt
                </>
              )}
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={handleReject}
              disabled={loading}
              className="text-red-600 border-red-300 hover:bg-red-50"
            >
              <ThumbsDown className="w-4 h-4 mr-1" /> Từ chối
            </Button>
          </div>
        )}

        {/* Loading indicator for acting tasks */}
        {task.status === ('acting' as TaskStatus) && (
          <div className="flex items-center gap-2 flex-shrink-0">
            <Loader2 className="w-5 h-5 text-blue-500 animate-spin" />
            <span className="text-xs text-blue-600 font-medium">Đang xử lý...</span>
          </div>
        )}
      </div>
    </div>
  );
}

// Task Detail View
interface TaskDetailProps {
  task: Task;
  onRefresh: () => void;
}

function TaskDetail({ task, onRefresh }: TaskDetailProps) {
  const statusConfig = getTaskStatusConfig(task.status);
  const priorityConfig = getPriorityConfig(task.priority);
  const [loading, setLoading] = useState(false);
  const planData = task.plan_data;
  const isWaiting = task.status === ('waiting_approval' as TaskStatus);
  const isOpen = task.status === ('open' as TaskStatus) && !!planData;
  const isActing = task.status === ('acting' as TaskStatus);
  const isAutoExecute = task.extra_data?.auto_execute === true;

  const handleApprove = async () => {
    setLoading(true);
    try {
      await taskService.approveTask(task.id);
      toast.success('Kế hoạch đã được duyệt. AI Agent đang thực hiện...');
      onRefresh();
    } catch (err: any) {
      toast.error(err?.message || 'Không thể duyệt task');
    } finally {
      setLoading(false);
    }
  };

  const handleReject = async () => {
    setLoading(true);
    try {
      await taskService.rejectTask(task.id);
      toast.info('Kế hoạch đã bị từ chối.');
      onRefresh();
    } catch (err: any) {
      toast.error(err?.message || 'Không thể từ chối task');
    } finally {
      setLoading(false);
    }
  };

  const handleRunNow = async () => {
    setLoading(true);
    try {
      await taskService.runTask(task.id);
      toast.success('AI Agent đã bắt đầu thực thi ngay lập tức.');
      onRefresh();
    } catch (err: any) {
      toast.error(err?.message || 'Không thể chạy task');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <DialogHeader>
        <div className="flex items-start gap-3">
          {statusConfig.icon}
          <div className="flex-1">
            <DialogTitle className="text-xl">{task.title}</DialogTitle>
            <DialogDescription>Task #{task.id}</DialogDescription>
          </div>
          <div className="flex gap-2">
            {isAutoExecute && (
              <Badge className="bg-indigo-600 hover:bg-indigo-700 animate-pulse">
                Full Agentic
              </Badge>
            )}
            <Badge variant={priorityConfig.variant} className={priorityConfig.className}>
              {priorityConfig.label}
            </Badge>
            <Badge variant="outline" className={statusConfig.className}>
              {statusConfig.label}
            </Badge>
          </div>
        </div>
      </DialogHeader>

      <div className="space-y-6 mt-4">
        {/* Description */}
        {task.description && (
          <div>
            <h4 className="text-sm font-semibold mb-2">Mô tả</h4>
            <p className="text-sm text-muted-foreground">{task.description}</p>
          </div>
        )}

        {/* Plan Steps - Main feature */}
        {planData?.steps && planData.steps.length > 0 && (
          <>
            <Separator />
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Activity className="w-5 h-5 text-blue-500" />
                <h4 className="text-sm font-semibold">Tiến độ thực thi</h4>
                <Badge variant="secondary" className="text-xs">
                  {planData.steps.length} bước
                </Badge>
              </div>

              {planData.goal && (
                <p className="text-sm text-muted-foreground mb-4">
                  <strong>Mục tiêu:</strong> {planData.goal}
                </p>
              )}

              <div className="space-y-3">
                {planData.steps.map((step: any) => (
                  <div
                    key={step.step_number}
                    className={`flex items-start gap-3 p-3 border rounded-lg transition-all ${step.status === 'completed'
                      ? 'bg-green-50 border-green-200'
                      : step.status === 'in_progress' || step.status === 'running'
                        ? 'bg-blue-50 border-blue-200 ring-1 ring-blue-300 animate-pulse'
                        : step.status === 'failed'
                          ? 'bg-red-50 border-red-200'
                          : 'bg-gray-50 border-gray-100'
                      }`}
                  >
                    <div className="flex-shrink-0 mt-0.5">
                      <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold ${step.status === 'completed'
                        ? 'bg-green-500 text-white'
                        : step.status === 'in_progress' || step.status === 'running'
                          ? 'bg-blue-500 text-white'
                          : step.status === 'failed'
                            ? 'bg-red-500 text-white'
                            : 'bg-gray-200 text-gray-500'
                        }`}>
                        {step.status === 'completed' ? <CheckCircle2 className="w-4 h-4" /> : step.step_number}
                      </div>
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <p className={`text-sm font-medium ${step.status === 'completed' ? 'text-green-700' : ''}`}>
                          {step.description}
                        </p>
                        {step.completed_at && (
                          <span className="text-[10px] text-muted-foreground">
                            {formatDistanceToNow(new Date(step.completed_at), { addSuffix: true, locale: vi })}
                          </span>
                        )}
                      </div>
                      {step.tool && (
                        <p className="text-[10px] font-mono text-blue-500 mt-1">
                          Tool: {step.tool}({JSON.stringify(step.params || {}).slice(0, 30)}...)
                        </p>
                      )}
                      {step.result && (
                        <div className="text-xs bg-white/50 p-1.5 rounded mt-2 border border-gray-100 text-muted-foreground italic">
                          {step.result}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {/* Approve / Reject Buttons */}
              {(isWaiting || isOpen) && (
                <div className="flex gap-3 mt-4 pt-4 border-t">
                  <Button
                    onClick={handleApprove}
                    disabled={loading}
                    className="flex-1 bg-green-600 hover:bg-green-700 text-white shadow-sm"
                  >
                    {loading ? (
                      <Loader2 className="w-4 h-4 animate-spin mr-2" />
                    ) : (
                      <ThumbsUp className="w-4 h-4 mr-2" />
                    )}
                    {isOpen ? 'Duyệt & Chạy ngay' : 'Duyệt & Cho phép thực thi'}
                  </Button>
                  <Button
                    onClick={handleReject}
                    disabled={loading}
                    variant="outline"
                    className="flex-1 text-red-600 border-red-300 hover:bg-red-50"
                  >
                    <ThumbsDown className="w-4 h-4 mr-2" />
                    Từ chối kế hoạch
                  </Button>
                </div>
              )}

              {/* Manual Run for Acting tasks if not progressing */}
              {isActing && !task.started_at && (
                <div className="bg-blue-50 border border-blue-100 p-4 rounded-xl mt-4">
                  <div className="flex items-center justify-between gap-4">
                    <p className="text-xs text-blue-700 flex-1">
                      Kế hoạch đã sẵn sàng nhưng Agent chưa khởi động. Bạn có muốn kích hoạt Agent ngay để tiết kiệm thời gian?
                    </p>
                    <Button 
                      size="sm" 
                      onClick={handleRunNow}
                      disabled={loading}
                      className="bg-blue-600 hover:bg-blue-700"
                    >
                      <Zap className="w-4 h-4 mr-1" /> Chạy ngay
                    </Button>
                  </div>
                </div>
              )}
            </div>
          </>
        )}

        {/* Agentic Reasoning (The "Brain" section) */}
        {task.extra_data?.agent_thoughts && task.extra_data.agent_thoughts.length > 0 && (
          <>
            <Separator />
            <div className="bg-slate-900 rounded-xl p-4 shadow-inner border-t-4 border-indigo-500">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Brain className="w-5 h-5 text-indigo-400" />
                  <h4 className="text-sm font-semibold text-slate-100">Luồng suy luận (Agentic Reasoning)</h4>
                </div>
                <Badge variant="outline" className="text-indigo-400 border-indigo-400 text-[10px] uppercase tracking-wider">
                  Live Trace
                </Badge>
              </div>
              
              <div className="space-y-4 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar">
                {task.extra_data.agent_thoughts.map((thought: any, idx: number) => (
                  <div key={idx} className="relative pl-6 border-l border-slate-700 pb-2">
                    <div className="absolute left-[-5px] top-0 w-2.5 h-2.5 rounded-full bg-indigo-500 shadow-[0_0_8px_rgba(99,102,241,0.6)]" />
                    
                    <div className="bg-slate-800/50 rounded-lg p-3 border border-slate-700/50">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-[10px] font-mono text-slate-500 uppercase">Step {thought.step}</span>
                        {thought.timestamp && (
                          <span className="text-[10px] text-slate-500">
                            {new Date(thought.timestamp).toLocaleTimeString()}
                          </span>
                        )}
                      </div>
                      
                      <p className="text-sm text-slate-200 leading-relaxed font-light italic">
                        "{thought.thought}"
                      </p>
                      
                      {thought.action && thought.action !== 'Final Answer' && (
                        <div className="mt-3 flex items-center gap-2 bg-slate-900/80 p-2 rounded border border-indigo-900/30">
                          <Terminal className="w-3.5 h-3.5 text-indigo-400" />
                          <code className="text-[11px] text-indigo-300 font-mono">
                            {thought.action}({JSON.stringify(thought.action_input || {})})
                          </code>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        <Separator />

        {/* Timeline */}
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-muted-foreground mb-1">Tạo lúc</p>
            <p className="font-medium">
              {new Date(task.created_at).toLocaleString('vi-VN')}
            </p>
          </div>
          <div>
            <p className="text-muted-foreground mb-1">Cập nhật</p>
            <p className="font-medium">
              {new Date(task.updated_at).toLocaleString('vi-VN')}
            </p>
          </div>
          {task.completed_at && (
            <div>
              <p className="text-muted-foreground mb-1">Hoàn thành</p>
              <p className="font-medium">
                {new Date(task.completed_at).toLocaleString('vi-VN')}
              </p>
            </div>
          )}
        </div>

        {/* Action History */}
        {task.action_history && task.action_history.length > 0 && (
          <>
            <Separator />
            <div>
              <h4 className="text-sm font-semibold mb-3">Lịch sử</h4>
              <div className="space-y-2">
                {task.action_history.map((action, idx) => (
                  <div key={idx} className="flex items-start gap-3 text-sm">
                    <Calendar className="w-4 h-4 text-muted-foreground mt-0.5" />
                    <div>
                      <p className="font-medium">{action.action}</p>
                      <p className="text-xs text-muted-foreground">
                        {new Date(action.timestamp).toLocaleString('vi-VN')}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Error */}
        {task.failure_reason && (
          <>
            <Separator />
            <div className="bg-red-50 border border-red-200 p-3 rounded-lg">
              <h4 className="text-sm font-semibold text-red-700 mb-1">Lỗi</h4>
              <p className="text-sm text-red-600">{task.failure_reason}</p>
            </div>
          </>
        )}

        {/* Tools Used */}
        {task.tools_used && task.tools_used.length > 0 && (
          <>
            <Separator />
            <div>
              <h4 className="text-sm font-semibold mb-2 flex items-center gap-2">
                <Wrench className="w-4 h-4" /> Tools đã sử dụng
              </h4>
              <div className="flex flex-wrap gap-2">
                {task.tools_used.map((tool, idx) => (
                  <Badge key={idx} variant="secondary" className="text-xs">
                    {tool}
                  </Badge>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Agent Trace (reasoning steps) */}
        {task.extra_data?.agent_trace?.steps && task.extra_data.agent_trace.steps.length > 0 && (
          <>
            <Separator />
            <div>
              <h4 className="text-sm font-semibold mb-3 flex items-center gap-2">
                <Brain className="w-4 h-4" /> Quá trình suy luận ({task.extra_data.agent_trace.steps.length} bước)
              </h4>
              <div className="space-y-2">
                {task.extra_data.agent_trace.steps.map((step: any, idx: number) => (
                  <div key={idx} className="border rounded p-2 text-xs bg-gray-50">
                    <p className="font-medium text-gray-700">
                      Bước {step.step}: {step.thought?.slice(0, 120)}
                      {step.thought?.length > 120 ? '...' : ''}
                    </p>
                    {step.action && step.action !== 'Final Answer' && (
                      <p className="text-blue-600 mt-1 flex items-center gap-1">
                        <Wrench className="w-3 h-3" /> {step.action}({JSON.stringify(step.action_input)?.slice(0, 80)})
                      </p>
                    )}
                    {step.observation && (
                      <p className="text-gray-500 mt-1 line-clamp-2 flex items-center gap-1">
                        <BarChart3 className="w-3 h-3" /> {step.observation.slice(0, 150)}...
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {task.result && (
          <>
            <div>
              <h4 className="text-sm font-semibold mb-2 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-green-500" />
                Kết quả cuối cùng
              </h4>
              <div className="bg-green-50/50 border border-green-200/50 p-4 rounded-xl shadow-sm">
                <ChatMarkdown content={String(task.result)} />
              </div>
            </div>
          </>
        )}
      </div>
    </>
  );
}
