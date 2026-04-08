import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  CalendarDays, Plus, Trash2, Loader2, ClipboardList,
  MapPin, Monitor, CheckCircle, Clock, AlertCircle, Save, X, Download, ExternalLink,
} from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import { api } from '@/lib/api';
import { advisorService, type AdvisedStudent } from '@/services';
import { makeMeetingsIcs, downloadIcs, openMeetingInGoogleCalendar } from '@/lib/calendarExport';

const DAY_NAMES = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật'];
const MEETING_MODES = [
  { value: 'in_person', label: 'Trực tiếp' },
  { value: 'online', label: 'Trực tuyến' },
  { value: 'hybrid', label: 'Kết hợp' },
];
const MEETING_TYPES = [
  { value: 'academic_advising', label: 'Tư vấn học tập' },
  { value: 'career_counseling', label: 'Hướng nghiệp' },
  { value: 'project_review', label: 'Đánh giá dự án' },
  { value: 'personal', label: 'Cá nhân' },
  { value: 'other', label: 'Khác' },
];
const STATUS_MAP: Record<string, { label: string; color: string }> = {
  scheduled: { label: 'Đã lên lịch', color: 'bg-blue-100 text-blue-700' },
  confirmed: { label: 'Đã xác nhận', color: 'bg-green-100 text-green-700' },
  completed: { label: 'Hoàn thành', color: 'bg-gray-100 text-gray-600' },
  cancelled: { label: 'Đã huỷ', color: 'bg-red-100 text-red-700' },
  no_show: { label: 'Vắng mặt', color: 'bg-orange-100 text-orange-700' },
  in_progress: { label: 'Đang diễn ra', color: 'bg-yellow-100 text-yellow-700' },
};

interface ScheduleSlot {
  id: number;
  day_of_week: number;
  day_name: string;
  start_time: string;
  end_time: string;
  location: string;
  meeting_mode: string;
  slot_duration: number;
}

interface Meeting {
  id: number;
  slot_date: string;
  start_time: string;
  end_time: string;
  location: string;
  meeting_mode: string;
  status: string;
  topic: string;
  meeting_type: string;
  student_code: string;
  student_name: string;
  advisor_notes: string | null;
  follow_up_required: boolean;
}

export default function AdvisorSchedule() {
  // ── Schedule state ──────────────────────────────────────
  const [scheduleSlots, setScheduleSlots] = useState<ScheduleSlot[]>([]);
  const [loadingSchedule, setLoadingSchedule] = useState(true);
  const [showAddSchedule, setShowAddSchedule] = useState(false);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const [newDay, setNewDay] = useState('0');
  const [newStart, setNewStart] = useState('08:00');
  const [newEnd, setNewEnd] = useState('10:00');
  const [newLocation, setNewLocation] = useState('');
  const [newMode, setNewMode] = useState('in_person');
  const [newDuration, setNewDuration] = useState('30');
  const [savingSchedule, setSavingSchedule] = useState(false);

  // ── Meetings state ──────────────────────────────────────
  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [loadingMeetings, setLoadingMeetings] = useState(true);
  const [meetingFilter, setMeetingFilter] = useState<'all' | 'upcoming' | 'past'>('upcoming');
  const [showCreateMeeting, setShowCreateMeeting] = useState(false);
  const [editingNotes, setEditingNotes] = useState<number | null>(null);
  const [noteText, setNoteText] = useState('');
  const [savingNote, setSavingNote] = useState(false);

  // Create meeting form
  const [students, setStudents] = useState<AdvisedStudent[]>([]);
  const [mDate, setMDate] = useState('');
  const [mStart, setMStart] = useState('08:00');
  const [mEnd, setMEnd] = useState('09:00');
  const [mStudentId, setMStudentId] = useState('');
  const [mTopic, setMTopic] = useState('');
  const [mType, setMType] = useState('academic_advising');
  const [mLocation, setMLocation] = useState('');
  const [mMode, setMMode] = useState('in_person');
  const [creatingMeeting, setCreatingMeeting] = useState(false);

  // ── Fetchers ─────────────────────────────────────────────
  const fetchSchedule = useCallback(async () => {
    setLoadingSchedule(true);
    try {
      const data = await api.get<ScheduleSlot[]>('/advisors/schedule');
      setScheduleSlots(data);
    } catch {
      toast.error('Không thể tải lịch tư vấn');
    } finally {
      setLoadingSchedule(false);
    }
  }, []);

  const fetchMeetings = useCallback(async (filter: string) => {
    setLoadingMeetings(true);
    try {
      const data = await api.get<Meeting[]>('/advisors/meetings', {
        status: filter === 'all' ? undefined : filter,
      });
      setMeetings(data);
    } catch {
      toast.error('Không thể tải danh sách buổi tư vấn');
    } finally {
      setLoadingMeetings(false);
    }
  }, []);

  useEffect(() => {
    fetchSchedule();
    fetchMeetings(meetingFilter);
    advisorService.getStudents().then(setStudents).catch(() => {});
  }, []);

  useEffect(() => {
    fetchMeetings(meetingFilter);
  }, [meetingFilter, fetchMeetings]);

  // ── Schedule actions ─────────────────────────────────────
  const handleAddSchedule = async () => {
    setSavingSchedule(true);
    try {
      await api.post('/advisors/schedule', {
        day_of_week: Number(newDay),
        start_time: newStart,
        end_time: newEnd,
        location: newLocation,
        meeting_mode: newMode,
        slot_duration: Number(newDuration),
      });
      toast.success('Đã thêm khung giờ tư vấn');
      setShowAddSchedule(false);
      setNewLocation('');
      fetchSchedule();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Thêm thất bại');
    } finally {
      setSavingSchedule(false);
    }
  };

  const handleDeleteSchedule = async (id: number) => {
    if (!confirm('Xóa khung giờ tư vấn này?')) return;
    setDeletingId(id);
    try {
      await api.delete(`/advisors/schedule/${id}`);
      toast.success('Đã xóa khung giờ');
      fetchSchedule();
    } catch {
      toast.error('Xóa thất bại');
    } finally {
      setDeletingId(null);
    }
  };

  // ── Meeting actions ──────────────────────────────────────
  const handleCreateMeeting = async () => {
    if (!mDate || !mStudentId || !mTopic) {
      toast.error('Vui lòng điền đầy đủ ngày, sinh viên và chủ đề');
      return;
    }
    setCreatingMeeting(true);
    try {
      await api.post('/advisors/meetings', {
        date: mDate,
        start_time: mStart,
        end_time: mEnd,
        student_id: Number(mStudentId),
        topic: mTopic,
        meeting_type: mType,
        location: mLocation,
        meeting_mode: mMode,
      });
      toast.success('Đã tạo buổi tư vấn & thông báo sinh viên');
      setShowCreateMeeting(false);
      setMDate(''); setMStudentId(''); setMTopic(''); setMLocation('');
      fetchMeetings(meetingFilter);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Tạo thất bại');
    } finally {
      setCreatingMeeting(false);
    }
  };

  const handleSaveNotes = async (meetingId: number) => {
    setSavingNote(true);
    try {
      await api.patch(`/advisors/meetings/${meetingId}`, { advisor_notes: noteText });
      toast.success('Đã lưu ghi chú');
      setEditingNotes(null);
      fetchMeetings(meetingFilter);
    } catch {
      toast.error('Lưu thất bại');
    } finally {
      setSavingNote(false);
    }
  };

  const handleMarkStatus = async (meetingId: number, status: string) => {
    try {
      await api.patch(`/advisors/meetings/${meetingId}`, { status });
      toast.success('Đã cập nhật trạng thái');
      fetchMeetings(meetingFilter);
    } catch {
      toast.error('Cập nhật thất bại');
    }
  };

  // ── Group schedule by day ──────────────────────────────
  const byDay: Record<number, ScheduleSlot[]> = {};
  scheduleSlots.forEach(s => {
    if (!byDay[s.day_of_week]) byDay[s.day_of_week] = [];
    byDay[s.day_of_week].push(s);
  });

  return (
    <AppLayout title="Lịch tư vấn" subtitle="Quản lý giờ tiếp sinh viên và các buổi tư vấn">
      <div className="space-y-6">

        {/* ── Weekly Schedule ──────────────────────────────── */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <CalendarDays className="h-5 w-5 text-primary" />
              Lịch tư vấn định kỳ (hàng tuần)
            </CardTitle>
            <Button size="sm" onClick={() => setShowAddSchedule(v => !v)}>
              <Plus className="h-4 w-4 mr-1" />
              {showAddSchedule ? 'Đóng' : 'Thêm khung giờ'}
            </Button>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Add schedule form */}
            {showAddSchedule && (
              <div className="border rounded-lg p-4 bg-muted/30 space-y-4">
                <p className="text-sm font-medium">Thêm khung giờ tiếp sinh viên</p>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div className="space-y-1">
                    <Label className="text-xs">Ngày trong tuần</Label>
                    <Select value={newDay} onValueChange={setNewDay}>
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>
                        {DAY_NAMES.map((d, i) => (
                          <SelectItem key={i} value={String(i)}>{d}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Giờ bắt đầu</Label>
                    <Input type="time" value={newStart} onChange={e => setNewStart(e.target.value)} />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Giờ kết thúc</Label>
                    <Input type="time" value={newEnd} onChange={e => setNewEnd(e.target.value)} />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Thời lượng mỗi slot (phút)</Label>
                    <Input
                      type="number"
                      min={15}
                      max={120}
                      value={newDuration}
                      onChange={e => setNewDuration(e.target.value)}
                    />
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div className="space-y-1">
                    <Label className="text-xs">Địa điểm / Phòng</Label>
                    <Input
                      placeholder="VD: Phòng A101, Tầng 2"
                      value={newLocation}
                      onChange={e => setNewLocation(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Hình thức</Label>
                    <Select value={newMode} onValueChange={setNewMode}>
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>
                        {MEETING_MODES.map(m => (
                          <SelectItem key={m.value} value={m.value}>{m.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div className="flex justify-end gap-2">
                  <Button variant="ghost" size="sm" onClick={() => setShowAddSchedule(false)}>Huỷ</Button>
                  <Button size="sm" onClick={handleAddSchedule} disabled={savingSchedule}>
                    {savingSchedule ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Save className="h-4 w-4 mr-1" />}
                    Lưu
                  </Button>
                </div>
              </div>
            )}

            {/* Schedule grid */}
            {loadingSchedule ? (
              <div className="flex items-center justify-center py-8 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />Đang tải...
              </div>
            ) : scheduleSlots.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <CalendarDays className="mx-auto h-10 w-10 mb-2 opacity-30" />
                <p>Chưa có lịch tư vấn định kỳ nào</p>
                <p className="text-xs mt-1">Nhấn &ldquo;Thêm khung giờ&rdquo; để bắt đầu</p>
              </div>
            ) : (
              <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                {Object.entries(byDay)
                  .sort(([a], [b]) => Number(a) - Number(b))
                  .map(([day, slots]) => (
                    <div key={day} className="border rounded-lg p-3">
                      <p className="font-semibold text-sm mb-2 text-primary">{DAY_NAMES[Number(day)]}</p>
                      <div className="space-y-2">
                        {slots.map(s => (
                          <div key={s.id} className="flex items-start justify-between gap-2 text-sm bg-muted/40 rounded p-2">
                            <div className="space-y-0.5">
                              <div className="flex items-center gap-1 font-medium">
                                <Clock className="h-3 w-3 text-muted-foreground" />
                                {s.start_time} – {s.end_time}
                              </div>
                              {s.location && (
                                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                                  <MapPin className="h-3 w-3" />{s.location}
                                </div>
                              )}
                              <div className="flex gap-1 mt-1">
                                <Badge variant="outline" className="text-xs py-0">
                                  {MEETING_MODES.find(m => m.value === s.meeting_mode)?.label || s.meeting_mode}
                                </Badge>
                                <Badge variant="outline" className="text-xs py-0">{s.slot_duration} phút/slot</Badge>
                              </div>
                            </div>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="shrink-0 text-destructive hover:text-destructive h-7 w-7"
                              disabled={deletingId === s.id}
                              onClick={() => handleDeleteSchedule(s.id)}
                            >
                              {deletingId === s.id ? <Loader2 className="h-3 w-3 animate-spin" /> : <Trash2 className="h-3 w-3" />}
                            </Button>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* ── Meetings List ─────────────────────────────────── */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between flex-wrap gap-2">
            <CardTitle className="flex items-center gap-2">
              <ClipboardList className="h-5 w-5 text-primary" />
              Các buổi tư vấn đã đặt lịch
            </CardTitle>
            <div className="flex gap-2 flex-wrap">
              {(['upcoming', 'past', 'all'] as const).map(f => (
                <Button
                  key={f}
                  size="sm"
                  variant={meetingFilter === f ? 'default' : 'outline'}
                  onClick={() => setMeetingFilter(f)}
                >
                  {f === 'upcoming' ? 'Sắp tới' : f === 'past' ? 'Đã qua' : 'Tất cả'}
                </Button>
              ))}
              {meetings.filter(m => m.slot_date).length > 0 && (
                <Button
                  size="sm"
                  variant="outline"
                  className="gap-1.5"
                  onClick={() => {
                    const ics = makeMeetingsIcs(meetings);
                    downloadIcs(ics, `lich-tu-van-${new Date().toISOString().slice(0,10)}.ics`);
                  }}
                >
                  <Download className="h-3.5 w-3.5" />
                  Tải lịch (.ics)
                </Button>
              )}
              <Button size="sm" onClick={() => setShowCreateMeeting(v => !v)}>
                <Plus className="h-4 w-4 mr-1" />Tạo buổi tư vấn
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Create meeting form */}
            {showCreateMeeting && (
              <div className="border rounded-lg p-4 bg-muted/30 space-y-4">
                <p className="text-sm font-medium">Tạo buổi tư vấn mới</p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div className="space-y-1">
                    <Label className="text-xs">Ngày</Label>
                    <Input type="date" value={mDate} onChange={e => setMDate(e.target.value)} />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Giờ bắt đầu</Label>
                    <Input type="time" value={mStart} onChange={e => setMStart(e.target.value)} />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Giờ kết thúc</Label>
                    <Input type="time" value={mEnd} onChange={e => setMEnd(e.target.value)} />
                  </div>
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Sinh viên</Label>
                  <Select value={mStudentId} onValueChange={setMStudentId}>
                    <SelectTrigger>
                      <SelectValue placeholder="Chọn sinh viên..." />
                    </SelectTrigger>
                    <SelectContent>
                      {students.map(s => (
                        <SelectItem key={s.id} value={String(s.id)}>
                          {s.full_name} ({s.student_code})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div className="space-y-1">
                    <Label className="text-xs">Loại tư vấn</Label>
                    <Select value={mType} onValueChange={setMType}>
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>
                        {MEETING_TYPES.map(t => (
                          <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Hình thức</Label>
                    <Select value={mMode} onValueChange={setMMode}>
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>
                        {MEETING_MODES.map(m => (
                          <SelectItem key={m.value} value={m.value}>{m.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Địa điểm</Label>
                  <Input
                    placeholder="Phòng họp, link Google Meet..."
                    value={mLocation}
                    onChange={e => setMLocation(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Chủ đề / Mục tiêu buổi tư vấn</Label>
                  <Textarea
                    rows={2}
                    placeholder="VD: Trao đổi về kế hoạch học tập HK2, hỗ trợ đăng ký môn..."
                    value={mTopic}
                    onChange={e => setMTopic(e.target.value)}
                  />
                </div>
                <div className="flex justify-end gap-2">
                  <Button variant="ghost" size="sm" onClick={() => setShowCreateMeeting(false)}>Huỷ</Button>
                  <Button size="sm" onClick={handleCreateMeeting} disabled={creatingMeeting}>
                    {creatingMeeting ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Plus className="h-4 w-4 mr-1" />}
                    Tạo & gửi thông báo SV
                  </Button>
                </div>
              </div>
            )}

            {/* Meetings list */}
            {loadingMeetings ? (
              <div className="flex items-center justify-center py-8 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />Đang tải...
              </div>
            ) : meetings.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <ClipboardList className="mx-auto h-10 w-10 mb-2 opacity-30" />
                <p>Không có buổi tư vấn nào</p>
              </div>
            ) : (
              <div className="space-y-3">
                {meetings.map(m => {
                  const statusInfo = STATUS_MAP[m.status] || { label: m.status, color: 'bg-gray-100 text-gray-600' };
                  return (
                    <div key={m.id} className="border rounded-lg p-4 space-y-3">
                      <div className="flex items-start justify-between gap-3 flex-wrap">
                        <div className="space-y-1">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="font-semibold text-sm">{m.student_name}</span>
                            <span className="text-muted-foreground text-xs">({m.student_code})</span>
                            <Badge className={`text-xs ${statusInfo.color}`}>{statusInfo.label}</Badge>
                            {m.follow_up_required && (
                              <Badge className="text-xs bg-purple-100 text-purple-700">Cần theo dõi</Badge>
                            )}
                          </div>
                          <div className="flex items-center gap-3 text-xs text-muted-foreground flex-wrap">
                            <span className="flex items-center gap-1">
                              <CalendarDays className="h-3 w-3" />
                              {m.slot_date ? new Date(m.slot_date).toLocaleDateString('vi-VN') : '—'}
                            </span>
                            <span className="flex items-center gap-1">
                              <Clock className="h-3 w-3" />
                              {m.start_time} – {m.end_time}
                            </span>
                            {m.location && (
                              <span className="flex items-center gap-1">
                                <MapPin className="h-3 w-3" />{m.location}
                              </span>
                            )}
                            <span className="flex items-center gap-1">
                              <Monitor className="h-3 w-3" />
                              {MEETING_MODES.find(x => x.value === m.meeting_mode)?.label || m.meeting_mode}
                            </span>
                          </div>
                          {m.topic && (
                            <p className="text-xs text-muted-foreground">
                              <span className="font-medium">Chủ đề:</span> {m.topic}
                            </p>
                          )}
                        </div>

                        {/* Quick status actions */}
                        {m.status === 'scheduled' && (
                          <div className="flex gap-2 shrink-0 flex-wrap">
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-green-600 border-green-200 hover:bg-green-50"
                              onClick={() => handleMarkStatus(m.id, 'completed')}
                            >
                              <CheckCircle className="h-3 w-3 mr-1" />Hoàn thành
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-orange-600 border-orange-200 hover:bg-orange-50"
                              onClick={() => handleMarkStatus(m.id, 'no_show')}
                            >
                              <AlertCircle className="h-3 w-3 mr-1" />Vắng mặt
                            </Button>
                            {m.slot_date && (
                              <Button
                                size="sm"
                                variant="outline"
                                className="text-blue-600 border-blue-200 hover:bg-blue-50 gap-1"
                                onClick={() => openMeetingInGoogleCalendar(m)}
                              >
                                <ExternalLink className="h-3 w-3" />Google Calendar
                              </Button>
                            )}
                          </div>
                        )}
                      </div>

                      {/* Notes section */}
                      {editingNotes === m.id ? (
                        <div className="space-y-2">
                          <Textarea
                            rows={3}
                            placeholder="Nhập ghi chú sau buổi tư vấn..."
                            value={noteText}
                            onChange={e => setNoteText(e.target.value)}
                          />
                          <div className="flex gap-2 justify-end">
                            <Button size="sm" onClick={() => handleSaveNotes(m.id)} disabled={savingNote}>
                              {savingNote ? <Loader2 className="h-3 w-3 animate-spin mr-1" /> : <Save className="h-3 w-3 mr-1" />}
                              Lưu ghi chú
                            </Button>
                            <Button size="sm" variant="ghost" onClick={() => setEditingNotes(null)}>
                              <X className="h-3 w-3 mr-1" />Huỷ
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <div
                          className="text-xs rounded bg-muted/50 px-3 py-2 cursor-pointer hover:bg-muted transition-colors"
                          onClick={() => { setEditingNotes(m.id); setNoteText(m.advisor_notes || ''); }}
                        >
                          {m.advisor_notes
                            ? <><span className="font-medium">Ghi chú: </span>{m.advisor_notes}</>
                            : <span className="text-muted-foreground italic">Nhấn để thêm ghi chú sau buổi tư vấn...</span>
                          }
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
