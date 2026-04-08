import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Calendar, Clock, Loader2, BookOpen, MapPin, Users, RefreshCw } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { lecturerService, type CourseSection } from '@/services';

const weekDays = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'CN'];
const sessions = [
  { label: 'Sáng', periods: [1, 2, 3, 4, 5] },
  { label: 'Chiều', periods: [6, 7, 8, 9, 10] }
];

const COLORS = [
  'bg-blue-50 border-blue-400 text-blue-900 hover:bg-blue-100',
  'bg-green-50 border-green-400 text-green-900 hover:bg-green-100',
  'bg-purple-50 border-purple-400 text-purple-900 hover:bg-purple-100',
  'bg-orange-50 border-orange-400 text-orange-900 hover:bg-orange-100',
  'bg-pink-50 border-pink-400 text-pink-900 hover:bg-pink-100',
  'bg-teal-50 border-teal-400 text-teal-900 hover:bg-teal-100',
  'bg-yellow-50 border-yellow-400 text-yellow-900 hover:bg-yellow-100',
  'bg-indigo-50 border-indigo-400 text-indigo-900 hover:bg-indigo-100',
  'bg-rose-50 border-rose-400 text-rose-900 hover:bg-rose-100',
  'bg-cyan-50 border-cyan-400 text-cyan-900 hover:bg-cyan-100',
];

export default function LecturerTimetable() {
  const [loading, setLoading] = useState(true);
  const [sections, setSections] = useState<CourseSection[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  useEffect(() => {
    const fetchSections = async () => {
      try {
        setLoading(true);
        setError(null);
        const data = await lecturerService.getSections();
        setSections(data);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải thời khóa biểu giảng viên';
        setError(message);
        setSections([]);
        toast.error(message);
      } finally {
        setLoading(false);
      }
    };

    fetchSections();
  }, [retryToken]);

  const timetableSections = sections.filter(s => s.day_of_week && s.start_period && s.end_period);

  const colorMap: Record<number, string> = {};
  timetableSections.forEach((s, i) => {
    if (!(s.id in colorMap)) colorMap[s.id] = COLORS[i % COLORS.length];
  });

  return (
    <AppLayout title="Thời khóa biểu" subtitle="Lịch dạy và quản lý lớp học phần">
      <div className="space-y-6">
        <Tabs defaultValue="timetable">
          <TabsList>
            <TabsTrigger value="timetable">Lịch dạy</TabsTrigger>
            <TabsTrigger value="list">
              Danh sách lớp
              {sections.length > 0 && <Badge className="ml-2">{sections.length}</Badge>}
            </TabsTrigger>
          </TabsList>

          <TabsContent value="timetable" className="mt-4">
            <Card>
              <CardHeader className="py-4">
                <CardTitle className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-2">
                    <Calendar className="h-5 w-5 text-primary" />
                    Thời khóa biểu học kỳ hiện tại
                  </span>
                  <Button variant="outline" size="sm" onClick={() => setRetryToken(t => t + 1)}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Làm mới
                  </Button>
                </CardTitle>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <div className="flex items-center justify-center py-12">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : error ? (
                  <div className="text-center py-8">
                    <p className="text-destructive mb-4">{error}</p>
                    <Button variant="outline" onClick={() => setRetryToken(t => t + 1)}>Thử lại</Button>
                  </div>
                ) : timetableSections.length === 0 ? (
                  <p className="text-center text-muted-foreground py-8">Bạn chưa có lịch dạy hoặc chưa được phân công lớp có thông tin tiết học</p>
                ) : (
                  <div className="overflow-x-auto">
                    <div className="min-w-[900px]">
                      <div className="grid grid-cols-8 gap-3 mb-3">
                        <div className="p-3 text-center font-semibold text-muted-foreground bg-gradient-to-br from-slate-50 to-slate-100 rounded-xl border-2 border-slate-200">
                          <Clock className="h-5 w-5 mx-auto" />
                        </div>
                        {weekDays.map((day, index) => (
                          <div
                            key={day}
                            className={`p-3 text-center font-bold rounded-xl border-2 transition-all ${
                              new Date().getDay() === index + 1
                                ? 'bg-gradient-to-br from-primary to-primary/80 text-primary-foreground border-primary shadow-lg scale-105'
                                : 'bg-gradient-to-br from-slate-50 to-slate-100 border-slate-200 hover:border-slate-300'
                            }`}
                          >
                            {day}
                          </div>
                        ))}
                      </div>

                      {sessions.map(session => (
                        <div key={session.label} className="mb-4">
                          <div className="grid grid-cols-8 gap-3 mb-3">
                            <div className="p-4 text-center font-bold text-slate-700 bg-gradient-to-br from-amber-50 to-amber-100 rounded-xl border-2 border-amber-300 flex items-center justify-center">
                              {session.label}
                              <span className="ml-2 text-xs font-normal opacity-75">(Tiết {session.periods[0]}-{session.periods[session.periods.length - 1]})</span>
                            </div>
                            {weekDays.map((_, dayIndex) => {
                              const item = timetableSections.find(
                                s => s.day_of_week === dayIndex + 1 &&
                                  s.start_period &&
                                  session.periods.includes(s.start_period)
                              );

                              if (item) {
                                return (
                                  <div
                                    key={`${dayIndex}-${session.label}`}
                                    className={`p-4 rounded-xl border-2 shadow-md transition-all cursor-pointer ${colorMap[item.id]}`}
                                  >
                                    <p className="font-bold text-base leading-tight mb-2">{item.course?.name ?? 'Môn học'}</p>
                                    <p className="text-xs font-semibold opacity-80 mb-2">{item.course?.code}</p>
                                    <div className="flex items-center gap-1 text-xs font-medium opacity-75 mb-2">
                                      <span className="px-2 py-1 bg-white/60 rounded-md font-mono">{item.code}</span>
                                    </div>
                                    {item.room && (
                                      <div className="flex items-center gap-1.5 text-xs font-medium opacity-75 mb-2">
                                        <MapPin className="h-3.5 w-3.5" />
                                        <span className="px-2 py-1 bg-white/60 rounded-md">{item.room}</span>
                                      </div>
                                    )}
                                    <p className="text-xs font-medium opacity-75 mt-2">Tiết {item.start_period}–{item.end_period}</p>
                                  </div>
                                );
                              }

                              return (
                                <div
                                  key={`${dayIndex}-${session.label}`}
                                  className="min-h-[140px] bg-slate-50/50 rounded-xl border-2 border-dashed border-slate-200"
                                />
                              );
                            })}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            <div className="grid gap-4 md:grid-cols-3 mt-4">
              <Card>
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-primary/10 p-3">
                      <BookOpen className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <p className="text-2xl font-bold">{sections.length}</p>
                      <p className="text-sm text-muted-foreground">Lớp học phần</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-green-100 p-3">
                      <Clock className="h-5 w-5 text-green-700" />
                    </div>
                    <div>
                      <p className="text-2xl font-bold">{timetableSections.length}</p>
                      <p className="text-sm text-muted-foreground">Buổi dạy/tuần</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-blue-100 p-3">
                      <Users className="h-5 w-5 text-blue-700" />
                    </div>
                    <div>
                      <p className="text-2xl font-bold">{sections.reduce((sum, s) => sum + (s.current_students || 0), 0)}</p>
                      <p className="text-sm text-muted-foreground">Sinh viên đang dạy</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="list" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BookOpen className="h-5 w-5 text-primary" />
                  Tất cả lớp học phần
                </CardTitle>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <div className="flex items-center justify-center py-12">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : error ? (
                  <div className="text-center py-8">
                    <p className="text-destructive mb-4">{error}</p>
                    <Button variant="outline" onClick={() => setRetryToken(t => t + 1)}>Thử lại</Button>
                  </div>
                ) : sections.length === 0 ? (
                  <p className="text-center text-muted-foreground py-8">Bạn chưa được phân công lớp học phần nào trong kỳ này</p>
                ) : (
                  <div className="space-y-3">
                    {sections.map(s => (
                      <div key={s.id} className="group flex items-start justify-between p-5 rounded-xl border-2 hover:border-primary/50 hover:shadow-lg transition-all duration-200 bg-gradient-to-br from-card to-card/50">
                        <div className="space-y-2 flex-1">
                          <div className="flex items-start gap-3">
                            <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                              <BookOpen className="h-5 w-5 text-primary" />
                            </div>
                            <div className="flex-1">
                              <p className="font-bold text-base leading-tight">{s.course?.name}</p>
                              <div className="flex flex-wrap gap-2 mt-2">
                                <span className="text-xs font-mono font-semibold px-2 py-1 bg-primary/10 text-primary rounded-md">{s.code}</span>
                                <span className="text-xs font-medium px-2 py-1 bg-slate-100 text-slate-700 rounded-md">{s.course?.code}</span>
                                <span className="text-xs font-medium px-2 py-1 bg-blue-100 text-blue-700 rounded-md">{s.course?.credits} TC</span>
                              </div>
                            </div>
                          </div>
                          <div className="flex flex-wrap gap-3 text-sm text-muted-foreground ml-13">
                            {s.day_of_week && (
                              <span className="flex items-center gap-1.5 font-medium">
                                <Calendar className="h-4 w-4 text-primary" />
                                {weekDays[s.day_of_week - 1]}
                              </span>
                            )}
                            {s.start_period && s.end_period && (
                              <span className="flex items-center gap-1.5 font-medium">
                                <Clock className="h-4 w-4 text-green-600" />
                                Tiết {s.start_period}–{s.end_period}
                              </span>
                            )}
                            {s.room && (
                              <span className="flex items-center gap-1.5 font-medium">
                                <MapPin className="h-4 w-4 text-orange-600" />
                                {s.room}
                              </span>
                            )}
                          </div>
                        </div>
                        <div className="text-right space-y-2 flex-shrink-0 ml-4">
                          <div className="flex items-center gap-2 justify-end">
                            <Users className="h-4 w-4 text-blue-600" />
                            <p className="text-lg font-bold text-blue-600">{s.current_students}</p>
                          </div>
                          <p className="text-xs text-muted-foreground">sinh viên</p>
                          <Badge variant={s.status === 'open' ? 'default' : 'secondary'} className="text-xs">
                            {s.status === 'open' ? 'Đang mở' : s.status}
                          </Badge>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </AppLayout>
  );
}
