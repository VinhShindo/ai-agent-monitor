import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Plus, Search, Trash2, ArrowRight, GitBranch, Loader2 } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useState, useEffect } from 'react';
import { staffService, Course } from '@/services';
import { CoursePrerequisite } from '@/services/staff.service';
import { toast } from 'sonner';

export default function StaffCoursePrerequisites() {
  const [loading, setLoading] = useState(true);
  const [prerequisites, setPrerequisites] = useState<CoursePrerequisite[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [newCourseId, setNewCourseId] = useState<string>('');
  const [newPrereqId, setNewPrereqId] = useState<string>('');
  const [newPrereqType, setNewPrereqType] = useState<string>('required');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    staffService.getCourses().then(setCourses).catch(() => toast.error('Không thể tải danh sách môn học'));
    fetchPrerequisites();
  }, []);

  const fetchPrerequisites = async () => {
    setLoading(true);
    try {
      const data = await staffService.getCoursePrerequisites();
      setPrerequisites(data);
    } catch {
      toast.error('Không thể tải danh sách điều kiện tiên quyết');
    } finally {
      setLoading(false);
    }
  };

  const getCourseName = (id: number) => {
    const c = courses.find(c => c.id === id);
    return c ? `${c.code} — ${c.name}` : `#${id}`;
  };

  const handleCreate = async () => {
    if (!newCourseId || !newPrereqId) return;
    if (newCourseId === newPrereqId) {
      toast.error('Môn học và môn tiên quyết không được trùng nhau');
      return;
    }
    setSaving(true);
    try {
      await staffService.createCoursePrerequisite({
        course_id: Number(newCourseId),
        prerequisite_id: Number(newPrereqId),
        prerequisite_type: newPrereqType,
      });
      toast.success('Đã thêm điều kiện tiên quyết');
      setDialogOpen(false);
      setNewCourseId('');
      setNewPrereqId('');
      setNewPrereqType('required');
      fetchPrerequisites();
    } catch {
      toast.error('Không thể thêm điều kiện tiên quyết');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Bạn có chắc muốn xóa điều kiện này?')) return;
    try {
      await staffService.deleteCoursePrerequisite(id);
      toast.success('Đã xóa điều kiện tiên quyết');
      fetchPrerequisites();
    } catch {
      toast.error('Không thể xóa điều kiện');
    }
  };

  const filtered = prerequisites.filter(p => {
    const courseName = getCourseName(p.course_id);
    const prereqName = getCourseName(p.prerequisite_id);
    return courseName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      prereqName.toLowerCase().includes(searchTerm.toLowerCase());
  });

  if (loading && prerequisites.length === 0) {
    return (
      <AppLayout title="Môn tiên quyết">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Môn tiên quyết" subtitle="Quản lý điều kiện tiên quyết các môn học">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Tìm kiếm môn học..."
              className="pl-9"
              value={searchTerm}
              onChange={e => setSearchTerm(e.target.value)}
            />
          </div>
          <Button onClick={() => setDialogOpen(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Thêm điều kiện
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <GitBranch className="h-5 w-5" />
              Danh sách điều kiện tiên quyết ({filtered.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin" /></div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Môn tiên quyết</TableHead>
                    <TableHead></TableHead>
                    <TableHead>Môn học</TableHead>
                    <TableHead>Loại điều kiện</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filtered.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={5} className="text-center text-muted-foreground py-8">
                        Không có dữ liệu
                      </TableCell>
                    </TableRow>
                  ) : (
                    filtered.map(p => (
                      <TableRow key={p.id}>
                        <TableCell className="font-medium">{getCourseName(p.prerequisite_id)}</TableCell>
                        <TableCell>
                          <ArrowRight className="h-4 w-4 text-muted-foreground" />
                        </TableCell>
                        <TableCell>{getCourseName(p.course_id)}</TableCell>
                        <TableCell>
                          <Badge variant={p.prerequisite_type === 'required' ? 'default' : 'outline'}>
                            {p.prerequisite_type === 'required' ? 'Bắt buộc' : 'Song hành'}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-right">
                          <Button variant="ghost" size="icon" onClick={() => handleDelete(p.id)}>
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))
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
            <DialogTitle>Thêm điều kiện tiên quyết</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label>Môn tiên quyết (phải học trước)</Label>
              <Select value={newPrereqId} onValueChange={setNewPrereqId}>
                <SelectTrigger>
                  <SelectValue placeholder="Chọn môn tiên quyết..." />
                </SelectTrigger>
                <SelectContent>
                  {courses.map(c => (
                    <SelectItem key={c.id} value={String(c.id)}>{c.code} — {c.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Môn học (cần điều kiện)</Label>
              <Select value={newCourseId} onValueChange={setNewCourseId}>
                <SelectTrigger>
                  <SelectValue placeholder="Chọn môn học..." />
                </SelectTrigger>
                <SelectContent>
                  {courses.map(c => (
                    <SelectItem key={c.id} value={String(c.id)}>{c.code} — {c.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Loại điều kiện</Label>
              <Select value={newPrereqType} onValueChange={setNewPrereqType}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="required">Bắt buộc (học trước)</SelectItem>
                  <SelectItem value="concurrent">Song hành (học cùng)</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Hủy</Button>
            <Button onClick={handleCreate} disabled={!newCourseId || !newPrereqId || saving}>
              {saving && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              Thêm điều kiện
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
