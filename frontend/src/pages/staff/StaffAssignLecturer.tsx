import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Search, Edit, UserPlus, GraduationCap, Loader2 } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useState, useEffect } from 'react';
import { staffService } from '@/services';
import type { CourseSection as StaffCourseSection, Term, LecturerItem } from '@/services/staff.service';
import { toast } from 'sonner';

export default function StaffAssignLecturer() {
  const [loading, setLoading] = useState(true);
  const [sections, setSections] = useState<StaffCourseSection[]>([]);
  const [terms, setTerms] = useState<Term[]>([]);
  const [lecturers, setLecturers] = useState<LecturerItem[]>([]);
  const [selectedTermId, setSelectedTermId] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedSection, setSelectedSection] = useState<StaffCourseSection | null>(null);
  const [selectedLecturerId, setSelectedLecturerId] = useState<string>('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  useEffect(() => {
    Promise.all([
      staffService.getTerms(),
      staffService.getLecturers(),
    ]).then(([termsData, lecturersData]) => {
      setError(null);
      setTerms(termsData);
      setLecturers(lecturersData);
    }).catch((err: unknown) => {
      const message = err instanceof Error ? err.message : 'Không thể tải dữ liệu giảng viên/học kỳ';
      setError(message);
      setLecturers([]);
      toast.error(message);
    });
  }, [retryToken]);

  useEffect(() => {
    fetchSections();
  }, [selectedTermId]);

  const fetchSections = async () => {
    setLoading(true);
    try {
      const termId = selectedTermId !== 'all' ? Number(selectedTermId) : undefined;
      setError(null);
      const data = await staffService.getCourseSections(termId);
      setSections(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp học phần';
      setError(message);
      setSections([]);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const openAssignDialog = (section: StaffCourseSection) => {
    setSelectedSection(section);
    setSelectedLecturerId(section.lecturer_id ? String(section.lecturer_id) : '');
    setDialogOpen(true);
  };

  const handleAssign = async () => {
    if (!selectedSection || !selectedLecturerId) return;
    setSaving(true);
    try {
      await staffService.assignLecturerToSection(selectedSection.id, Number(selectedLecturerId));
      toast.success('Phân công giảng viên thành công');
      setDialogOpen(false);
      fetchSections();
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể phân công giảng viên';
      toast.error(message);
    } finally {
      setSaving(false);
    }
  };

  const getLecturerName = (lecturerId: number | null) => {
    if (!lecturerId) return null;
    const lec = lecturers.find(l => l.id === lecturerId);
    return lec ? lec.full_name : null;
  };

  const filtered = sections.filter(s => {
    const courseName = s.course?.name ?? '';
    const sectionCode = s.code ?? '';
    const matchSearch = courseName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      sectionCode.toLowerCase().includes(searchTerm.toLowerCase());
    const isAssigned = s.lecturer_id !== null;
    const matchStatus = statusFilter === 'all' ||
      (statusFilter === 'assigned' && isAssigned) ||
      (statusFilter === 'pending' && !isAssigned);
    return matchSearch && matchStatus;
  });

  if (loading && sections.length === 0) {
    return (
      <AppLayout title="Phân công giảng viên">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Phân công giảng viên" subtitle="Phân công giảng viên cho các lớp học phần">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="flex gap-4 flex-1 flex-wrap">
            <Select value={selectedTermId} onValueChange={setSelectedTermId}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="Học kỳ" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Tất cả học kỳ</SelectItem>
                {terms.map(t => (
                  <SelectItem key={t.id} value={String(t.id)}>{t.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-44">
                <SelectValue placeholder="Trạng thái" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Tất cả</SelectItem>
                <SelectItem value="assigned">Đã phân công</SelectItem>
                <SelectItem value="pending">Chưa phân công</SelectItem>
              </SelectContent>
            </Select>
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Tìm kiếm mã LHP, môn học..."
                className="pl-9"
                value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
              />
            </div>
          </div>
        </div>

        {error && (
          <Card>
            <CardContent className="p-4 flex items-center justify-between gap-4">
              <p className="text-sm text-destructive">{error}</p>
              <Button variant="outline" onClick={() => setRetryToken(t => t + 1)}>Thử lại</Button>
            </CardContent>
          </Card>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <GraduationCap className="h-5 w-5" />
              Phân công giảng dạy ({filtered.length} lớp học phần)
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin" />
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Mã LHP</TableHead>
                    <TableHead>Môn học</TableHead>
                    <TableHead>Giảng viên</TableHead>
                    <TableHead>Bộ môn</TableHead>
                    <TableHead>Phòng</TableHead>
                    <TableHead>Trạng thái</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filtered.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={7} className="text-center text-muted-foreground py-8">
                        Không có lớp học phần nào
                      </TableCell>
                    </TableRow>
                  ) : (
                    filtered.map(section => {
                      const lecturerName = getLecturerName(section.lecturer_id);
                      const lec = lecturers.find(l => l.id === section.lecturer_id);
                      return (
                        <TableRow key={section.id}>
                          <TableCell className="font-medium">{section.code}</TableCell>
                          <TableCell>{section.course?.name ?? '--'}</TableCell>
                          <TableCell>
                            {lecturerName
                              ? lecturerName
                              : <span className="text-muted-foreground italic">Chưa phân công</span>}
                          </TableCell>
                          <TableCell>{lec?.department ?? '--'}</TableCell>
                          <TableCell>{section.room ?? '--'}</TableCell>
                          <TableCell>
                            <Badge variant={section.lecturer_id ? 'default' : 'outline'}>
                              {section.lecturer_id ? 'Đã phân công' : 'Chờ phân công'}
                            </Badge>
                          </TableCell>
                          <TableCell className="text-right">
                            <Button variant="ghost" size="icon" onClick={() => openAssignDialog(section)}>
                              {section.lecturer_id ? <Edit className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />}
                            </Button>
                          </TableCell>
                        </TableRow>
                      );
                    })
                  )}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Phân công giảng viên</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div>
              <p className="text-sm text-muted-foreground">Lớp học phần</p>
              <p className="font-medium">{selectedSection?.code} — {selectedSection?.course?.name}</p>
            </div>
            <div className="space-y-2">
              <Label>Chọn giảng viên</Label>
              <Select value={selectedLecturerId} onValueChange={setSelectedLecturerId}>
                <SelectTrigger>
                  <SelectValue placeholder="Chọn giảng viên..." />
                </SelectTrigger>
                <SelectContent>
                  {lecturers.map(lec => (
                    <SelectItem key={lec.id} value={String(lec.id)}>
                      {lec.full_name} {lec.department ? `— ${lec.department}` : ''}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Hủy</Button>
            <Button onClick={handleAssign} disabled={!selectedLecturerId || saving}>
              {saving && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              Xác nhận
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
