import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Plus, Search, Edit, Eye, Users, Layers, Loader2 } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { useState, useEffect } from 'react';
import { staffService } from '@/services';
import type { CourseSection as StaffCourseSection, Term } from '@/services/staff.service';
import { toast } from 'sonner';

interface EditSectionForm {
  max_students: string;
  room: string;
  day_of_week: string;
  start_period: string;
  end_period: string;
  shift: string;
  status: string;
}

const defaultEditForm: EditSectionForm = {
  max_students: '50',
  room: '',
  day_of_week: 'none',
  start_period: '',
  end_period: '',
  shift: '',
  status: 'open',
};

export default function StaffCourseSections() {
  const [loading, setLoading] = useState(true);
  const [sections, setSections] = useState<StaffCourseSection[]>([]);
  const [terms, setTerms] = useState<Term[]>([]);
  const [selectedTerm, setSelectedTerm] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [editingSection, setEditingSection] = useState<StaffCourseSection | null>(null);
  const [savingEdit, setSavingEdit] = useState(false);
  const [editForm, setEditForm] = useState<EditSectionForm>(defaultEditForm);

  useEffect(() => {
    fetchTerms();
  }, [retryToken]);

  useEffect(() => {
    fetchSections();
  }, [selectedTerm]);

  const fetchTerms = async () => {
    try {
      const data = await staffService.getTerms();
      setError(null);
      setTerms(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể tải danh sách học kỳ';
      console.error('Error fetching terms:', err);
      setError(message);
      setTerms([]);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const fetchSections = async () => {
    try {
      setError(null);
      const termId = selectedTerm !== 'all' ? parseInt(selectedTerm) : undefined;
      const data = await staffService.getCourseSections(termId);
      setSections(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp học phần';
      console.error('Error fetching sections:', err);
      setError(message);
      setSections([]);
      toast.error(message);
    }
  };

  const filteredSections = sections.filter(s =>
    s.code.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (s.course?.name?.toLowerCase() ?? '').includes(searchTerm.toLowerCase())
  );

  const openEditDialog = (section: StaffCourseSection) => {
    setEditingSection(section);
    setEditForm({
      max_students: String(section.max_students ?? 50),
      room: section.room ?? '',
      day_of_week: section.day_of_week === null || section.day_of_week === undefined ? 'none' : String(section.day_of_week),
      start_period: section.start_period === null || section.start_period === undefined ? '' : String(section.start_period),
      end_period: section.end_period === null || section.end_period === undefined ? '' : String(section.end_period),
      shift: section.shift ?? '',
      status: section.status || 'open',
    });
    setIsEditOpen(true);
  };

  const closeEditDialog = () => {
    setIsEditOpen(false);
    setEditingSection(null);
    setEditForm(defaultEditForm);
  };

  const parseOptionalNumber = (value: string): number | null => {
    if (!value.trim()) return null;
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  };

  const handleSaveEdit = async () => {
    if (!editingSection) return;

    const maxStudents = Number(editForm.max_students);
    if (!Number.isFinite(maxStudents) || maxStudents <= 0) {
      toast.error('Sĩ số tối đa phải là số lớn hơn 0');
      return;
    }

    if (maxStudents < (editingSection.current_students || 0)) {
      toast.error('Sĩ số tối đa không được nhỏ hơn số sinh viên hiện tại');
      return;
    }

    const startPeriod = parseOptionalNumber(editForm.start_period);
    const endPeriod = parseOptionalNumber(editForm.end_period);

    if ((startPeriod === null) !== (endPeriod === null)) {
      toast.error('Vui lòng nhập đủ cả tiết bắt đầu và tiết kết thúc');
      return;
    }

    if (startPeriod !== null && endPeriod !== null && startPeriod > endPeriod) {
      toast.error('Tiết bắt đầu phải nhỏ hơn hoặc bằng tiết kết thúc');
      return;
    }

    if (editForm.day_of_week === 'none' && (startPeriod !== null || endPeriod !== null)) {
      toast.error('Vui lòng chọn thứ nếu bạn đã nhập tiết học');
      return;
    }

    setSavingEdit(true);
    try {
      await staffService.updateCourseSection(editingSection.id, {
        max_students: maxStudents,
        room: editForm.room.trim() || null,
        day_of_week: editForm.day_of_week === 'none' ? null : Number(editForm.day_of_week),
        start_period: startPeriod,
        end_period: endPeriod,
        shift: editForm.shift.trim() || null,
        status: editForm.status,
      });

      toast.success('Đã cập nhật lớp học phần');
      closeEditDialog();
      await fetchSections();
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể cập nhật lớp học phần';
      toast.error(message);
    } finally {
      setSavingEdit(false);
    }
  };

  if (loading) {
    return (
      <AppLayout title="Lớp học phần">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }
  return (
    <AppLayout title="Lớp học phần" subtitle="Quản lý các lớp học phần theo học kỳ">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="flex gap-4 flex-1">
            <Select value={selectedTerm} onValueChange={setSelectedTerm}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="Học kỳ" />
              </SelectTrigger>
              <SelectContent>
                  <SelectItem value="all">Tất cả học kỳ</SelectItem>
                {terms.map(term => (
                  <SelectItem key={term.id} value={String(term.id)}>{term.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Tìm kiếm lớp HP..."
                className="pl-9"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
          </div>
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Mở lớp HP
          </Button>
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
              <Layers className="h-5 w-5" />
              Danh sách lớp học phần
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Mã LHP</TableHead>
                  <TableHead>Môn học</TableHead>
                  <TableHead>Giảng viên</TableHead>
                  <TableHead>Lịch học</TableHead>
                  <TableHead>Phòng</TableHead>
                  <TableHead>Sĩ số</TableHead>
                  <TableHead>Trạng thái</TableHead>
                  <TableHead className="text-right">Thao tác</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredSections.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={8} className="text-center text-muted-foreground py-8">
                      {selectedTerm === 'all'
                        ? 'Hiện chưa có lớp học phần nào trong hệ thống'
                        : 'Học kỳ này chưa có lớp học phần. Bạn có thể đổi bộ lọc sang Tất cả học kỳ'}
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredSections.map((section) => (
                    <TableRow key={section.id}>
                      <TableCell className="font-medium">{section.code}</TableCell>
                      <TableCell>{section.course?.name || '—'}</TableCell>
                      <TableCell>{section.lecturer_name || 'Chưa phân công'}</TableCell>
                      <TableCell>{section.schedule || 'Chưa cấu hình lịch'}</TableCell>
                      <TableCell>{section.room || 'Chưa gán phòng'}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1">
                          <Users className="h-4 w-4 text-muted-foreground" />
                          {section.current_students}/{section.max_students}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant={section.status === 'open' ? 'default' : section.status === 'closed' ? 'secondary' : 'destructive'}>
                          {section.status === 'open' ? 'Đang mở' : section.status === 'closed' ? 'Đã đóng' : (section.status || 'Không rõ')}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button variant="ghost" size="icon">
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="icon" onClick={() => openEditDialog(section)}>
                            <Edit className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Dialog open={isEditOpen} onOpenChange={(open) => !open && closeEditDialog()}>
          <DialogContent className="sm:max-w-xl">
            <DialogHeader>
              <DialogTitle>Chỉnh sửa lớp học phần</DialogTitle>
              <DialogDescription>
                {editingSection ? `Lớp ${editingSection.code} - ${editingSection.course?.name || 'Chưa có tên môn'}` : 'Cập nhật thông tin lớp học phần'}
              </DialogDescription>
            </DialogHeader>

            <div className="grid gap-4 py-2">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                <div className="space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Sĩ số tối đa</p>
                  <Input
                    type="number"
                    min={1}
                    value={editForm.max_students}
                    onChange={(e) => setEditForm((prev) => ({ ...prev, max_students: e.target.value }))}
                  />
                </div>
                <div className="space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Phòng học</p>
                  <Input
                    value={editForm.room}
                    placeholder="Ví dụ: A2-304"
                    onChange={(e) => setEditForm((prev) => ({ ...prev, room: e.target.value }))}
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                <div className="space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Thứ</p>
                  <Select value={editForm.day_of_week} onValueChange={(value) => setEditForm((prev) => ({ ...prev, day_of_week: value }))}>
                    <SelectTrigger>
                      <SelectValue placeholder="Chọn thứ" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="none">Chưa cấu hình</SelectItem>
                      <SelectItem value="0">Thứ 2</SelectItem>
                      <SelectItem value="1">Thứ 3</SelectItem>
                      <SelectItem value="2">Thứ 4</SelectItem>
                      <SelectItem value="3">Thứ 5</SelectItem>
                      <SelectItem value="4">Thứ 6</SelectItem>
                      <SelectItem value="5">Thứ 7</SelectItem>
                      <SelectItem value="6">Chủ nhật</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Tiết bắt đầu</p>
                  <Input
                    type="number"
                    min={1}
                    value={editForm.start_period}
                    onChange={(e) => setEditForm((prev) => ({ ...prev, start_period: e.target.value }))}
                  />
                </div>

                <div className="space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Tiết kết thúc</p>
                  <Input
                    type="number"
                    min={1}
                    value={editForm.end_period}
                    onChange={(e) => setEditForm((prev) => ({ ...prev, end_period: e.target.value }))}
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                <div className="space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Ca học</p>
                  <Input
                    value={editForm.shift}
                    placeholder="Ví dụ: Sáng/Chiều/Tối"
                    onChange={(e) => setEditForm((prev) => ({ ...prev, shift: e.target.value }))}
                  />
                </div>
                <div className="space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Trạng thái</p>
                  <Select value={editForm.status} onValueChange={(value) => setEditForm((prev) => ({ ...prev, status: value }))}>
                    <SelectTrigger>
                      <SelectValue placeholder="Chọn trạng thái" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="open">Đang mở</SelectItem>
                      <SelectItem value="closed">Đã đóng</SelectItem>
                      <SelectItem value="cancelled">Đã hủy</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>

            <DialogFooter>
              <Button variant="outline" onClick={closeEditDialog} disabled={savingEdit}>Hủy</Button>
              <Button onClick={handleSaveEdit} disabled={savingEdit}>
                {savingEdit && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Lưu thay đổi
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </AppLayout>
  );
}
