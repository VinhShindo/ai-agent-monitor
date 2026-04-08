import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { ClipboardList, Save, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { advisorService, type AdvisedStudent } from '@/services';

const advisingTopics = [
  { value: 'Học tập', label: 'Học tập' },
  { value: 'Chuyên cần', label: 'Chuyên cần' },
  { value: 'Tài chính', label: 'Tài chính' },
  { value: 'Hướng nghiệp', label: 'Hướng nghiệp' },
  { value: 'Cá nhân', label: 'Cá nhân' },
  { value: 'Khác', label: 'Khác' },
];

export default function AdvisorAdvisingSession() {
  const [students, setStudents] = useState<AdvisedStudent[]>([]);
  const [loadingStudents, setLoadingStudents] = useState(true);
  const [saving, setSaving] = useState(false);

  const [selectedStudentId, setSelectedStudentId] = useState('');
  const [topic, setTopic] = useState('');
  const [summary, setSummary] = useState('');

  useEffect(() => {
    const fetchStudents = async () => {
      setLoadingStudents(true);
      try {
        const data = await advisorService.getStudents();
        setStudents(data);
      } catch {
        toast.error('Không thể tải danh sách sinh viên');
      } finally {
        setLoadingStudents(false);
      }
    };
    fetchStudents();
  }, []);

  const handleSave = async () => {
    if (!selectedStudentId || !topic) {
      toast.error('Vui lòng chọn sinh viên và chủ đề tư vấn');
      return;
    }
    setSaving(true);
    try {
      await advisorService.createAdvisingSession({
        student_id: Number(selectedStudentId),
        topic,
        summary: summary || undefined,
      });
      toast.success('Đã lưu buổi tư vấn thành công!');
      setSelectedStudentId('');
      setTopic('');
      setSummary('');
    } catch {
      toast.error('Lưu buổi tư vấn thất bại');
    } finally {
      setSaving(false);
    }
  };

  const selectedStudent = students.find((s) => String(s.id) === selectedStudentId);

  return (
    <AppLayout title="Ghi nhận tư vấn" subtitle="Ghi nhận buổi tư vấn trực tiếp với sinh viên">
      <div className="max-w-3xl mx-auto">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ClipboardList className="h-5 w-5 text-primary" />
              Biên bản tư vấn
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <label className="text-sm font-medium">Sinh viên</label>
                <Select value={selectedStudentId} onValueChange={setSelectedStudentId} disabled={loadingStudents}>
                  <SelectTrigger>
                    {loadingStudents ? (
                      <span className="flex items-center gap-2 text-muted-foreground">
                        <Loader2 className="h-4 w-4 animate-spin" /> Đang tải...
                      </span>
                    ) : (
                      <SelectValue placeholder="Chọn sinh viên" />
                    )}
                  </SelectTrigger>
                  <SelectContent>
                    {students.map((student) => (
                      <SelectItem key={student.id} value={String(student.id)}>
                        <div className="flex items-center gap-2">
                          <Avatar className="h-6 w-6">
                            <AvatarFallback className="text-xs bg-primary text-primary-foreground">
                              {student.full_name.split(' ').slice(-1)[0][0]}
                            </AvatarFallback>
                          </Avatar>
                          {student.full_name} ({student.student_code})
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium">Chủ đề tư vấn</label>
                <Select value={topic} onValueChange={setTopic}>
                  <SelectTrigger>
                    <SelectValue placeholder="Chọn chủ đề" />
                  </SelectTrigger>
                  <SelectContent>
                    {advisingTopics.map((t) => (
                      <SelectItem key={t.value} value={t.value}>
                        {t.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {selectedStudent && (
              <div className="rounded-lg bg-muted/50 p-4 text-sm space-y-1">
                <p className="font-medium">{selectedStudent.full_name}</p>
                <p className="text-muted-foreground">
                  {selectedStudent.student_code} • {selectedStudent.class_code ?? 'Chưa có lớp'}
                  {selectedStudent.gpa_4 != null && (
                    <> • GPA 4: <span className="font-medium">{selectedStudent.gpa_4.toFixed(2)}</span></>
                  )}
                </p>
                {selectedStudent.academic_status && (
                  <p className="text-muted-foreground">Trạng thái: {selectedStudent.academic_status}</p>
                )}
              </div>
            )}

            <div className="space-y-2">
              <label className="text-sm font-medium">Nội dung trao đổi</label>
              <Textarea
                placeholder="Mô tả chi tiết nội dung buổi tư vấn..."
                rows={6}
                value={summary}
                onChange={(e) => setSummary(e.target.value)}
              />
            </div>

            <div className="flex justify-end gap-3 pt-4 border-t">
              <Button
                variant="outline"
                onClick={() => { setSelectedStudentId(''); setTopic(''); setSummary(''); }}
                disabled={saving}
              >
                Hủy
              </Button>
              <Button onClick={handleSave} disabled={saving || loadingStudents}>
                {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                Lưu biên bản
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
