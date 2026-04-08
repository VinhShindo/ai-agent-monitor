import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import {
    Mic, CheckCircle2, Clock, Sparkles,
    ListChecks, User, ChevronRight,
    Play, FileText, Target, Send,
    CalendarDays, MessageSquare
} from 'lucide-react';
import { useState } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export interface MeetingNote {
    id: string;
    timestamp: string;
    speaker: 'advisor' | 'student';
    content: string;
}

export interface FollowUpAction {
    id: string;
    title: string;
    assignedTo: 'advisor' | 'student';
    dueDate?: string;
    isCompleted: boolean;
}

export interface MeetingSession {
    id: string;
    studentCode: string;
    studentName: string;
    topic: string;
    date: string;
    duration?: number; // minutes
    notes: MeetingNote[];
    followUps: FollowUpAction[];
    aiSummary?: string;
    aiKeyPoints?: string[];
    aiSentiment?: 'positive' | 'neutral' | 'concerned';
    status: 'ongoing' | 'completed';
}

interface MeetingCopilotProps {
    session: MeetingSession;
    onAddNote?: (content: string, speaker: 'advisor' | 'student') => void;
    onToggleFollowUp?: (id: string) => void;
    onAddFollowUp?: (title: string, assignedTo: 'advisor' | 'student') => void;
    onEndMeeting?: () => void;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const sentimentConfig = {
    positive: { label: 'Tích cực', color: 'text-emerald-600', bg: 'bg-emerald-50' },
    neutral: { label: 'Bình thường', color: 'text-slate-600', bg: 'bg-slate-50' },
    concerned: { label: 'Cần lưu ý', color: 'text-amber-600', bg: 'bg-amber-50' },
};

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function MeetingCopilot({
    session,
    onAddNote,
    onToggleFollowUp,
    onAddFollowUp,
    onEndMeeting,
    className,
}: MeetingCopilotProps) {
    const [newNote, setNewNote] = useState('');
    const [noteSpeaker, setNoteSpeaker] = useState<'advisor' | 'student'>('advisor');
    const [newFollowUp, setNewFollowUp] = useState('');
    const [followUpAssignee, setFollowUpAssignee] = useState<'advisor' | 'student'>('student');
    const [showNotes, setShowNotes] = useState(true);

    const handleAddNote = () => {
        if (!newNote.trim()) return;
        onAddNote?.(newNote.trim(), noteSpeaker);
        setNewNote('');
    };

    const handleAddFollowUp = () => {
        if (!newFollowUp.trim()) return;
        onAddFollowUp?.(newFollowUp.trim(), followUpAssignee);
        setNewFollowUp('');
    };

    const completedFollowUps = session.followUps.filter(f => f.isCompleted).length;
    const sentiment = session.aiSentiment ? sentimentConfig[session.aiSentiment] : null;

    return (
        <div className={cn('space-y-4', className)}>
            {/* Header */}
            <div className="flex items-start justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <Mic className="h-4 w-4 text-rose-500" />
                        Meeting Copilot
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                        {session.studentName} ({session.studentCode}) • {session.topic}
                    </p>
                </div>
                <div className="flex items-center gap-2">
                    {session.status === 'ongoing' && (
                        <Badge className="bg-rose-100 text-rose-700 gap-1 animate-pulse">
                            <div className="h-1.5 w-1.5 rounded-full bg-rose-500" />
                            Đang họp
                        </Badge>
                    )}
                    {session.status === 'ongoing' && onEndMeeting && (
                        <Button variant="outline" size="sm" className="h-7 text-[10px] gap-1" onClick={onEndMeeting}>
                            <CheckCircle2 className="h-3 w-3" /> Kết thúc
                        </Button>
                    )}
                </div>
            </div>

            {/* Meeting info */}
            <Card className="bg-gradient-to-br from-slate-50 to-rose-50/20 border-rose-100/50">
                <CardContent className="p-3">
                    <div className="flex items-center gap-4 text-[11px] text-slate-600">
                        <span className="flex items-center gap-1">
                            <CalendarDays className="h-3.5 w-3.5 text-slate-400" />
                            {new Date(session.date).toLocaleDateString('vi-VN', { weekday: 'long', day: '2-digit', month: '2-digit', year: 'numeric' })}
                        </span>
                        {session.duration && (
                            <span className="flex items-center gap-1">
                                <Clock className="h-3.5 w-3.5 text-slate-400" />
                                {session.duration} phút
                            </span>
                        )}
                        <span className="flex items-center gap-1">
                            <MessageSquare className="h-3.5 w-3.5 text-slate-400" />
                            {session.notes.length} ghi chú
                        </span>
                        {sentiment && (
                            <Badge variant="outline" className={cn('text-[9px]', sentiment.color, sentiment.bg)}>
                                {sentiment.label}
                            </Badge>
                        )}
                    </div>
                </CardContent>
            </Card>

            {/* AI Summary */}
            {session.aiSummary && (
                <Card className="border-indigo-200/50 bg-indigo-50/30">
                    <CardContent className="p-3">
                        <div className="flex items-start gap-2">
                            <Sparkles className="h-4 w-4 text-indigo-500 mt-0.5 shrink-0" />
                            <div>
                                <p className="text-[10px] font-semibold text-indigo-700">Tóm tắt AI</p>
                                <p className="text-[11px] text-slate-600 mt-1">{session.aiSummary}</p>
                                {session.aiKeyPoints && session.aiKeyPoints.length > 0 && (
                                    <div className="mt-2">
                                        <p className="text-[10px] font-semibold text-indigo-700">Điểm chính:</p>
                                        <ul className="list-disc pl-4 mt-1 space-y-0.5 text-[10px] text-slate-600">
                                            {session.aiKeyPoints.map((kp, i) => <li key={i}>{kp}</li>)}
                                        </ul>
                                    </div>
                                )}
                            </div>
                        </div>
                    </CardContent>
                </Card>
            )}

            {/* Notes */}
            <div>
                <button
                    className="text-xs font-semibold text-slate-600 uppercase tracking-wide flex items-center gap-1.5 mb-2"
                    onClick={() => setShowNotes(!showNotes)}
                >
                    <FileText className="h-3.5 w-3.5 text-rose-500" />
                    Ghi chú ({session.notes.length})
                    <ChevronRight className={cn('h-3 w-3 transition-transform', showNotes && 'rotate-90')} />
                </button>

                {showNotes && (
                    <div className="space-y-2">
                        {session.notes.map(note => (
                            <div key={note.id} className={cn(
                                'p-2 rounded-lg text-[11px]',
                                note.speaker === 'advisor' ? 'bg-blue-50/50 border border-blue-100 ml-4' : 'bg-slate-50 border mr-4'
                            )}>
                                <div className="flex items-center gap-1.5 mb-0.5">
                                    <User className="h-3 w-3 text-slate-400" />
                                    <span className="font-medium text-slate-700">
                                        {note.speaker === 'advisor' ? 'Cố vấn' : session.studentName}
                                    </span>
                                    <span className="text-[9px] text-slate-400">
                                        {new Date(note.timestamp).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
                                    </span>
                                </div>
                                <p className="text-slate-600">{note.content}</p>
                            </div>
                        ))}

                        {/* Add note */}
                        {session.status === 'ongoing' && onAddNote && (
                            <div className="space-y-2">
                                <div className="flex gap-1">
                                    <Button
                                        variant={noteSpeaker === 'advisor' ? 'default' : 'outline'}
                                        size="sm"
                                        className="h-6 text-[9px]"
                                        onClick={() => setNoteSpeaker('advisor')}
                                    >Cố vấn</Button>
                                    <Button
                                        variant={noteSpeaker === 'student' ? 'default' : 'outline'}
                                        size="sm"
                                        className="h-6 text-[9px]"
                                        onClick={() => setNoteSpeaker('student')}
                                    >Sinh viên</Button>
                                </div>
                                <div className="flex gap-2">
                                    <Textarea
                                        value={newNote}
                                        onChange={e => setNewNote(e.target.value)}
                                        placeholder="Ghi chú..."
                                        className="text-xs min-h-[60px]"
                                    />
                                    <Button size="sm" className="shrink-0 h-auto" onClick={handleAddNote} disabled={!newNote.trim()}>
                                        <Send className="h-4 w-4" />
                                    </Button>
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* Follow-ups */}
            <div>
                <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                    <ListChecks className="h-3.5 w-3.5 text-violet-500" />
                    Theo dõi ({completedFollowUps}/{session.followUps.length})
                </h4>
                <div className="space-y-1.5">
                    {session.followUps.map(fu => (
                        <div
                            key={fu.id}
                            className={cn(
                                'flex items-center gap-2 p-2 rounded-md border text-[11px] transition-all',
                                fu.isCompleted ? 'bg-emerald-50/50 opacity-60' : 'bg-white'
                            )}
                        >
                            <button onClick={() => onToggleFollowUp?.(fu.id)}>
                                <CheckCircle2 className={cn(
                                    'h-4 w-4',
                                    fu.isCompleted ? 'text-emerald-500' : 'text-slate-300'
                                )} />
                            </button>
                            <span className={cn('flex-1', fu.isCompleted && 'line-through text-slate-400')}>
                                {fu.title}
                            </span>
                            <Badge variant="outline" className="text-[8px] h-3.5">
                                {fu.assignedTo === 'advisor' ? 'Cố vấn' : 'SV'}
                            </Badge>
                            {fu.dueDate && (
                                <span className="text-[9px] text-slate-400">{new Date(fu.dueDate).toLocaleDateString('vi-VN')}</span>
                            )}
                        </div>
                    ))}
                    {/* Add follow-up */}
                    {onAddFollowUp && (
                        <div className="flex items-center gap-2 mt-2">
                            <Input
                                value={newFollowUp}
                                onChange={e => setNewFollowUp(e.target.value)}
                                placeholder="Thêm việc theo dõi..."
                                className="text-xs h-7"
                                onKeyDown={e => e.key === 'Enter' && handleAddFollowUp()}
                            />
                            <select
                                value={followUpAssignee}
                                onChange={e => setFollowUpAssignee(e.target.value as 'advisor' | 'student')}
                                className="text-[10px] border rounded px-1 h-7"
                            >
                                <option value="student">SV</option>
                                <option value="advisor">Cố vấn</option>
                            </select>
                            <Button size="sm" className="h-7 text-[10px]" onClick={handleAddFollowUp} disabled={!newFollowUp.trim()}>
                                + Thêm
                            </Button>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

export default MeetingCopilot;
