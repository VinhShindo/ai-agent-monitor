import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Lightbulb, Loader2, Send, Users, AlertTriangle } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { api } from '@/lib/api';
import { advisorService, type AdvisedStudent } from '@/services';

interface Template {
  label: string;
  title: string;
  content: string;
}

const TEMPLATES: Template[] = [
  {
    label: 'GPA thấp',
    title: 'Cải thiện kết quả học tập',
    content:
      'Em cần tập trung hơn vào việc học tập. Hãy xem xét lại thời gian biểu, ôn tập đầy đủ các môn và tìm kiếm sự hỗ trợ từ giảng viên khi gặp khó khăn. Nếu cần, hãy đến văn phòng cố vấn để được tư vấn trực tiếp.',
  },
  {
    label: 'Cảnh báo học tập',
    title: 'Lưu ý tình trạng học tập đặc biệt',
    content:
      'Em đang trong tình trạng cảnh báo học tập. Để thoát khỏi tình trạng này, em cần đạt GPA tối thiểu theo quy định trong kỳ học tiếp theo. Hãy liên hệ với cố vấn học tập sớm để được lên kế hoạch cải thiện.',
  },
  {
    label: 'Đăng ký học phần',
    title: 'Nhắc nhở đăng ký học phần',
    content:
      'Học kỳ mới sắp bắt đầu, hãy nhớ đăng ký học phần đúng hạn và đầy đủ theo lộ trình học tập. Kiểm tra các môn điều kiện tiên quyết trước khi đăng ký.',
  },
  {
    label: 'Khuyến khích',
    title: 'Động viên và khích lệ',
    content:
      'Em đã có sự tiến bộ đáng kể trong kỳ học vừa qua. Hãy tiếp tục phát huy và duy trì tinh thần học tập tích cực. Nếu có bất kỳ khó khăn nào, đừng ngại liên hệ với thầy/cô cố vấn.',
  },
];

export default function AdvisorRecommendations() {
  const [students, setStudents] = useState<AdvisedStudent[]>([]);
  const [loadingStudents, setLoadingStudents] = useState(true);
  const [mode, setMode] = useState<'all' | 'selected' | 'at-risk'>('all');
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [sending, setSending] = useState(false);

  useEffect(() => {
    advisorService.getStudents()
      .then(setStudents)
      .catch(() => toast.error('Không thể tải danh sách sinh viên'))
      .finally(() => setLoadingStudents(false));
  }, []);

  const toggleStudent = (id: number) =>
    setSelectedIds(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);

  const applyTemplate = (tpl: Template) => {
    setTitle(tpl.title);
    setContent(tpl.content);
  };

  const handleSend = async () => {
    if (!title.trim() || !content.trim()) {
      toast.error('Vui lòng nhập tiêu đề và nội dung');
      return;
    }

    let studentIds: number[];
    if (mode === 'all') {
      studentIds = students.map(s => s.id);
    } else if (mode === 'at-risk') {
      studentIds = students
        .filter(s => s.academic_status && s.academic_status !== 'normal' && s.academic_status !== 'Bình thường')
        .map(s => s.id);
    } else {
      studentIds = selectedIds;
    }

    if (studentIds.length === 0) {
      toast.error('Không có sinh viên nào được chọn');
      return;
    }

    setSending(true);
    try {
      await api.post('/advisors/recommendations', {
        student_ids: studentIds,
        title,
        content,
      });
      toast.success(`Đã gửi lời khuyên cho ${studentIds.length} sinh viên`);
      setTitle('');
      setContent('');
      setSelectedIds([]);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Gửi thất bại');
    } finally {
      setSending(false);
    }
  };

  const atRiskCount = students.filter(
    s => s.academic_status && s.academic_status !== 'normal' && s.academic_status !== 'Bình thường',
  ).length;

  return (
    <AppLayout title="Gửi lời khuyên học tập" subtitle="Gửi khuyến nghị / tư vẫn học tập đến sinh viên">
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Recipient selection */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="h-5 w-5 text-primary" />
              Chọn người nhận
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-3">
              <Button
                variant={mode === 'all' ? 'default' : 'outline'}
                size="sm"
                onClick={() => { setMode('all'); setSelectedIds([]); }}
              >
                Toàn bộ sinh viên ({students.length})
              </Button>
              <Button
                variant={mode === 'at-risk' ? 'default' : 'outline'}
                size="sm"
                onClick={() => { setMode('at-risk'); setSelectedIds([]); }}
              >
                <AlertTriangle className="mr-1 h-3 w-3" />
                Sinh viên nguy cơ ({atRiskCount})
              </Button>
              <Button
                variant={mode === 'selected' ? 'default' : 'outline'}
                size="sm"
                onClick={() => setMode('selected')}
              >
                Chọn từng sinh viên
              </Button>
            </div>

            {mode === 'selected' && (
              <div className="border rounded-lg p-3 max-h-52 overflow-y-auto space-y-1">
                {loadingStudents ? (
                  <div className="flex items-center justify-center py-4 text-muted-foreground">
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />Đang tải...
                  </div>
                ) : students.length === 0 ? (
                  <p className="text-center text-muted-foreground py-2">Không có sinh viên</p>
                ) : students.map(s => (
                  <label key={s.id} className="flex items-center gap-2 cursor-pointer text-sm hover:bg-muted/50 rounded p-1">
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(s.id)}
                      onChange={() => toggleStudent(s.id)}
                    />
                    <span>{s.full_name}</span>
                    <span className="text-muted-foreground">({s.student_code})</span>
                    {s.academic_status && s.academic_status !== 'normal' && s.academic_status !== 'Bình thường' && (
                      <Badge className="ml-auto text-xs bg-yellow-100 text-yellow-700">{s.academic_status}</Badge>
                    )}
                  </label>
                ))}
              </div>
            )}

            {mode === 'selected' && selectedIds.length > 0 && (
              <p className="text-sm text-muted-foreground">Đã chọn {selectedIds.length} sinh viên</p>
            )}
          </CardContent>
        </Card>

        {/* Templates */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Lightbulb className="h-5 w-5 text-primary" />
              Mẫu lời khuyên nhanh
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {TEMPLATES.map(tpl => (
                <Button key={tpl.label} variant="outline" size="sm" onClick={() => applyTemplate(tpl)}>
                  {tpl.label}
                </Button>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Message form */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Send className="h-5 w-5 text-primary" />
              Soạn lời khuyên
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Tiêu đề</Label>
              <Input
                placeholder="Tiêu đề lời khuyên..."
                value={title}
                onChange={e => setTitle(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label>Nội dung</Label>
              <Textarea
                placeholder="Nhập nội dung lời khuyên / khuyến nghị học tập..."
                rows={6}
                value={content}
                onChange={e => setContent(e.target.value)}
              />
              <p className="text-xs text-muted-foreground text-right">{content.length} ký tự</p>
            </div>
            <div className="flex justify-end">
              <Button onClick={handleSend} disabled={sending} className="min-w-[140px]">
                {sending
                  ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Đang gửi...</>
                  : <><Send className="mr-2 h-4 w-4" />Gửi lời khuyên</>
                }
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
