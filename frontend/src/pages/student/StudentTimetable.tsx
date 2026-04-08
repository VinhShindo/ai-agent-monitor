import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Calendar, Clock, Loader2, BookOpen, MapPin, Download, ExternalLink, Users } from 'lucide-react';
import { useState, useEffect } from 'react';
import { studentService, TimetableItem, ExamScheduleItem } from '@/services';
import {
  makeTimetableIcs, makeExamsIcs, downloadIcs, openExamInGoogleCalendar,
} from '@/lib/calendarExport';

const weekDays = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'CN'];
const periods = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
const sessions = [
  { label: 'Sáng', periods: [1, 2, 3, 4, 5] },
  { label: 'Chiều', periods: [6, 7, 8, 9, 10, 11, 12] }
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

export default function StudentTimetable() {
  const [loading, setLoading] = useState(true);
  const [timetable, setTimetable] = useState<TimetableItem[]>([]);
  const [examSchedule, setExamSchedule] = useState<ExamScheduleItem[]>([]);
  const [examLoading, setExamLoading] = useState(true);

  useEffect(() => {
    const fetchTimetable = async () => {
      try {
        const data = await studentService.getTimetable();
        setTimetable(data);
      } catch (error) {
        console.error('Error fetching timetable:', error);
      } finally {
        setLoading(false);
      }
    };
    const fetchExam = async () => {
      try {
        const data = await studentService.getExamSchedule();
        setExamSchedule(data);
      } catch (error) {
        console.error('Error fetching exam schedule:', error);
      } finally {
        setExamLoading(false);
      }
    };
    fetchTimetable();
    fetchExam();
  }, []);

  const getClassForSlot = (dayIndex: number, period: number) => {
    return timetable.find(
      item => item.day_of_week === dayIndex && 
              period >= item.start_period && 
              period <= item.end_period
    );
  };

  const isStartPeriod = (dayIndex: number, period: number) => {
    const item = timetable.find(
      t => t.day_of_week === dayIndex && t.start_period === period
    );
    return item;
  };

  const getRowSpan = (item: TimetableItem) => {
    return (item.end_period - item.start_period) + 1;
  };

  const colorMap: Record<string, string> = {};
  timetable.forEach((item, i) => {
    if (!(item.course_code in colorMap)) {
      colorMap[item.course_code] = COLORS[Object.keys(colorMap).length % COLORS.length];
    }
  });

  const uniqueCourses = [...new Set(timetable.map(t => t.course_code))];

  const examTypeLabel = (type: string) => type === 'midterm' ? 'Giữa kỳ' : 'Cuối kỳ';
  const examTypeBadge = (type: string) => type === 'midterm'
    ? 'bg-yellow-100 text-yellow-700'
    : 'bg-red-100 text-red-700';

  const handleExportTimetable = () => {
    const ics = makeTimetableIcs(timetable);
    downloadIcs(ics, `lich-hoc-${new Date().toISOString().slice(0,10)}.ics`);
  };

  const handleExportExams = () => {
    const ics = makeExamsIcs(examSchedule);
    downloadIcs(ics, `lich-thi-${new Date().toISOString().slice(0,10)}.ics`);
  };

  return (
    <AppLayout title="Thời khóa biểu" subtitle="Lịch học và lịch thi học kỳ hiện tại">
      <div className="space-y-6">
        <Tabs defaultValue="timetable">
          <TabsList>
            <TabsTrigger value="timetable">Lịch học</TabsTrigger>
            <TabsTrigger value="exam">
              Lịch thi
              {examSchedule.length > 0 && (
                <Badge className="ml-2">{examSchedule.length}</Badge>
              )}
            </TabsTrigger>
          </TabsList>

          {/* TAB LỊCH HỌC */}
          <TabsContent value="timetable" className="mt-4">
        <Card>
          <CardHeader className="py-4">
            <div className="flex items-center justify-between gap-3 flex-wrap">
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-5 w-5 text-primary" />
                Thời khóa biểu học kỳ hiện tại
              </CardTitle>
              {timetable.length > 0 && (
                <Button
                  size="sm"
                  variant="outline"
                  className="gap-1.5"
                  onClick={handleExportTimetable}
                >
                  <Download className="h-3.5 w-3.5" />
                  Tải lịch học (.ics)
                </Button>
              )}
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-6 w-6 animate-spin" />
              </div>
            ) : timetable.length === 0 ? (
              <p className="text-center text-muted-foreground py-8">Chưa có lịch học</p>
            ) : (
              <div className="overflow-x-auto">
                <div className="min-w-[900px]">
                  {/* Header */}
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

                  {/* Sessions (Morning & Afternoon) */}
                  {sessions.map(session => (
                    <div key={session.label} className="mb-4">
                      <div className="grid grid-cols-8 gap-3 mb-3">
                        <div className="p-4 text-center font-bold text-slate-700 bg-gradient-to-br from-amber-50 to-amber-100 rounded-xl border-2 border-amber-300 flex flex-col items-center justify-center">
                          <span className="text-base">{session.label}</span>
                          <span className="text-[10px] font-normal opacity-75">(Tiết {session.periods[0]}-{session.periods[session.periods.length - 1]})</span>
                        </div>
                        {weekDays.map((_, dayIndex) => {
                          // In student view, one class might start in this session
                          const item = timetable.find(
                            t => t.day_of_week === dayIndex + 1 && 
                                 session.periods.includes(t.start_period)
                          );

                          if (item) {
                            return (
                              <div
                                key={`${dayIndex}-${session.label}`}
                                className={`p-4 rounded-xl border-2 shadow-md transition-all cursor-pointer ${colorMap[item.course_code]}`}
                              >
                                <p className="font-bold text-sm leading-tight mb-2">
                                  {item.course_name}
                                </p>
                                <p className="text-[10px] font-semibold opacity-80 mb-2">{item.course_code}</p>
                                <div className="flex flex-col gap-1.5 opacity-90">
                                  {item.room && (
                                    <div className="flex items-center gap-1.5 text-[10px] font-medium">
                                      <MapPin className="h-3 w-3" />
                                      <span className="px-1.5 py-0.5 bg-white/60 rounded-md">{item.room}</span>
                                    </div>
                                  )}
                                  {item.lecturer_name && (
                                    <div className="flex items-center gap-1.5 text-[10px] font-medium leading-none">
                                      <Users className="h-3 w-3" />
                                      <span className="truncate">{item.lecturer_name}</span>
                                    </div>
                                  )}
                                </div>
                                <p className="text-[10px] font-bold mt-2 pt-2 border-t border-black/5">
                                  Tiết {item.start_period}-{item.end_period}
                                </p>
                              </div>
                            );
                          }

                          return (
                            <div key={`${dayIndex}-${session.label}`} className="min-h-[140px] bg-slate-50/30 rounded-xl border-2 border-dashed border-slate-200/60" />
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

        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-3 mt-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <Calendar className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{uniqueCourses.length}</p>
                  <p className="text-sm text-muted-foreground">Môn học</p>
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
                  <p className="text-2xl font-bold">{timetable.length}</p>
                  <p className="text-sm text-muted-foreground">Buổi học/tuần</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-blue-100 p-3">
                  <Calendar className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-bold">
                    {timetable.reduce((sum, t) => sum + (t.end_period - t.start_period + 1), 0)}
                  </p>
                  <p className="text-sm text-muted-foreground">Tổng số tiết/tuần</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
          </TabsContent>

          {/* TAB LỊCH THI */}
          <TabsContent value="exam" className="mt-4">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between gap-3 flex-wrap">
                  <CardTitle className="flex items-center gap-2">
                    <BookOpen className="h-5 w-5 text-primary" />
                    Lịch thi học kỳ hiện tại
                  </CardTitle>
                  {examSchedule.filter(e => e.exam_date).length > 0 && (
                    <Button
                      size="sm"
                      variant="outline"
                      className="gap-1.5"
                      onClick={handleExportExams}
                    >
                      <Download className="h-3.5 w-3.5" />
                      Tải lịch thi (.ics)
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                {examLoading ? (
                  <div className="flex items-center justify-center py-12">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : examSchedule.length === 0 ? (
                  <p className="text-center text-muted-foreground py-8">Chưa có lịch thi</p>
                ) : (
                  <div className="space-y-3">
                    {examSchedule.map((exam, idx) => (
                      <div key={idx} className="flex items-start gap-4 p-4 rounded-lg border">
                        <div className={`rounded-lg px-3 py-1 text-sm font-medium ${examTypeBadge(exam.exam_type)}`}>
                          {examTypeLabel(exam.exam_type)}
                        </div>
                        <div className="flex-1">
                          <p className="font-medium">{exam.course_name}</p>
                          <p className="text-xs text-muted-foreground">{exam.course_code} — {exam.credits} tín chỉ</p>
                          {exam.lecturer_name && (
                            <p className="text-xs text-muted-foreground">GV: {exam.lecturer_name}</p>
                          )}
                        </div>
                        <div className="text-right text-sm space-y-1">
                          {exam.exam_date && (
                            <p className="flex items-center gap-1 justify-end">
                              <Calendar className="h-3.5 w-3.5" />
                              {new Date(exam.exam_date).toLocaleDateString('vi-VN')}
                            </p>
                          )}
                          {exam.exam_time && (
                            <p className="flex items-center gap-1 justify-end text-muted-foreground">
                              <Clock className="h-3.5 w-3.5" />
                              {exam.exam_time}
                            </p>
                          )}
                          {exam.exam_room && (
                            <p className="flex items-center gap-1 justify-end text-muted-foreground">
                              <MapPin className="h-3.5 w-3.5" />
                              {exam.exam_room}
                            </p>
                          )}
                          {exam.exam_date && (
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-7 px-2 text-xs gap-1 text-blue-600 hover:text-blue-700"
                              onClick={() => openExamInGoogleCalendar(exam)}
                            >
                              <ExternalLink className="h-3 w-3" />
                              Google Calendar
                            </Button>
                          )}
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
