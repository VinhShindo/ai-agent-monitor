import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Star, Loader2, MessageSquare, CheckCircle } from 'lucide-react';
import { useState, useEffect } from 'react';
import { studentService } from '@/services';
import type { Enrollment } from '@/services/student.service';
import { toast } from 'sonner';

function StarRating({
  value,
  onChange,
  size = 'md',
}: {
  value: number;
  onChange?: (v: number) => void;
  size?: 'sm' | 'md';
}) {
  const [hover, setHover] = useState(0);
  const sz = size === 'sm' ? 'h-4 w-4' : 'h-7 w-7';
  return (
    <div className="flex gap-1">
      {[1, 2, 3, 4, 5].map(star => (
        <Star
          key={star}
          className={`${sz} cursor-pointer transition-colors ${
            star <= (hover || value) ? 'fill-yellow-400 text-yellow-400' : 'text-gray-300'
          }`}
          onClick={() => onChange?.(star)}
          onMouseEnter={() => onChange && setHover(star)}
          onMouseLeave={() => onChange && setHover(0)}
        />
      ))}
    </div>
  );
}

const RATING_LABELS: Record<number, string> = {
  1: 'Rất kém',
  2: 'Kém',
  3: 'Bình thường',
  4: 'Tốt',
  5: 'Xuất sắc',
};

export default function StudentFeedback() {
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);;
  const [submitted, setSubmitted] = useState<Set<number>>(new Set());
  const [myFeedbacks, setMyFeedbacks] = useState<Awaited<ReturnType<typeof studentService.getMyFeedbacks>>>([]);
  const [loading, setLoading] = useState(true);

  // Dialog state
  const [open, setOpen] = useState(false);
  const [selectedSection, setSelectedSection] = useState<number | null>(null);
  const [rating, setRating] = useState(0);
  const [contentRating, setContentRating] = useState(0);
  const [teachingRating, setTeachingRating] = useState(0);
  const [comment, setComment] = useState('');
  const [isAnonymous, setIsAnonymous] = useState(true);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const [enrs, fbs] = await Promise.all([
          studentService.getEnrollments(),
          studentService.getMyFeedbacks(),
        ]);
        setEnrollments(enrs.filter(e => e.status === 'enrolled'));
        setMyFeedbacks(fbs);
        setSubmitted(new Set(fbs.map(f => f.section_id)));
      } catch {
        toast.error('Không thể tải dữ liệu');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const openDialog = (sectionId: number) => {
    setSelectedSection(sectionId);
    setRating(0);
    setContentRating(0);
    setTeachingRating(0);
    setComment('');
    setIsAnonymous(true);
    setOpen(true);
  };

  const handleSubmit = async () => {
    if (!selectedSection || rating === 0) {
      toast.error('Vui lòng chọn số sao đánh giá tổng thể');
      return;
    }
    setSending(true);
    try {
      await studentService.submitFeedback({
        section_id: selectedSection,
        rating,
        content_rating: contentRating || undefined,
        teaching_rating: teachingRating || undefined,
        comment: comment.trim() || undefined,
        is_anonymous: isAnonymous,
      });
      toast.success('Đã gửi đánh giá thành công!');
      setSubmitted(prev => new Set([...prev, selectedSection]));
      // Refresh my feedbacks
      const fbs = await studentService.getMyFeedbacks();
      setMyFeedbacks(fbs);
      setOpen(false);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      toast.error(msg || 'Gửi đánh giá thất bại');
    } finally {
      setSending(false);
    }
  };

  return (
    <AppLayout title="Đánh giá môn học" subtitle="Gửi nhận xét về các lớp học phần bạn đang theo học">
      <Tabs defaultValue="evaluate">
        <TabsList>
          <TabsTrigger value="evaluate">Đánh giá môn học</TabsTrigger>
          <TabsTrigger value="history">
            Đã gửi
            {myFeedbacks.length > 0 && <Badge className="ml-2">{myFeedbacks.length}</Badge>}
          </TabsTrigger>
        </TabsList>

        {/* ─── Tab: Đánh giá ─── */}
        <TabsContent value="evaluate" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Star className="h-5 w-5 text-yellow-500" />
                Các môn học có thể đánh giá
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin" /></div>
              ) : enrollments.length === 0 ? (
                <p className="text-center text-muted-foreground py-8">Không có môn học nào</p>
              ) : (
                <div className="space-y-3">
                  {enrollments.map(enr => {
                    const done = submitted.has(enr.section_id);
                    return (
                      <div key={enr.id} className="flex items-center justify-between p-4 rounded-lg border">
                        <div>
                          <p className="font-medium">{enr.course_name}</p>
                          <p className="text-sm text-muted-foreground">Mã lớp: {enr.section_id} · {enr.credits} TC</p>
                        </div>
                        {done ? (
                          <Badge variant="secondary" className="flex items-center gap-1 text-green-700 bg-green-100">
                            <CheckCircle className="h-3.5 w-3.5" /> Đã đánh giá
                          </Badge>
                        ) : (
                          <Button size="sm" onClick={() => openDialog(enr.section_id)}>
                            <Star className="h-4 w-4 mr-1" /> Đánh giá
                          </Button>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* ─── Tab: Đã gửi ─── */}
        <TabsContent value="history" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <MessageSquare className="h-5 w-5 text-primary" />
                Lịch sử đánh giá
              </CardTitle>
            </CardHeader>
            <CardContent>
              {myFeedbacks.length === 0 ? (
                <p className="text-center text-muted-foreground py-8">Chưa có đánh giá nào</p>
              ) : (
                <div className="space-y-4">
                  {myFeedbacks.map(fb => (
                    <div key={fb.id} className="p-4 rounded-lg border space-y-2">
                      <div className="flex items-start justify-between">
                        <div>
                          <p className="font-medium">{fb.course_name}</p>
                          <p className="text-sm text-muted-foreground">{fb.section_code}</p>
                        </div>
                        <p className="text-xs text-muted-foreground">
                          {new Date(fb.created_at).toLocaleDateString('vi-VN')}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <StarRating value={fb.rating} size="sm" />
                        <span className="text-sm font-medium text-muted-foreground">{RATING_LABELS[fb.rating]}</span>
                      </div>
                      {fb.comment && <p className="text-sm italic text-muted-foreground">"{fb.comment}"</p>}
                      {fb.is_anonymous && <Badge variant="outline" className="text-xs">Ẩn danh</Badge>}
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* ─── Feedback Dialog ─── */}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Đánh giá môn học</DialogTitle>
          </DialogHeader>
          <div className="space-y-5 py-2">
            <div className="space-y-2">
              <Label>Đánh giá tổng thể <span className="text-destructive">*</span></Label>
              <div className="flex items-center gap-3">
                <StarRating value={rating} onChange={setRating} />
                {rating > 0 && <span className="text-sm text-muted-foreground">{RATING_LABELS[rating]}</span>}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Nội dung môn học</Label>
                <StarRating value={contentRating} onChange={setContentRating} />
              </div>
              <div className="space-y-2">
                <Label>Phương pháp giảng dạy</Label>
                <StarRating value={teachingRating} onChange={setTeachingRating} />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Nhận xét (tùy chọn)</Label>
              <Textarea
                value={comment}
                onChange={e => setComment(e.target.value)}
                placeholder="Chia sẻ cảm nhận của bạn về môn học..."
                rows={3}
              />
            </div>
            <div className="flex items-center gap-3">
              <Switch id="anon" checked={isAnonymous} onCheckedChange={setIsAnonymous} />
              <Label htmlFor="anon">Gửi ẩn danh</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setOpen(false)}>Hủy</Button>
            <Button onClick={handleSubmit} disabled={sending || rating === 0}>
              {sending ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Star className="h-4 w-4 mr-2" />}
              Gửi đánh giá
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
