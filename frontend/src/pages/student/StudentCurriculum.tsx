import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';
import { BookOpen, CheckCircle2, Clock, Lock, Loader2, Filter } from 'lucide-react';
import { useEffect, useState, useMemo } from 'react';
import { studentService, type CurriculumItem } from '@/services';
import { toast } from 'sonner';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

const statusConfig: Record<string, { icon: typeof CheckCircle2; label: string; className: string }> = {
  completed: { icon: CheckCircle2, label: 'Hoàn thành', className: 'bg-green-100 text-green-700' },
  enrolled: { icon: Clock, label: 'Đang học', className: 'bg-blue-100 text-blue-700' },
  current: { icon: Clock, label: 'Học kỳ này', className: 'bg-blue-100 text-blue-700' },
  available: { icon: Clock, label: 'Có thể đăng ký', className: 'bg-yellow-100 text-yellow-700' },
  locked: { icon: Lock, label: 'Chưa mở', className: 'bg-muted text-muted-foreground' },
};

function getStatusConf(status: string) {
  return statusConfig[status] ?? statusConfig.locked;
}

export default function StudentCurriculum() {
  const [items, setItems] = useState<CurriculumItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('all');
  const [typeFilter, setTypeFilter] = useState('all');

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const data = await studentService.getCurriculum();
        setItems(data);
      } catch {
        toast.error('Không thể tải chương trình học');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  // Group by semester (filtered)
  const filteredItems = useMemo(() => {
    return items.filter((i) => {
      const statusOk = statusFilter === 'all' || i.status === statusFilter;
      const typeOk = typeFilter === 'all' || (typeFilter === 'required' ? i.is_required : !i.is_required);
      return statusOk && typeOk;
    });
  }, [items, statusFilter, typeFilter]);

  const grouped = useMemo(() => {
    const map = new Map<number, CurriculumItem[]>();
    for (const item of filteredItems) {
      if (!map.has(item.semester)) map.set(item.semester, []);
      map.get(item.semester)!.push(item);
    }
    return Array.from(map.entries()).sort(([a], [b]) => a - b);
  }, [filteredItems]);

  const completed = items.filter((i) => i.status === 'completed').length;
  const totalCredits = items.reduce((s, i) => s + i.credits, 0);
  const completedCredits = items.filter((i) => i.status === 'completed').reduce((s, i) => s + i.credits, 0);
  const progress = totalCredits > 0 ? Math.round((completedCredits / totalCredits) * 100) : 0;

  return (
    <AppLayout title="Chương trình đào tạo" subtitle="Toàn bộ các môn học trong khung chương trình">
      <div className="space-y-6">
        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <BookOpen className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{items.length}</p>
                  <p className="text-xs text-muted-foreground">Tổng số môn học</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-green-100 p-3">
                  <CheckCircle2 className="h-5 w-5 text-green-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-green-600">{completed}/{items.length}</p>
                  <p className="text-xs text-muted-foreground">Môn đã hoàn thành</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium">Tiến độ tín chỉ</p>
                  <p className="text-sm font-bold">{completedCredits}/{totalCredits}</p>
                </div>
                <Progress value={progress} className="h-2" />
                <p className="text-xs text-muted-foreground">{progress}% hoàn thành</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Filters */}
        <div className="flex items-center gap-3 flex-wrap">
          <Filter className="h-4 w-4 text-muted-foreground" />
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-[170px]">
              <SelectValue placeholder="Trạng thái" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Tất cả trạng thái</SelectItem>
              <SelectItem value="completed">Đã hoàn thành</SelectItem>
              <SelectItem value="enrolled">Đang học</SelectItem>
              <SelectItem value="available">Có thể đăng ký</SelectItem>
              <SelectItem value="locked">Chưa mở</SelectItem>
            </SelectContent>
          </Select>
          <Select value={typeFilter} onValueChange={setTypeFilter}>
            <SelectTrigger className="w-[150px]">
              <SelectValue placeholder="Loại môn" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Tất cả</SelectItem>
              <SelectItem value="required">Bắt buộc</SelectItem>
              <SelectItem value="elective">Tự chọn</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Curriculum by semester */}
        {loading ? (
          <div className="flex items-center justify-center py-20 text-muted-foreground">
            <Loader2 className="mr-2 h-5 w-5 animate-spin" />
            Đang tải chương trình học...
          </div>
        ) : items.length === 0 ? (
          <Card>
            <CardContent className="py-20 text-center text-muted-foreground">
              Chưa có dữ liệu chương trình học
            </CardContent>
          </Card>
        ) : (
          <Accordion type="multiple" defaultValue={grouped.map(([sem]) => String(sem))}>
            {grouped.map(([semester, courses]) => {
              const semCredits = courses.reduce((s, c) => s + c.credits, 0);
              const semCompleted = courses.filter((c) => c.status === 'completed').length;
              return (
                <AccordionItem key={semester} value={String(semester)}>
                  <AccordionTrigger className="hover:no-underline">
                    <div className="flex items-center gap-4 text-left">
                      <div>
                        <h3 className="font-semibold">Học kỳ {semester}</h3>
                        <p className="text-sm text-muted-foreground">
                          {semCredits} tín chỉ • {semCompleted}/{courses.length} môn hoàn thành
                        </p>
                      </div>
                    </div>
                  </AccordionTrigger>
                  <AccordionContent>
                    <div className="space-y-2 pt-2">
                      {courses.map((course) => {
                        const conf = getStatusConf(course.status);
                        const Icon = conf.icon;
                        return (
                          <div
                            key={course.course_code}
                            className="flex items-center justify-between p-3 rounded-lg border"
                          >
                            <div className="flex items-center gap-3">
                              <Icon
                                className={`h-4 w-4 ${
                                  course.status === 'completed'
                                    ? 'text-green-600'
                                    : course.status === 'locked'
                                      ? 'text-muted-foreground'
                                      : 'text-blue-600'
                                }`}
                              />
                              <div>
                                <p className={`font-medium text-sm ${course.status === 'locked' ? 'text-muted-foreground' : ''}`}>
                                  {course.course_name}
                                </p>
                                <p className="text-xs text-muted-foreground">{course.course_code}</p>
                                {course.prerequisites && course.prerequisites.length > 0 && (
                                  <p className="text-xs text-muted-foreground mt-0.5">
                                    Tiên quyết: {course.prerequisites.join(', ')}
                                  </p>
                                )}
                              </div>
                            </div>
                            <div className="flex items-center gap-3">
                              <Badge variant="outline" className="text-xs">{course.credits} TC</Badge>
                              {course.is_required && (
                                <Badge variant="outline" className="text-xs">Bắt buộc</Badge>
                              )}
                              <Badge className={`text-xs ${conf.className}`}>{conf.label}</Badge>
                              {course.grade && (
                                <Badge className="bg-primary/10 text-primary text-xs">{course.grade}</Badge>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </AccordionContent>
                </AccordionItem>
              );
            })}
          </Accordion>
        )}
      </div>
    </AppLayout>
  );
}
