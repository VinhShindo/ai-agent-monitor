import { useEffect, useRef, useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  BookOpen, Trophy, Timer, CheckCircle2, XCircle,
  ChevronLeft, ChevronRight, Flag, Star, Loader2, RefreshCw, Medal, Lightbulb, FileText, Clock, Repeat, Play,
} from 'lucide-react';
import { toast } from 'sonner';
import { quizService, QuizListItem, QuizAttemptStart, SubmitResult, LeaderboardEntry } from '@/services/quiz.service';

type View = 'list' | 'taking' | 'result' | 'leaderboard';

function TimerDisplay({ startedAt, limitMinutes }: { startedAt: string; limitMinutes: number }) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const start = new Date(startedAt).getTime();
    const tick = () => setElapsed(Math.floor((Date.now() - start) / 1000));
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [startedAt]);

  const remaining = limitMinutes > 0 ? limitMinutes * 60 - elapsed : null;
  const displaySeconds = remaining !== null ? Math.max(0, remaining) : elapsed;
  const m = Math.floor(displaySeconds / 60).toString().padStart(2, '0');
  const s = (displaySeconds % 60).toString().padStart(2, '0');
  const danger = remaining !== null && remaining < 60;

  return (
    <span className={`font-mono font-bold text-lg ${danger ? 'text-red-500 animate-pulse' : 'text-foreground'}`}>
      {remaining !== null ? `${m}:${s}` : `${m}:${s}`}
    </span>
  );
}

function RankMedal({ rank }: { rank: number }) {
  if (rank === 1) return <Medal className="h-5 w-5 text-yellow-500" />;
  if (rank === 2) return <Medal className="h-5 w-5 text-slate-400" />;
  if (rank === 3) return <Medal className="h-5 w-5 text-orange-500" />;
  return <span className="text-muted-foreground font-bold w-6 text-center">{rank}</span>;
}

export default function StudentQuiz() {
  const [view, setView] = useState<View>('list');
  const [quizzes, setQuizzes] = useState<QuizListItem[]>([]);
  const [loadingList, setLoadingList] = useState(true);

  // Taking quiz
  const [attempt, setAttempt] = useState<QuizAttemptStart | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<number, string[]>>({});
  const [submitting, setSubmitting] = useState(false);

  // Result
  const [result, setResult] = useState<SubmitResult | null>(null);

  // Leaderboard
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [leaderboardTitle, setLeaderboardTitle] = useState('');
  const [loadingLB, setLoadingLB] = useState(false);
  const [selectedQuizId, setSelectedQuizId] = useState<number | null>(null);

  const startedAtRef = useRef<string>('');

  const fetchQuizzes = async () => {
    setLoadingList(true);
    try {
      const data = await quizService.getAvailableQuizzes();
      setQuizzes(data);
    } catch {
      toast.error('Không tải được danh sách quiz');
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => { fetchQuizzes(); }, []);

  const handleStart = async (quizId: number) => {
    try {
      const data = await quizService.startQuiz(quizId);
      setAttempt(data);
      setCurrentIdx(0);
      setAnswers({});
      startedAtRef.current = data.started_at;
      setView('taking');
    } catch (e: unknown) {
      const msg = (e as { detail?: string })?.detail || 'Không thể bắt đầu bài thi';
      toast.error(msg);
    }
  };

  const handleSelectAnswer = (questionId: number, key: string, type: string) => {
    setAnswers(prev => {
      const existing = prev[questionId] ?? [];
      if (type === 'multiple_choice' || type === 'true_false') {
        return { ...prev, [questionId]: [key] };
      }
      // multi_select: toggle
      if (existing.includes(key)) {
        return { ...prev, [questionId]: existing.filter(k => k !== key) };
      }
      return { ...prev, [questionId]: [...existing, key] };
    });
  };

  const handleSubmit = async () => {
    if (!attempt) return;
    const unanswered = attempt.questions.filter(q => !(answers[q.id]?.length));
    if (unanswered.length > 0) {
      if (!confirm(`Còn ${unanswered.length} câu chưa trả lời. Nộp bài?`)) return;
    }
    const timeSpent = Math.floor((Date.now() - new Date(startedAtRef.current).getTime()) / 1000);
    const ansPayload = attempt.questions.map(q => ({
      question_id: q.id,
      selected_answers: answers[q.id] ?? [],
    }));
    setSubmitting(true);
    try {
      const res = await quizService.submitQuiz(attempt.quiz_id, attempt.attempt_id, ansPayload, timeSpent);
      setResult(res);
      setSelectedQuizId(attempt.quiz_id);
      setView('result');
      fetchQuizzes(); // refresh attempt counts
    } catch (e: unknown) {
      const msg = (e as { detail?: string })?.detail || 'Nộp bài thất bại';
      toast.error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const handleViewLeaderboard = async (quizId: number) => {
    setLoadingLB(true);
    setSelectedQuizId(quizId);
    try {
      const data = await quizService.getLeaderboard(quizId);
      setLeaderboard(data.leaderboard);
      setLeaderboardTitle(data.quiz_title);
      setView('leaderboard');
    } catch {
      toast.error('Không tải được bảng xếp hạng');
    } finally {
      setLoadingLB(false);
    }
  };

  const currentQuestion = attempt?.questions[currentIdx];

  // ── RESULT VIEW ──────────────────────────────────────────────
  if (view === 'result' && result) {
    return (
      <AppLayout title="Kết quả bài thi" subtitle="">
        <div className="max-w-2xl mx-auto space-y-6">
          <Card>
            <CardContent className="pt-8 pb-6 text-center">
              <div className="flex justify-center mb-4">
                {result.passed ? <Trophy className="h-12 w-12 text-yellow-500" /> : <XCircle className="h-12 w-12 text-red-400" />}
              </div>
              <h2 className="text-3xl font-bold mb-1">{result.score}%</h2>
              <p className={`text-lg font-medium mb-4 ${result.passed ? 'text-green-600' : 'text-red-500'}`}>
                {result.passed ? 'Đạt yêu cầu!' : 'Chưa đạt yêu cầu'}
              </p>
              <p className="text-muted-foreground">
                Đúng {result.correct_count}/{result.total_questions} câu
                {result.time_spent_seconds && ` · ${Math.floor(result.time_spent_seconds / 60)}p${result.time_spent_seconds % 60}s`}
              </p>
              <div className="flex gap-3 justify-center mt-6">
                <Button variant="outline" onClick={() => setView('list')}>
                  <ChevronLeft className="h-4 w-4 mr-1" /> Danh sách quiz
                </Button>
                {selectedQuizId && (
                  <Button onClick={() => handleViewLeaderboard(selectedQuizId)} className="gap-2">
                    <Trophy className="h-4 w-4" /> Xem bảng xếp hạng
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>

          {result.answers_review && (
            <div className="space-y-3">
              <h3 className="font-semibold text-lg">Chi tiết đáp án</h3>
              {result.answers_review.map((item, i) => (
                <Card key={item.question_id} className={`border-l-4 ${item.is_correct ? 'border-l-green-500' : 'border-l-red-400'}`}>
                  <CardContent className="pt-4 pb-3 space-y-2">
                    <div className="flex items-start gap-2">
                      {item.is_correct
                        ? <CheckCircle2 className="h-4 w-4 text-green-500 mt-0.5 shrink-0" />
                        : <XCircle className="h-4 w-4 text-red-400 mt-0.5 shrink-0" />}
                      <p className="text-sm font-medium">Câu {i + 1}: {item.question_text}</p>
                    </div>
                    <div className="text-xs space-y-1 pl-6">
                      <p>Bạn chọn: <span className="font-medium">{item.selected_answers.join(', ') || '(bỏ trống)'}</span></p>
                      <p className="text-green-700">Đáp án đúng: <span className="font-semibold">{item.correct_answers.join(', ')}</span></p>
                      {item.explanation && <p className="text-muted-foreground italic"><Lightbulb className="inline h-3.5 w-3.5 mr-1" />{item.explanation}</p>}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      </AppLayout>
    );
  }

  // ── LEADERBOARD VIEW ────────────────────────────────────────
  if (view === 'leaderboard') {
    return (
      <AppLayout title={`Bảng xếp hạng`} subtitle={leaderboardTitle}>
        <div className="max-w-xl mx-auto space-y-4">
          <Button variant="outline" onClick={() => setView('list')} className="gap-1">
            <ChevronLeft className="h-4 w-4" /> Quay lại
          </Button>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Trophy className="h-5 w-5 text-yellow-500" /> Top thí sinh
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loadingLB ? (
                <div className="flex justify-center py-6"><Loader2 className="h-6 w-6 animate-spin" /></div>
              ) : leaderboard.length === 0 ? (
                <p className="text-center text-muted-foreground py-6">Chưa có ai làm bài</p>
              ) : (
                <div className="space-y-2">
                  {leaderboard.map(entry => (
                    <div
                      key={entry.user_id}
                      className={`flex items-center gap-3 p-3 rounded-xl ${entry.is_me ? 'bg-primary/10 border border-primary/30' : 'bg-muted/40'}`}
                    >
                      <div className="w-8 flex justify-center shrink-0">
                        <RankMedal rank={entry.rank} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-sm truncate">
                          {entry.full_name} {entry.is_me && <span className="text-primary text-xs">(Bạn)</span>}
                        </p>
                        {entry.student_code && <p className="text-xs text-muted-foreground">{entry.student_code}</p>}
                      </div>
                      <div className="text-right shrink-0">
                        <p className="font-bold text-sm">{entry.best_score}%</p>
                        <p className="text-xs text-muted-foreground">{entry.attempts} lần</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </AppLayout>
    );
  }

  // ── TAKING QUIZ VIEW ────────────────────────────────────────
  if (view === 'taking' && attempt && currentQuestion) {
    const total = attempt.questions.length;
    const answered = Object.keys(answers).length;
    const progress = Math.round((answered / total) * 100);

    return (
      <AppLayout title={attempt.title} subtitle={`Câu ${currentIdx + 1}/${total}`}>
        <div className="max-w-2xl mx-auto space-y-4">
          {/* Header */}
          <Card>
            <CardContent className="py-3 flex items-center justify-between">
              <div className="flex items-center gap-2 text-muted-foreground text-sm">
                <Timer className="h-4 w-4" />
                <TimerDisplay startedAt={attempt.started_at} limitMinutes={attempt.time_limit_minutes} />
              </div>
              <div className="text-sm text-muted-foreground">
                Đã trả lời: {answered}/{total}
              </div>
              <div className="w-24 bg-muted rounded-full h-2">
                <div className="bg-primary h-2 rounded-full transition-all" style={{ width: `${progress}%` }} />
              </div>
            </CardContent>
          </Card>

          {/* Question */}
          <Card>
            <CardContent className="pt-6 pb-4 space-y-4">
              <p className="font-semibold text-base leading-relaxed">
                <span className="text-primary mr-2">Câu {currentIdx + 1}.</span>
                {currentQuestion.question_text}
              </p>
              <div className="space-y-2">
                {currentQuestion.options.map(opt => {
                  const selected = answers[currentQuestion.id]?.includes(opt.key);
                  return (
                    <button
                      key={opt.key}
                      onClick={() => handleSelectAnswer(currentQuestion.id, opt.key, currentQuestion.question_type)}
                      className={`w-full text-left px-4 py-3 rounded-xl border-2 transition-all text-sm
                        ${selected
                          ? 'border-primary bg-primary/10 font-medium'
                          : 'border-border hover:border-primary/50 hover:bg-muted/50'}`}
                    >
                      <span className="font-bold mr-2">{opt.key}.</span>{opt.text}
                    </button>
                  );
                })}
              </div>
            </CardContent>
          </Card>

          {/* Navigation */}
          <div className="flex items-center justify-between">
            <Button variant="outline" disabled={currentIdx === 0} onClick={() => setCurrentIdx(i => i - 1)}>
              <ChevronLeft className="h-4 w-4" /> Trước
            </Button>

            <div className="flex gap-1 flex-wrap justify-center max-w-xs">
              {attempt.questions.map((q, i) => (
                <button
                  key={q.id}
                  onClick={() => setCurrentIdx(i)}
                  className={`w-7 h-7 text-xs rounded-lg font-medium transition-colors
                    ${i === currentIdx ? 'bg-primary text-primary-foreground' : answers[q.id]?.length ? 'bg-green-100 text-green-700' : 'bg-muted text-muted-foreground hover:bg-muted/80'}`}
                >
                  {i + 1}
                </button>
              ))}
            </div>

            {currentIdx < total - 1 ? (
              <Button variant="outline" onClick={() => setCurrentIdx(i => i + 1)}>
                Tiếp <ChevronRight className="h-4 w-4" />
              </Button>
            ) : (
              <Button className="gap-2 bg-green-600 hover:bg-green-700" onClick={handleSubmit} disabled={submitting}>
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Flag className="h-4 w-4" />}
                Nộp bài
              </Button>
            )}
          </div>
        </div>
      </AppLayout>
    );
  }

  // ── QUIZ LIST ───────────────────────────────────────────────
  return (
    <AppLayout title="Bài kiểm tra trắc nghiệm" subtitle="Tham gia làm bài và tranh top xếp hạng">
      <div className="flex justify-end mb-4">
        <Button variant="ghost" size="sm" onClick={fetchQuizzes} disabled={loadingList} className="gap-1">
          <RefreshCw className={`h-4 w-4 ${loadingList ? 'animate-spin' : ''}`} /> Làm mới
        </Button>
      </div>

      {loadingList ? (
        <div className="flex justify-center py-16 text-muted-foreground">
          <Loader2 className="h-6 w-6 animate-spin mr-2" /> Đang tải...
        </div>
      ) : quizzes.length === 0 ? (
        <div className="text-center py-20 text-muted-foreground">
          <BookOpen className="h-14 w-14 mx-auto mb-3 opacity-30" />
          <p>Chưa có bài kiểm tra nào. Giảng viên sẽ tạo sớm!</p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {quizzes.map(quiz => (
            <Card key={quiz.id} className="flex flex-col hover:shadow-md transition-shadow">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between gap-2">
                  <CardTitle className="text-base leading-snug">{quiz.title}</CardTitle>
                  {quiz.my_best_score != null && (
                    <span className="shrink-0 bg-yellow-100 text-yellow-700 text-xs font-bold px-2 py-0.5 rounded-full flex items-center gap-1">
                      <Star className="h-3 w-3" /> {quiz.my_best_score}%
                    </span>
                  )}
                </div>
                {quiz.description && <p className="text-xs text-muted-foreground mt-1">{quiz.description}</p>}
              </CardHeader>
              <CardContent className="flex-1 space-y-2">
                <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                  <span><FileText className="inline h-3.5 w-3.5 mr-1" />{quiz.question_count} câu</span>
                  <span><Clock className="inline h-3.5 w-3.5 mr-1" />{quiz.time_limit_minutes > 0 ? `${quiz.time_limit_minutes}p` : 'Không giới hạn'}</span>
                  <span><CheckCircle2 className="inline h-3.5 w-3.5 mr-1" />Đạt ≥{quiz.pass_score}%</span>
                  <span><Repeat className="inline h-3.5 w-3.5 mr-1" />{quiz.my_attempt_count}/{quiz.max_attempts > 0 ? quiz.max_attempts : '∞'} lần</span>
                </div>
                <div className="flex gap-2 pt-2">
                  <Button
                    size="sm"
                    className="flex-1 gap-1"
                    disabled={!quiz.can_attempt}
                    onClick={() => handleStart(quiz.id)}
                  >
                    {quiz.can_attempt ? <><Play className="h-3.5 w-3.5" />Làm bài</> : <><XCircle className="h-3.5 w-3.5" />Hết lượt</>}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    className="gap-1"
                    onClick={() => handleViewLeaderboard(quiz.id)}
                  >
                    <Trophy className="h-3.5 w-3.5 text-yellow-500" /> BXH
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
