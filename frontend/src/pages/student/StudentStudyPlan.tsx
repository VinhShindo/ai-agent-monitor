import { useEffect, useMemo, useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import {
  Bot,
  Calendar,
  CheckCircle2,
  CircleDot,
  Loader2,
  RefreshCw,
  Sparkles,
  TrendingUp,
  Zap,
} from 'lucide-react';
import { studentService, type StudyPlanNode, type StudyPlan } from '@/services';
import { toast } from 'sonner';
import { StudyCoach, type StudyCoachData, type StudyTask } from '@/components/agent';

const statusColors: Record<string, string> = {
  completed: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  'in-progress': 'bg-sky-100 text-sky-700 border-sky-200',
  upcoming: 'bg-slate-100 text-slate-600 border-slate-200',
  planned: 'bg-slate-100 text-slate-600 border-slate-200',
};

const milestoneColors: Record<string, string> = {
  checkpoint: 'bg-primary/10 text-primary border-primary/20',
  internship: 'bg-orange-100 text-orange-700 border-orange-200',
  project: 'bg-purple-100 text-purple-700 border-purple-200',
  exam: 'bg-rose-100 text-rose-700 border-rose-200',
};

function TimelineNodeCard({ node, isLast }: { node: StudyPlanNode; isLast: boolean }) {
  const color = statusColors[node.status] || statusColors.upcoming;

  return (
    <div className="relative pl-8">
      {!isLast && (
        <div className="absolute left-[11px] top-8 h-full w-[2px] bg-gradient-to-b from-primary/40 to-transparent" />
      )}
      <div className="absolute left-0 top-2 flex h-6 w-6 items-center justify-center rounded-full bg-white border-2 border-primary shadow-sm">
        <CircleDot className="h-3 w-3 text-primary" />
      </div>

      <div className="rounded-2xl border bg-white/90 p-5 shadow-sm backdrop-blur">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-xs uppercase tracking-wide text-muted-foreground">{node.semester}</p>
            <h4 className="text-lg font-semibold text-slate-900">{node.title}</h4>
          </div>
          <Badge variant="outline" className={color}>
            {node.status === 'completed'
              ? 'Đã hoàn tất'
              : node.status === 'in-progress'
                ? 'Đang triển khai'
                : 'Sắp tới'}
          </Badge>
        </div>

        <p className="mt-3 text-sm text-slate-600">{node.description}</p>

        <div className="mt-4 grid gap-4 lg:grid-cols-3">
          <div className="lg:col-span-1">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Kỹ năng đạt được</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {node.skills.length > 0 ? (
                node.skills.map((skill) => (
                  <Badge key={skill} variant="secondary" className="rounded-full bg-slate-100 text-slate-700">
                    {skill}
                  </Badge>
                ))
              ) : (
                <p className="text-xs text-muted-foreground">Đang cập nhật</p>
              )}
            </div>
          </div>
          <div className="lg:col-span-1">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Mốc cần lưu ý</p>
            <div className="mt-2 space-y-2">
              {node.milestones.length > 0 ? (
                node.milestones.map((milestone) => (
                  <div
                    key={milestone.label}
                    className={`inline-flex w-full items-center justify-between rounded-xl border px-3 py-2 text-xs font-medium ${milestoneColors[milestone.milestone_type || 'checkpoint'] || milestoneColors.checkpoint}`}
                  >
                    <span>{milestone.label}</span>
                    {milestone.deadline && <span className="text-[11px] opacity-80">{milestone.deadline}</span>}
                  </div>
                ))
              ) : (
                <p className="text-xs text-muted-foreground">Chưa có milestone</p>
              )}
            </div>
          </div>
          <div className="lg:col-span-1">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Định hướng nghề nghiệp</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {node.career_roles.length > 0 ? (
                node.career_roles.map(role => (
                  <Badge key={role} variant="outline" className="rounded-full border-primary/40 text-primary">
                    {role}
                  </Badge>
                ))
              ) : (
                <p className="text-xs text-muted-foreground">AI sẽ bổ sung sau</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function StudentStudyPlan() {
  const [studyPlan, setStudyPlan] = useState<StudyPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);

  const fetchStudyPlan = async (isRefresh = false) => {
    try {
      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }
      setError(null);
      const data = await studentService.getStudyPlan({ regenerate: isRefresh });
      setStudyPlan(data);
    } catch (err) {
      console.error(err);
      setError('Không thể tải kế hoạch học tập. Vui lòng thử lại.');
      toast.error('Không thể tải kế hoạch học tập');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchStudyPlan();
  }, []);

  const aiPlan = studyPlan?.ai_plan;

  const handleRegeneratePlan = async () => {
    try {
      setGenerating(true);
      const data = await studentService.regenerateStudyPlan();
      setStudyPlan(data);
      toast.success('Đã tạo lại lộ trình học tập với dữ liệu mới nhất.');
    } catch (err) {
      console.error(err);
      toast.error('Không thể tạo lại lộ trình. Vui lòng thử lại.');
    } finally {
      setGenerating(false);
    }
  };

  const plannedCredits = useMemo(() => {
    if (!studyPlan?.semesters) return 0;
    return studyPlan.semesters.reduce(
      (total, semester) =>
        total +
        semester.courses.reduce((acc, course) => acc + (course.status !== 'completed' ? course.credits : 0), 0),
      0,
    );
  }, [studyPlan]);

  // Build StudyCoach data from study plan
  const [coachTasks, setCoachTasks] = useState<StudyTask[]>([]);

  const studyCoachData = useMemo((): StudyCoachData | null => {
    if (!studyPlan?.semesters) return null;

    // Find current semester (last one with in-progress courses)
    const currentSemester = studyPlan.semesters.find(sem =>
      sem.courses.some(c => c.status === 'in-progress')
    );
    if (!currentSemester) return null;

    // Generate tasks from current semester courses (only if not initialized)
    if (coachTasks.length === 0) {
      const tasks: StudyTask[] = currentSemester.courses
        .filter(c => c.status === 'in-progress')
        .flatMap((course, _ci) => {
          const types: Array<StudyTask['type']> = ['assignment', 'review', 'reading'];
          return types.map((type, ti) => ({
            id: `${course.course_code}-${type}-${ti}`,
            title: type === 'assignment' ? `Bài tập ${course.course_name}`
              : type === 'review' ? `Ôn tập ${course.course_name}`
                : `Đọc tài liệu ${course.course_name}`,
            courseCode: course.course_code,
            type,
            priority: type === 'assignment' ? 'high' as const : type === 'review' ? 'medium' as const : 'low' as const,
            estimatedMinutes: type === 'assignment' ? 90 : type === 'review' ? 60 : 45,
            isCompleted: false,
          }));
        });
      setCoachTasks(tasks);
    }

    const completedCount = coachTasks.filter(t => t.isCompleted).length;

    return {
      weekLabel: `Tuần hiện tại — HK ${currentSemester.semester}`,
      tasks: coachTasks,
      weeklyGoals: [
        { id: 'study', title: 'Giờ học', targetValue: 20, currentValue: Math.round(studyPlan.progress_percent * 0.2), unit: 'giờ', icon: 'study_hours' },
        { id: 'tasks', title: 'Công việc', targetValue: coachTasks.length, currentValue: completedCount, unit: 'việc', icon: 'tasks' },
      ],
      tips: [
        { id: 'tip1', title: 'Pomodoro', content: 'Hãy chia nhỏ thời gian học thành các phiên 25 phút, nghỉ 5 phút giữa mỗi phiên để duy trì sự tập trung.', category: 'productivity' },
        { id: 'tip2', title: 'Spaced Repetition', content: 'Ôn tập lại kiến thức sau 1 ngày, 3 ngày, 1 tuần sẽ giúp ghi nhớ lâu hơn gấp 3-5 lần so với nhồi nhét.', category: 'technique' },
        { id: 'tip3', title: 'Giải lao đúng cách', content: 'Nghỉ ngơi giữa giờ học bằng cách đi bộ, uống nước thay vì lướt điện thoại — giúp não phục hồi nhanh hơn.', category: 'health' },
      ],
      streakDays: Math.max(1, Math.round(studyPlan.progress_percent / 10)),
      weeklyStudyMinutes: Math.round(studyPlan.progress_percent * 12),
      weeklyTargetMinutes: 1200, // 20h target
    };
  }, [studyPlan, coachTasks]);

  const handleToggleTask = (taskId: string, completed: boolean) => {
    setCoachTasks(prev => prev.map(t => t.id === taskId ? { ...t, isCompleted: completed } : t));
  };

  if (loading) {
    return (
      <AppLayout title="Lộ trình học tập" subtitle="Kế hoạch học tập cá nhân với gợi ý từ AI">
        <div className="space-y-4">
          {Array.from({ length: 4 }).map((_, idx) => (
            <div key={idx} className="h-32 w-full animate-pulse rounded-2xl bg-slate-100" />
          ))}
        </div>
      </AppLayout>
    );
  }

  if (error || !studyPlan) {
    return (
      <AppLayout title="Lộ trình học tập" subtitle="Kế hoạch học tập cá nhân với gợi ý từ AI">
        <Card className="border-destructive/30 bg-destructive/10">
          <CardHeader>
            <CardTitle className="text-destructive">Không thể tải dữ liệu</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-destructive/80">{error}</p>
            <Button onClick={() => fetchStudyPlan()} variant="destructive">
              Thử lại
            </Button>
          </CardContent>
        </Card>
      </AppLayout>
    );
  }

  const lastGenerated = studyPlan.ai_plan_generated_at
    ? new Date(studyPlan.ai_plan_generated_at)
    : null;

  return (
    <AppLayout
      title="Lộ trình học tập"
      subtitle="AI mô phỏng kế hoạch theo dạng timeline - dễ nhìn, rõ milestone và phụ thuộc."
      action={
        <Button
          variant="outline"
          size="sm"
          onClick={() => fetchStudyPlan(true)}
          disabled={refreshing || generating}
          className="gap-2"
        >
          {refreshing ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
          Đồng bộ dữ liệu CTĐT
        </Button>
      }
    >
      <div className="space-y-6">
        <Card className="border-slate-200 bg-white">
          <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
            <div>
              <p className="text-xs uppercase text-muted-foreground">Bản đồ AI</p>
              <p className="text-base font-semibold text-slate-900">
                {lastGenerated ? (
                  <>
                    Được tạo lúc{' '}
                    {lastGenerated.toLocaleString('vi-VN', {
                      hour: '2-digit',
                      minute: '2-digit',
                      day: '2-digit',
                      month: '2-digit',
                      year: 'numeric',
                    })}
                  </>
                ) : (
                  'Chưa có bản đồ nào'
                )}
              </p>
              <p className="text-sm text-muted-foreground">
                Nhấn "Tạo lại lộ trình" để sinh bản đồ mới theo dữ liệu hiện tại.
              </p>
            </div>
            <Button
              onClick={handleRegeneratePlan}
              disabled={generating}
              className="gap-2"
            >
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {generating ? 'Đang tạo lại...' : 'Tạo lại lộ trình AI'}
            </Button>
          </CardContent>
        </Card>

        <div className="grid gap-4 md:grid-cols-4">
          <Card className="bg-gradient-to-br from-primary/10 via-white to-white border-primary/20">
            <CardHeader className="pb-2">
              <p className="text-xs font-semibold uppercase text-primary">Tiến độ tích lũy</p>
            </CardHeader>
            <CardContent className="flex items-center gap-6">
              <div
                className="relative h-24 w-24 rounded-full"
                style={{
                  background: `conic-gradient(var(--primary) ${studyPlan.progress_percent * 3.6}deg, rgba(226,232,240,0.8) 0deg)`,
                }}
              >
                <div className="absolute inset-2 rounded-full bg-white flex flex-col items-center justify-center">
                  <span className="text-xl font-bold text-slate-900">{studyPlan.progress_percent}%</span>
                  <span className="text-[11px] text-muted-foreground">Hoàn thành</span>
                </div>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Tín chỉ đã hoàn thành</p>
                <p className="text-2xl font-bold text-slate-900">
                  {studyPlan.total_credits_earned}/{studyPlan.total_credits_required}
                </p>
                <p className="text-xs text-emerald-600 mt-1">+{plannedCredits} TC trong pipeline</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="flex h-full flex-col justify-between py-5">
              <div className="flex items-center gap-3">
                <div className="rounded-2xl bg-slate-100 p-3">
                  <Bot className="h-5 w-5 text-slate-700" />
                </div>
                <div>
                  <p className="text-xs uppercase text-muted-foreground">Trạng thái AI</p>
                  <p className="text-base font-semibold text-slate-900">
                    {aiPlan ? 'Đã đồng bộ' : 'Chưa có bản đồ AI'}
                  </p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground">
                {aiPlan
                  ? 'AI cập nhật bản đồ lộ trình dựa trên CTĐT + tiến độ thực tế.'
                  : 'Nhấn “Làm mới AI Plan” để tạo bản đồ học tập.'}
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="flex h-full flex-col justify-between py-5">
              <div className="flex items-center gap-3">
                <div className="rounded-2xl bg-emerald-100 p-3">
                  <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                </div>
                <div>
                  <p className="text-xs uppercase text-muted-foreground">Học kỳ hiện tại</p>
                  <p className="text-base font-semibold text-slate-900">HK {studyPlan?.semesters?.length || '-'}</p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground">
                Nhìn tổng quan toàn bộ hành trình học, tránh dồn môn và bỏ sót mốc quan trọng.
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="flex h-full flex-col justify-between py-5">
              <div className="flex items-center gap-3">
                <div className="rounded-2xl bg-lime-100 p-3">
                  <Zap className="h-5 w-5 text-lime-600" />
                </div>
                <div>
                  <p className="text-xs uppercase text-muted-foreground">Focus</p>
                  <p className="text-base font-semibold text-slate-900">
                    {aiPlan?.recommendations?.[0]?.focus_area || 'Cập nhật sau'}
                  </p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground">
                {aiPlan?.recommendations?.[0]?.summary || 'AI sẽ đưa ra ưu tiên ngay khi có dữ liệu.'}
              </p>
            </CardContent>
          </Card>
        </div>

        {aiPlan && (
          <Card className="border-primary/30 shadow-lg shadow-primary/5">
            <CardHeader className="gap-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-primary">
                <Sparkles className="h-4 w-4" />
                NeuroRoute - AI Timeline
              </div>
              <CardTitle className="text-2xl">Bản đồ lộ trình theo dạng cây thời gian</CardTitle>
              <p className="text-sm text-muted-foreground">{aiPlan.overview}</p>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="relative rounded-3xl border bg-gradient-to-b from-white via-white to-primary/5 p-6">
                <div className="absolute inset-x-6 top-10 border-t border-dashed border-primary/30" />
                <div className="space-y-6">
                  {aiPlan.timeline.map((node, index) => (
                    <TimelineNodeCard key={node.id} node={node} isLast={index === aiPlan.timeline.length - 1} />
                  ))}
                </div>
              </div>

              {aiPlan.dependencies?.length > 0 && (
                <div className="rounded-2xl border bg-white p-4">
                  <h4 className="text-sm font-semibold text-slate-900">Liên kết giữa các giai đoạn</h4>
                  <div className="mt-3 flex flex-wrap gap-3">
                    {aiPlan.dependencies.map((dependency) => (
                      <div
                        key={`${dependency.source}-${dependency.target}`}
                        className="flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-4 py-2 text-sm text-primary"
                      >
                        <span className="font-semibold">{dependency.source}</span>
                        <span className="text-xs text-primary/70">{dependency.label || '→'}</span>
                        <span className="font-semibold">{dependency.target}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        <div className="grid gap-6 lg:grid-cols-5">
          <Card className="lg:col-span-3">
            <CardHeader>
              <CardTitle className="text-xl">Chi tiết CTĐT theo từng học kỳ</CardTitle>
              <p className="text-sm text-muted-foreground">Theo dõi trạng thái từng môn: đã hoàn tất, đang học, hay còn kế hoạch.</p>
            </CardHeader>
            <CardContent className="space-y-6">
              {studyPlan.semesters.length === 0 ? (
                <p className="text-sm text-muted-foreground">Chưa có dữ liệu CTĐT cho khóa/ngành của bạn.</p>
              ) : (
                studyPlan.semesters.map((semester) => (
                  <div key={semester.semester} className="rounded-2xl border p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="rounded-full bg-primary/10 px-3 py-1 text-sm font-semibold text-primary">
                          HK {semester.semester}
                        </div>
                        <div className="text-xs font-medium text-muted-foreground">
                          {semester.courses.length} học phần
                        </div>
                      </div>
                      <div className="text-xs text-muted-foreground">
                        {semester.courses.reduce((sum, course) => sum + course.credits, 0)} tín chỉ
                      </div>
                    </div>
                    <Separator className="my-4" />
                    <div className="space-y-3">
                      {semester.courses.map((course) => (
                        <div key={course.course_code} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-dashed border-slate-200 bg-slate-50/60 px-3 py-2">
                          <div>
                            <p className="text-sm font-semibold text-slate-900">
                              {course.course_name} <span className="text-xs text-muted-foreground">({course.course_code})</span>
                            </p>
                            <div className="mt-1 flex items-center gap-2 text-xs text-muted-foreground">
                              <Badge variant="outline" className="bg-white">{course.credits} TC</Badge>
                              {course.is_required ? (
                                <span className="text-amber-600">Bắt buộc</span>
                              ) : (
                                <span className="text-slate-500">Tự chọn</span>
                              )}
                            </div>
                          </div>
                          <Badge
                            className={
                              course.status === 'completed'
                                ? 'bg-emerald-100 text-emerald-700'
                                : course.status === 'in-progress'
                                  ? 'bg-sky-100 text-sky-700'
                                  : 'bg-slate-100 text-slate-600'
                            }
                          >
                            {course.status === 'completed'
                              ? 'Đã học'
                              : course.status === 'in-progress'
                                ? 'Đang học'
                                : 'Chưa học'}
                          </Badge>
                        </div>
                      ))}
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <div className="space-y-6 lg:col-span-2">
            <Card className="border-primary/20 bg-primary/5">
              <CardHeader className="space-y-2">
                <div className="flex items-center gap-2 text-sm font-semibold text-primary">
                  <TrendingUp className="h-4 w-4" />
                  AI Priority Board
                </div>
                <CardTitle>Gợi ý hành động từ AI</CardTitle>
                <p className="text-sm text-muted-foreground">
                  Các khuyến nghị ưu tiên cao giúp bạn giữ nhịp độ học tập ổn định.
                </p>
              </CardHeader>
              <CardContent className="space-y-4">
                {aiPlan?.recommendations?.length ? (
                  aiPlan.recommendations.map((rec) => (
                    <div key={rec.focus_area} className="rounded-2xl border border-primary/20 bg-white/80 p-4 shadow-sm">
                      <div className="flex items-center justify-between">
                        <h4 className="text-base font-semibold text-slate-900">{rec.focus_area}</h4>
                        <Badge
                          variant={rec.priority === 'high' ? 'default' : 'secondary'}
                          className={rec.priority === 'high' ? 'bg-destructive text-destructive-foreground' : ''}
                        >
                          {rec.priority === 'high' ? 'Ưu tiên' : rec.priority === 'medium' ? 'Quan trọng' : 'Theo dõi'}
                        </Badge>
                      </div>
                      <p className="mt-2 text-sm text-muted-foreground">{rec.summary}</p>
                      <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-600">
                        {rec.actions.map((action) => (
                          <li key={action}>{action}</li>
                        ))}
                      </ul>
                    </div>
                  ))
                ) : (
                  <div className="rounded-2xl border border-dashed border-primary/30 bg-white/70 p-6 text-center text-sm text-muted-foreground">
                    AI sẽ hiển thị các gợi ý ưu tiên ngay khi có dữ liệu timeline đầy đủ.
                  </div>
                )}
              </CardContent>
            </Card>

            <Card className="border-slate-200 bg-white">
              <CardHeader>
                <CardTitle className="text-lg">Định hướng ngành nghề</CardTitle>
                <p className="text-sm text-muted-foreground">
                  AI gợi ý các vai trò có thể theo đuổi, điều kiện mở khóa và kỹ năng trọng tâm.
                </p>
              </CardHeader>
              <CardContent className="space-y-4">
                {aiPlan?.career_paths?.length ? (
                  aiPlan.career_paths.map(path => (
                    <div key={path.role} className="rounded-2xl border border-dashed border-slate-200 p-4">
                      <div className="flex items-center justify-between gap-2">
                        <h4 className="text-base font-semibold text-slate-900">{path.role}</h4>
                        <Badge variant="outline" className="text-xs">
                          {path.readiness}
                        </Badge>
                      </div>
                      <p className="mt-2 text-sm text-muted-foreground">{path.description}</p>
                      <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-600">
                        {path.key_skills.map(skill => (
                          <span key={skill} className="rounded-full bg-slate-100 px-3 py-1">
                            {skill}
                          </span>
                        ))}
                      </div>
                      {path.unlocked_after.length > 0 && (
                        <p className="mt-3 text-xs text-primary">
                          Mở khóa sau: {path.unlocked_after.join(', ')}
                        </p>
                      )}
                      <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-600">
                        {path.suggested_actions.map(action => (
                          <li key={action}>{action}</li>
                        ))}
                      </ul>
                      {path.hiring_trend && (
                        <p className="mt-3 text-xs text-emerald-600">Xu hướng tuyển dụng: {path.hiring_trend}</p>
                      )}
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-muted-foreground">
                    AI sẽ đề xuất nghề nghiệp phù hợp sau khi đủ dữ liệu timeline.
                  </p>
                )}
              </CardContent>
            </Card>

            {/* Study Coach Widget */}
            {studyCoachData && (
              <Card className="border-violet-200/50 bg-gradient-to-br from-white to-violet-50/20">
                <CardContent className="p-4">
                  <StudyCoach
                    data={studyCoachData}
                    onToggleTask={handleToggleTask}
                  />
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
