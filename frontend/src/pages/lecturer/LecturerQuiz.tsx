import { useEffect, useRef, useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  BookOpen, Upload, FileText, Sparkles, Trophy, Eye,
  Play, Trash2, Globe, Lock, CheckCircle, Loader2, RefreshCw,
} from 'lucide-react';
import { toast } from 'sonner';
import { quizService, QuizListItem } from '@/services/quiz.service';

type Tab = 'list' | 'create-file' | 'create-text';

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { label: string; className: string }> = {
    draft: { label: 'Nháp', className: 'bg-gray-100 text-gray-700' },
    published: { label: 'Đang mở', className: 'bg-green-100 text-green-700' },
    closed: { label: 'Đã đóng', className: 'bg-red-100 text-red-700' },
  };
  const cfg = map[status] ?? { label: status, className: '' };
  return <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${cfg.className}`}>{cfg.label}</span>;
}

export default function LecturerQuiz() {
  const [tab, setTab] = useState<Tab>('list');
  const [quizzes, setQuizzes] = useState<QuizListItem[]>([]);
  const [loadingList, setLoadingList] = useState(true);

  // File upload form
  const [file, setFile] = useState<File | null>(null);
  const [fileTitle, setFileTitle] = useState('');
  const [fileDesc, setFileDesc] = useState('');
  const [fileNumQ, setFileNumQ] = useState(10);
  const [fileDiff, setFileDiff] = useState<'easy' | 'medium' | 'hard'>('medium');
  const [fileTime, setFileTime] = useState(30);
  const [filePass, setFilePass] = useState(50);
  const [fileAttempts, setFileAttempts] = useState(3);
  const [generating, setGenerating] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  // Text form
  const [text, setText] = useState('');
  const [textTitle, setTextTitle] = useState('');
  const [textDesc, setTextDesc] = useState('');
  const [textNumQ, setTextNumQ] = useState(10);
  const [textDiff, setTextDiff] = useState<'easy' | 'medium' | 'hard'>('medium');
  const [textTime, setTextTime] = useState(30);
  const [textPass, setTextPass] = useState(50);
  const [textAttempts, setTextAttempts] = useState(3);
  const [generatingText, setGeneratingText] = useState(false);

  const fetchQuizzes = async () => {
    setLoadingList(true);
    try {
      const data = await quizService.getMyQuizzes();
      setQuizzes(data);
    } catch {
      toast.error('Không thể tải danh sách quiz');
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => { fetchQuizzes(); }, []);

  const handleGenerateFromFile = async () => {
    if (!file) return toast.error('Chọn file trước');
    if (!fileTitle.trim()) return toast.error('Nhập tên bộ đề');
    setGenerating(true);
    try {
      const res = await quizService.generateFromFile(file, {
        title: fileTitle,
        description: fileDesc || undefined,
        num_questions: fileNumQ,
        difficulty: fileDiff,
        time_limit_minutes: fileTime,
        pass_score: filePass,
        max_attempts: fileAttempts,
      });
      toast.success(res.message);
      setTab('list');
      setFile(null);
      setFileTitle('');
      setFileDesc('');
      await fetchQuizzes();
    } catch (e: unknown) {
      const msg = (e instanceof Error ? e.message : null)
        || (e as { detail?: string })?.detail
        || 'Tạo quiz thất bại';
      toast.error(msg);
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerateFromText = async () => {
    if (!text.trim() || text.length < 100) return toast.error('Nội dung quá ngắn (ít nhất 100 ký tự)');
    if (!textTitle.trim()) return toast.error('Nhập tên bộ đề');
    setGeneratingText(true);
    try {
      const res = await quizService.generateFromText({
        text,
        title: textTitle,
        description: textDesc || undefined,
        num_questions: textNumQ,
        difficulty: textDiff,
        time_limit_minutes: textTime,
        pass_score: textPass,
        max_attempts: textAttempts,
      });
      toast.success(res.message);
      setTab('list');
      setText('');
      setTextTitle('');
      setTextDesc('');
      await fetchQuizzes();
    } catch (e: unknown) {
      const msg = (e instanceof Error ? e.message : null)
        || (e as { detail?: string })?.detail
        || 'Tạo quiz thất bại';
      toast.error(msg);
    } finally {
      setGeneratingText(false);
    }
  };

  const handlePublish = async (id: number) => {
    try {
      await quizService.publishQuiz(id);
      toast.success('Đã publish — sinh viên có thể làm bài');
      setQuizzes(prev => prev.map(q => q.id === id ? { ...q, status: 'published' } : q));
    } catch { toast.error('Publish thất bại'); }
  };

  const handleClose = async (id: number) => {
    try {
      await quizService.closeQuiz(id);
      toast.success('Đã đóng quiz');
      setQuizzes(prev => prev.map(q => q.id === id ? { ...q, status: 'closed' } : q));
    } catch { toast.error('Đóng quiz thất bại'); }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Xoá quiz này? Tất cả lịch sử làm bài sẽ bị xoá.')) return;
    try {
      await quizService.deleteQuiz(id);
      toast.success('Đã xoá quiz');
      setQuizzes(prev => prev.filter(q => q.id !== id));
    } catch { toast.error('Xoá thất bại'); }
  };

  const difficultyLabel = { easy: 'Dễ', medium: 'Vừa', hard: 'Khó' };

  return (
    <AppLayout title="Quản lý Quiz" subtitle="Tạo bộ câu hỏi AI từ tài liệu, quản lý và xem kết quả sinh viên">
      {/* Tabs */}
      <div className="flex gap-2 mb-6">
        {([
          { key: 'list', label: 'Danh sách quiz', icon: BookOpen },
          { key: 'create-file', label: 'Tạo từ file', icon: Upload },
          { key: 'create-text', label: 'Tạo từ văn bản', icon: FileText },
        ] as { key: Tab; label: string; icon: React.ComponentType<{ className?: string }> }[]).map(({ key, label, icon: Icon }) => (
          <Button
            key={key}
            variant={tab === key ? 'default' : 'outline'}
            onClick={() => setTab(key)}
            className="gap-2"
          >
            <Icon className="h-4 w-4" />
            {label}
          </Button>
        ))}
      </div>

      {/* === LIST === */}
      {tab === 'list' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <BookOpen className="h-5 w-5 text-primary" />
              Bộ đề của tôi ({quizzes.length})
            </CardTitle>
            <Button variant="ghost" size="icon" onClick={fetchQuizzes} disabled={loadingList}>
              <RefreshCw className={`h-4 w-4 ${loadingList ? 'animate-spin' : ''}`} />
            </Button>
          </CardHeader>
          <CardContent>
            {loadingList ? (
              <div className="flex justify-center py-8 text-muted-foreground">
                <Loader2 className="h-6 w-6 animate-spin mr-2" /> Đang tải...
              </div>
            ) : quizzes.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground">
                <Sparkles className="h-12 w-12 mx-auto mb-3 opacity-30" />
                <p>Chưa có quiz nào. Tạo từ file hoặc văn bản!</p>
              </div>
            ) : (
              <div className="space-y-3">
                {quizzes.map(quiz => (
                  <div key={quiz.id} className="border rounded-xl p-4 flex flex-col sm:flex-row sm:items-center gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap mb-1">
                        <p className="font-semibold text-sm">{quiz.title}</p>
                        <StatusBadge status={quiz.status} />
                        {quiz.ai_generated && (
                          <span className="text-xs bg-purple-100 text-purple-700 px-2 py-0.5 rounded-full flex items-center gap-1">
                            <Sparkles className="h-3 w-3" /> AI
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {quiz.question_count} câu · {quiz.time_limit_minutes}p ·
                        Đạt ≥{quiz.pass_score}% · {quiz.attempt_count ?? 0} lượt làm
                      </p>
                      {quiz.source_document_name && (
                        <p className="text-xs text-muted-foreground mt-0.5"><FileText className="inline h-3.5 w-3.5 mr-1" />{quiz.source_document_name}</p>
                      )}
                    </div>
                    <div className="flex gap-2 flex-wrap shrink-0">
                      {quiz.status === 'draft' && (
                        <Button size="sm" variant="outline" className="gap-1 text-green-600 border-green-300"
                          onClick={() => handlePublish(quiz.id)}>
                          <Globe className="h-3.5 w-3.5" /> Publish
                        </Button>
                      )}
                      {quiz.status === 'published' && (
                        <Button size="sm" variant="outline" className="gap-1 text-orange-600 border-orange-300"
                          onClick={() => handleClose(quiz.id)}>
                          <Lock className="h-3.5 w-3.5" /> Đóng
                        </Button>
                      )}
                      {quiz.status === 'closed' && (
                        <Button size="sm" variant="outline" className="gap-1 text-blue-600 border-blue-300"
                          onClick={() => handlePublish(quiz.id)}>
                          <Play className="h-3.5 w-3.5" /> Mở lại
                        </Button>
                      )}
                      <Button size="sm" variant="ghost" className="gap-1 text-red-500"
                        onClick={() => handleDelete(quiz.id)}>
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* === CREATE FROM FILE === */}
      {tab === 'create-file' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="h-5 w-5 text-primary" />
              Tạo bộ đề từ file tài liệu
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div
              className="border-2 border-dashed border-muted-foreground/30 rounded-xl p-8 text-center cursor-pointer hover:border-primary/50 transition-colors"
              onClick={() => fileRef.current?.click()}
            >
              {file ? (
                <div className="flex items-center justify-center gap-2">
                  <CheckCircle className="h-5 w-5 text-green-500" />
                  <span className="font-medium">{file.name}</span>
                  <span className="text-xs text-muted-foreground">({(file.size / 1024).toFixed(0)} KB)</span>
                </div>
              ) : (
                <>
                  <Upload className="h-10 w-10 mx-auto mb-2 text-muted-foreground/40" />
                  <p className="text-muted-foreground">Kéo thả hoặc click để chọn file</p>
                  <p className="text-xs text-muted-foreground mt-1">Hỗ trợ: .txt, .md, .pdf, .docx (tối đa 10MB)</p>
                </>
              )}
              <input
                ref={fileRef}
                type="file"
                accept=".txt,.md,.pdf,.docx"
                className="hidden"
                onChange={e => setFile(e.target.files?.[0] ?? null)}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1">
                <label className="text-sm font-medium">Tên bộ đề *</label>
                <Input value={fileTitle} onChange={e => setFileTitle(e.target.value)} placeholder="Ví dụ: Trắc nghiệm Chương 1" />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Mô tả</label>
                <Input value={fileDesc} onChange={e => setFileDesc(e.target.value)} placeholder="Mô tả ngắn" />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Số câu hỏi</label>
                <Input type="number" min={3} max={50} value={fileNumQ} onChange={e => setFileNumQ(Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Mức độ</label>
                <Select value={fileDiff} onValueChange={v => setFileDiff(v as typeof fileDiff)}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {(['easy', 'medium', 'hard'] as const).map(d => (
                      <SelectItem key={d} value={d}>{difficultyLabel[d]}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Thời gian làm bài (phút, 0 = không giới hạn)</label>
                <Input type="number" min={0} max={180} value={fileTime} onChange={e => setFileTime(Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Điểm đạt (%)</label>
                <Input type="number" min={0} max={100} value={filePass} onChange={e => setFilePass(Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Số lần làm tối đa (0 = không giới hạn)</label>
                <Input type="number" min={0} max={10} value={fileAttempts} onChange={e => setFileAttempts(Number(e.target.value))} />
              </div>
            </div>

            <Button className="gap-2" onClick={handleGenerateFromFile} disabled={generating}>
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {generating ? 'AI đang tạo câu hỏi...' : 'Tạo bộ đề bằng AI'}
            </Button>
          </CardContent>
        </Card>
      )}

      {/* === CREATE FROM TEXT === */}
      {tab === 'create-text' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              Tạo bộ đề từ văn bản
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1">
              <label className="text-sm font-medium">Nội dung tài liệu *</label>
              <Textarea
                value={text}
                onChange={e => setText(e.target.value)}
                placeholder="Dán nội dung bài giảng, chương sách, slide... vào đây (ít nhất 100 ký tự)"
                className="min-h-[200px] font-mono text-sm"
              />
              <p className="text-xs text-muted-foreground">{text.length} ký tự</p>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1">
                <label className="text-sm font-medium">Tên bộ đề *</label>
                <Input value={textTitle} onChange={e => setTextTitle(e.target.value)} placeholder="Ví dụ: Ôn tập Giải tích" />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Mô tả</label>
                <Input value={textDesc} onChange={e => setTextDesc(e.target.value)} placeholder="Mô tả ngắn" />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Số câu hỏi</label>
                <Input type="number" min={3} max={50} value={textNumQ} onChange={e => setTextNumQ(Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Mức độ</label>
                <Select value={textDiff} onValueChange={v => setTextDiff(v as typeof textDiff)}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {(['easy', 'medium', 'hard'] as const).map(d => (
                      <SelectItem key={d} value={d}>{difficultyLabel[d]}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Thời gian (phút)</label>
                <Input type="number" min={0} max={180} value={textTime} onChange={e => setTextTime(Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Điểm đạt (%)</label>
                <Input type="number" min={0} max={100} value={textPass} onChange={e => setTextPass(Number(e.target.value))} />
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium">Số lần làm tối đa</label>
                <Input type="number" min={0} max={10} value={textAttempts} onChange={e => setTextAttempts(Number(e.target.value))} />
              </div>
            </div>

            <Button className="gap-2" onClick={handleGenerateFromText} disabled={generatingText}>
              {generatingText ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {generatingText ? 'AI đang tạo câu hỏi...' : 'Tạo bộ đề bằng AI'}
            </Button>
          </CardContent>
        </Card>
      )}
    </AppLayout>
  );
}
