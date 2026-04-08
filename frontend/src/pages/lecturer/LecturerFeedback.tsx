import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Button } from '@/components/ui/button';
import { Star, Loader2, MessageSquare, BarChart3 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { lecturerService, type CourseSection } from '@/services';
import { api } from '@/lib/api';
import { toast } from 'sonner';

interface FeedbackItem {
  id: number;
  rating: number;
  content_rating: number | null;
  teaching_rating: number | null;
  comment: string | null;
  student_name?: string;
  created_at: string;
}

interface FeedbackSummary {
  section_code: string;
  course_name: string | null;
  total: number;
  avg_rating: number | null;
  avg_content_rating: number | null;
  avg_teaching_rating: number | null;
  feedbacks: FeedbackItem[];
}

function StarDisplay({ value }: { value: number }) {
  return (
    <div className="flex gap-0.5">
      {[1, 2, 3, 4, 5].map(s => (
        <Star
          key={s}
          className={`h-4 w-4 ${s <= Math.round(value) ? 'fill-yellow-400 text-yellow-400' : 'text-gray-200'}`}
        />
      ))}
    </div>
  );
}

function RatingBar({ label, value }: { label: string; value: number | null }) {
  if (value === null) return null;
  const pct = ((value - 1) / 4) * 100;
  return (
    <div className="flex items-center gap-3">
      <span className="text-sm text-muted-foreground w-36 shrink-0">{label}</span>
      <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
        <div className="h-full bg-yellow-400 rounded-full transition-all" style={{ width: `${pct}%` }} />
      </div>
      <span className="text-sm font-medium w-8 text-right">{value.toFixed(1)}</span>
    </div>
  );
}

export default function LecturerFeedback() {
  const [sections, setSections] = useState<CourseSection[]>([]);
  const [selectedId, setSelectedId] = useState<string>('');
  const [summary, setSummary] = useState<FeedbackSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingSections, setLoadingSections] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  useEffect(() => {
    lecturerService.getSections()
      .then(data => {
        setError(null);
        setSections(data);
        if (data.length > 0) setSelectedId(String(data[0].id));
      })
      .catch((err: unknown) => {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp học phần';
        setError(message);
        setSections([]);
        toast.error(message);
      })
      .finally(() => setLoadingSections(false));
  }, [retryToken]);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    setError(null);
    setSummary(null);
    api.get<FeedbackSummary>(`/lecturers/feedback/${selectedId}`)
      .then(setSummary)
      .catch((err: unknown) => {
        const message = err instanceof Error ? err.message : 'Không thể tải dữ liệu đánh giá học phần';
        setError(message);
        setSummary(null);
        toast.error(message);
      })
      .finally(() => setLoading(false));
  }, [selectedId, retryToken]);

  return (
    <AppLayout title="Phản hồi môn học" subtitle="Xem đánh giá ẩn danh từ sinh viên">
      <div className="space-y-6">
        {/* Section picker */}
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-4">
              <span className="text-sm font-medium">Chọn lớp học phần:</span>
              {loadingSections ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : error ? (
                <div className="flex items-center gap-3">
                  <span className="text-sm text-destructive">{error}</span>
                  <Button variant="outline" size="sm" onClick={() => setRetryToken(t => t + 1)}>Thử lại</Button>
                </div>
              ) : (
                <Select value={selectedId} onValueChange={setSelectedId}>
                  <SelectTrigger className="w-72">
                    <SelectValue placeholder="Chọn lớp..." />
                  </SelectTrigger>
                  <SelectContent>
                    {sections.map(s => (
                      <SelectItem key={s.id} value={String(s.id)}>
                        {s.code} — {s.course?.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            </div>
          </CardContent>
        </Card>

        {loading && (
          <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin" /></div>
        )}

        {!loading && error && (
          <Card>
            <CardContent className="py-8 text-center">
              <p className="text-destructive mb-4">{error}</p>
              <Button variant="outline" onClick={() => setRetryToken(t => t + 1)}>Thử lại</Button>
            </CardContent>
          </Card>
        )}

        {summary && !loading && !error && (
          <>
            {summary.total === 0 ? (
              <Card>
                <CardContent className="py-12 text-center text-muted-foreground">
                  Chưa có đánh giá nào cho lớp {summary.section_code}
                </CardContent>
              </Card>
            ) : (
              <>
                {/* Summary card */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <BarChart3 className="h-5 w-5 text-primary" />
                      Tổng quan — {summary.section_code}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-center gap-4">
                      <div className="text-center">
                        <p className="text-4xl font-bold text-yellow-500">
                          {summary.avg_rating?.toFixed(1)}
                        </p>
                        <p className="text-xs text-muted-foreground mt-1">/ 5.0</p>
                      </div>
                      <div className="space-y-1">
                        {summary.avg_rating && <StarDisplay value={summary.avg_rating} />}
                        <p className="text-sm text-muted-foreground">{summary.total} đánh giá</p>
                      </div>
                    </div>
                    <div className="space-y-2 pt-2">
                      <RatingBar label="Nội dung môn học" value={summary.avg_content_rating} />
                      <RatingBar label="Phương pháp giảng dạy" value={summary.avg_teaching_rating} />
                    </div>
                  </CardContent>
                </Card>

                {/* Individual feedbacks */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <MessageSquare className="h-5 w-5 text-primary" />
                      Nhận xét từ sinh viên
                      <Badge className="ml-auto">{summary.total}</Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {summary.feedbacks.map((fb, idx) => (
                        <div key={fb.id ?? idx} className="p-4 rounded-lg border space-y-2">
                          <div className="flex items-start justify-between">
                            <div className="flex items-center gap-2">
                              <StarDisplay value={fb.rating} />
                              <span className="text-sm font-medium">{fb.rating}/5</span>
                              {fb.student_name && (
                                <span className="text-sm text-muted-foreground">— {fb.student_name}</span>
                              )}
                            </div>
                            <span className="text-xs text-muted-foreground">
                              {new Date(fb.created_at).toLocaleDateString('vi-VN')}
                            </span>
                          </div>
                          {(fb.content_rating || fb.teaching_rating) && (
                            <div className="flex gap-4 text-xs text-muted-foreground">
                              {fb.content_rating && <span>Nội dung: {fb.content_rating}/5</span>}
                              {fb.teaching_rating && <span>Giảng dạy: {fb.teaching_rating}/5</span>}
                            </div>
                          )}
                          {fb.comment && (
                            <p className="text-sm italic">"{fb.comment}"</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </>
            )}
          </>
        )}
      </div>
    </AppLayout>
  );
}
