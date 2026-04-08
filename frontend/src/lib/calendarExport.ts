/**
 * Google Calendar & ICS export utilities
 *
 * Strategy:
 *  - ICS file  → downloaded locally; user imports into Google Calendar / Apple Calendar / Outlook
 *  - GCal URL  → opens Google Calendar in browser with event pre-filled (no OAuth needed)
 *
 * All times are in Vietnam timezone (UTC+7).
 */

import type { TimetableItem, ExamScheduleItem } from '@/services/student.service';

// ── Period → clock time (Vietnamese university schedule) ──────────────────────
const PERIOD_START: Record<number, [number, number]> = {
  1:  [7, 0],   2:  [7, 55],  3:  [8,  50],
  4:  [10, 0],  5:  [10, 55], 6:  [13, 0],
  7:  [13, 55], 8:  [14, 50], 9:  [16, 0],
  10: [16, 55], 11: [18, 0],  12: [18, 55],
};
const PERIOD_END: Record<number, [number, number]> = {
  1:  [7, 50],  2:  [8, 45],  3:  [9,  40],
  4:  [10, 50], 5:  [11, 45], 6:  [13, 50],
  7:  [14, 45], 8:  [15, 40], 9:  [16, 50],
  10: [17, 45], 11: [18, 50], 12: [19, 45],
};

// ── ICS timezone block ────────────────────────────────────────────────────────
const VTIMEZONE_ICT = `BEGIN:VTIMEZONE
TZID:Asia/Ho_Chi_Minh
BEGIN:STANDARD
DTSTART:19700101T000000
TZOFFSETFROM:+0700
TZOFFSETTO:+0700
TZNAME:ICT
END:STANDARD
END:VTIMEZONE`;

// ── Helpers ───────────────────────────────────────────────────────────────────

/** Format date+time as ICS local datetime string: YYYYMMDDTHHmmss */
function icsLocal(date: Date, hour: number, minute: number): string {
  const y  = date.getFullYear();
  const mo = String(date.getMonth() + 1).padStart(2, '0');
  const d  = String(date.getDate()).padStart(2, '0');
  const h  = String(hour).padStart(2, '0');
  const mi = String(minute).padStart(2, '0');
  return `${y}${mo}${d}T${h}${mi}00`;
}

/** Format for Google Calendar URL: YYYYMMDDTHHMMSS (local, no Z) */
function gcalDt(date: Date, hour: number, minute: number): string {
  return icsLocal(date, hour, minute);
}

/** Escape ICS text field values */
function icsEsc(s: string): string {
  return s.replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\n/g, '\\n');
}

/** Fold ICS lines > 75 chars */
function icsWrap(line: string): string {
  const chunks: string[] = [];
  let remaining = line;
  while (remaining.length > 75) {
    chunks.push(remaining.slice(0, 75));
    remaining = ' ' + remaining.slice(75);
  }
  chunks.push(remaining);
  return chunks.join('\r\n');
}

/**
 * Get the date of the **upcoming** occurrence of a given day-of-week.
 * day_of_week convention in our DB: 1=Mon … 6=Sat, 7=Sun
 * If today matches, returns today.
 */
function upcomingDate(dayOfWeek: number): Date {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  // Convert DB dow → JS getDay() (0=Sun, 1=Mon … 6=Sat)
  const jsDow = dayOfWeek === 7 ? 0 : dayOfWeek;
  const todayJsDow = today.getDay();
  let diff = jsDow - todayJsDow;
  if (diff < 0) diff += 7;
  const result = new Date(today);
  result.setDate(today.getDate() + diff);
  return result;
}

// ── ICS builder helpers ────────────────────────────────────────────────────────
function makeCalHeader(calName: string): string {
  return [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//EduConnect//NONSGML v1.0//VI',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    `X-WR-CALNAME:${calName}`,
    'X-WR-TIMEZONE:Asia/Ho_Chi_Minh',
    VTIMEZONE_ICT,
  ].join('\r\n');
}

function makeEvent(fields: Record<string, string>): string {
  const lines = ['BEGIN:VEVENT'];
  for (const [k, v] of Object.entries(fields)) {
    lines.push(icsWrap(`${k}:${v}`));
  }
  lines.push('END:VEVENT');
  return lines.join('\r\n');
}

// ── Public API ────────────────────────────────────────────────────────────────

/**
 * Generate ICS content for a student's weekly timetable.
 * Each class becomes a recurring weekly event (16 occurrences ≈ one semester).
 */
export function makeTimetableIcs(items: TimetableItem[]): string {
  const now = new Date().toISOString().replace(/[-:.]/g, '').slice(0, 15);
  const events = items.map((item, idx) => {
    const day     = upcomingDate(item.day_of_week);
    const [sh, sm] = PERIOD_START[item.start_period] ?? [7, 0];
    const [eh, em] = PERIOD_END[item.end_period]     ?? [9, 0];
    const desc = [
      `Mã HP: ${item.course_code}`,
      item.room        ? `Phòng: ${item.room}` : '',
      item.lecturer_name ? `Giảng viên: ${item.lecturer_name}` : '',
      `Tiết ${item.start_period}–${item.end_period}`,
    ].filter(Boolean).join('\\n');

    return makeEvent({
      UID:         `timetable-${item.course_code}-${item.day_of_week}-${idx}@educonnect`,
      DTSTAMP:     `${now}Z`,
      [`DTSTART;TZID=Asia/Ho_Chi_Minh`]: icsLocal(day, sh, sm),
      [`DTEND;TZID=Asia/Ho_Chi_Minh`]:   icsLocal(day, eh, em),
      RRULE:       'FREQ=WEEKLY;COUNT=16',
      SUMMARY:     icsEsc(item.course_name),
      DESCRIPTION: desc,
      LOCATION:    icsEsc(item.room ?? ''),
    });
  });

  return [makeCalHeader('Lịch học - EduConnect'), ...events, 'END:VCALENDAR'].join('\r\n');
}

/**
 * Generate ICS content for a student's exam schedule.
 * Each exam is a one-time event.
 */
export function makeExamsIcs(items: ExamScheduleItem[]): string {
  const now = new Date().toISOString().replace(/[-:.]/g, '').slice(0, 15);
  const events = items
    .filter(e => e.exam_date)
    .map((exam, idx) => {
      const [startStr, endStr] = parseExamTime(exam.exam_time);
      const base = new Date(exam.exam_date!);
      const dtStart = localDTFromStr(base, startStr);
      const dtEnd   = localDTFromStr(base, endStr || addHours(startStr, 2));
      const typeLabel = exam.exam_type === 'midterm' ? 'Giữa kỳ' : 'Cuối kỳ';
      const desc = [
        `Loại: ${typeLabel}`,
        `Mã HP: ${exam.course_code}`,
        exam.lecturer_name ? `Giảng viên: ${exam.lecturer_name}` : '',
      ].filter(Boolean).join('\\n');

      return makeEvent({
        UID:         `exam-${exam.course_code}-${exam.exam_type}-${idx}@educonnect`,
        DTSTAMP:     `${now}Z`,
        [`DTSTART;TZID=Asia/Ho_Chi_Minh`]: dtStart,
        [`DTEND;TZID=Asia/Ho_Chi_Minh`]:   dtEnd,
        SUMMARY:     icsEsc(`[${typeLabel}] ${exam.course_name}`),
        DESCRIPTION: desc,
        LOCATION:    icsEsc(exam.exam_room ?? ''),
      });
    });

  return [makeCalHeader('Lịch thi - EduConnect'), ...events, 'END:VCALENDAR'].join('\r\n');
}

/**
 * Generate ICS for advisor meetings.
 */
export function makeMeetingsIcs(meetings: AdvisorMeeting[]): string {
  const now = new Date().toISOString().replace(/[-:.]/g, '').slice(0, 15);
  const events = meetings
    .filter(m => m.slot_date)
    .map((m, idx) => {
      const base = new Date(m.slot_date);
      const dtStart = localDTFromStr(base, m.start_time || '08:00');
      const dtEnd   = localDTFromStr(base, m.end_time   || addHours(m.start_time || '08:00', 1));
      const desc = [
        m.student_name ? `Sinh viên: ${m.student_name} (${m.student_code})` : '',
        m.topic        ? `Chủ đề: ${m.topic}` : '',
      ].filter(Boolean).join('\\n');

      return makeEvent({
        UID:         `meeting-${m.id}-${idx}@educonnect`,
        DTSTAMP:     `${now}Z`,
        [`DTSTART;TZID=Asia/Ho_Chi_Minh`]: dtStart,
        [`DTEND;TZID=Asia/Ho_Chi_Minh`]:   dtEnd,
        SUMMARY:     icsEsc(`Tư vấn: ${m.student_name || 'Sinh viên'}`),
        DESCRIPTION: desc,
        LOCATION:    icsEsc(m.location ?? ''),
      });
    });

  return [makeCalHeader('Lịch tư vấn - EduConnect'), ...events, 'END:VCALENDAR'].join('\r\n');
}

/**
 * Open a single exam event directly in Google Calendar (no OAuth needed).
 */
export function openExamInGoogleCalendar(exam: ExamScheduleItem): void {
  if (!exam.exam_date) return;
  const [startStr, endStr] = parseExamTime(exam.exam_time);
  const base  = new Date(exam.exam_date);
  const start = gcalDateStr(base, startStr);
  const end   = gcalDateStr(base, endStr || addHours(startStr, 2));
  const typeLabel = exam.exam_type === 'midterm' ? 'Giữa kỳ' : 'Cuối kỳ';
  const params = new URLSearchParams({
    action:   'TEMPLATE',
    text:     `[${typeLabel}] ${exam.course_name}`,
    dates:    `${start}/${end}`,
    details:  [`Mã HP: ${exam.course_code}`, exam.lecturer_name ? `GV: ${exam.lecturer_name}` : ''].filter(Boolean).join('\n'),
    location: exam.exam_room ?? '',
    ctz:      'Asia/Ho_Chi_Minh',
  });
  window.open(`https://calendar.google.com/calendar/render?${params.toString()}`, '_blank');
}

/**
 * Open a single advisor meeting in Google Calendar.
 */
export function openMeetingInGoogleCalendar(m: AdvisorMeeting): void {
  if (!m.slot_date) return;
  const base  = new Date(m.slot_date);
  const start = gcalDateStr(base, m.start_time || '08:00');
  const end   = gcalDateStr(base, m.end_time   || addHours(m.start_time || '08:00', 1));
  const params = new URLSearchParams({
    action:   'TEMPLATE',
    text:     `Tư vấn: ${m.student_name || 'Sinh viên'}`,
    dates:    `${start}/${end}`,
    details:  [m.student_name ? `Sinh viên: ${m.student_name} (${m.student_code})` : '', m.topic ? `Chủ đề: ${m.topic}` : ''].filter(Boolean).join('\n'),
    location: m.location ?? '',
    ctz:      'Asia/Ho_Chi_Minh',
  });
  window.open(`https://calendar.google.com/calendar/render?${params.toString()}`, '_blank');
}

/**
 * Trigger browser download of an ICS file.
 */
export function downloadIcs(content: string, filename: string): void {
  const blob = new Blob([content], { type: 'text/calendar;charset=utf-8' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

// ── Internal helpers ──────────────────────────────────────────────────────────

/** Parse exam_time like "07:30-09:30" or "07:30" → [start, end] */
function parseExamTime(time: string | null | undefined): [string, string] {
  if (!time) return ['07:30', '09:30'];
  const parts = time.split('-');
  return [parts[0].trim(), parts[1]?.trim() ?? ''];
}

/** "HH:MM" + n hours → "HH:MM" */
function addHours(time: string, n: number): string {
  const [h, m] = time.split(':').map(Number);
  return `${String(h + n).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

/** ICS DTSTART/DTEND value from a Date and HH:MM string */
function localDTFromStr(base: Date, time: string): string {
  const [h, m] = time.split(':').map(Number);
  return icsLocal(base, h || 0, m || 0);
}

/** Google Calendar date string YYYYMMDDTHHMMSS from Date + HH:MM */
function gcalDateStr(base: Date, time: string): string {
  const [h, m] = time.split(':').map(Number);
  return gcalDt(base, h || 0, m || 0);
}

// ── Shared type for meetings (mirrors AdvisorSchedule interface) ───────────────
export interface AdvisorMeeting {
  id: number;
  slot_date: string;
  start_time: string;
  end_time: string;
  location: string | null;
  meeting_mode: string | null;
  status: string;
  topic: string | null;
  meeting_type: string | null;
  student_code: string | null;
  student_name: string | null;
  advisor_notes: string | null;
  follow_up_required: boolean;
}
