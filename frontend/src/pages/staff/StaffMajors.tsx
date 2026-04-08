import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Plus, Search, Edit, Trash2, BookOpen, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { staffService, Major } from '@/services';
import { toast } from 'sonner';

export default function StaffMajors() {
  const [loading, setLoading] = useState(true);
  const [majors, setMajors] = useState<Major[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editTarget, setEditTarget] = useState<Major | null>(null);
  const [form, setForm] = useState({ code: '', name: '', description: '' });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchMajors();
  }, []);

  const fetchMajors = async () => {
    try {
      const data = await staffService.getMajors();
      setMajors(data);
    } catch (error) {
      console.error('Error fetching majors:', error);
      toast.error('Không thể tải danh sách ngành học');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Bạn có chắc muốn xóa ngành học này?')) return;
    try {
      await staffService.deleteMajor(id);
      toast.success('Đã xóa ngành học');
      fetchMajors();
    } catch (error) {
      console.error('Error deleting major:', error);
      toast.error('Không thể xóa ngành học');
    }
  };

  const openCreate = () => {
    setEditTarget(null);
    setForm({ code: '', name: '', description: '' });
    setDialogOpen(true);
  };

  const openEdit = (major: Major) => {
    setEditTarget(major);
    setForm({ code: major.code, name: major.name, description: major.description || '' });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.code || !form.name) return;
    setSaving(true);
    try {
      const payload = { code: form.code, name: form.name, description: form.description || undefined };
      if (editTarget) {
        await staffService.updateMajor(editTarget.id, payload);
        toast.success('Đã cập nhật ngành học');
      } else {
        await staffService.createMajor(payload);
        toast.success('Đã thêm ngành học');
      }
      setDialogOpen(false);
      fetchMajors();
    } catch {
      toast.error('Không thể lưu ngành học');
    } finally {
      setSaving(false);
    }
  };

  const filteredMajors = majors.filter(m =>
    m.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    m.code.toLowerCase().includes(searchTerm.toLowerCase())
  );

  if (loading) {
    return (
      <AppLayout title="Quản lý ngành học">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }
  return (
    <AppLayout title="Quản lý ngành học" subtitle="Danh sách các ngành đào tạo">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Tìm kiếm ngành học..."
              className="pl-9"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4 mr-2" />
            Thêm ngành học
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Danh sách ngành học</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Mã ngành</TableHead>
                  <TableHead>Tên ngành</TableHead>
                  <TableHead>Khoa</TableHead>
                  <TableHead>Số tín chỉ</TableHead>
                  <TableHead>Trạng thái</TableHead>
                  <TableHead className="text-right">Thao tác</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredMajors.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} className="text-center text-muted-foreground py-8">
                      Không có ngành học nào
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredMajors.map((major) => (
                    <TableRow key={major.id}>
                      <TableCell className="font-medium">{major.code}</TableCell>
                      <TableCell>{major.name}</TableCell>
                      <TableCell>{major.department || 'Khoa Công nghệ thông tin'}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1">
                          <BookOpen className="h-4 w-4 text-muted-foreground" />
                          {major.total_credits ?? 0} TC
                        </div>
                      </TableCell>
                      <TableCell>{major.status ?? (major.is_active ? 'Đang mở' : 'Đã khóa')}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button variant="ghost" size="icon" onClick={() => openEdit(major)}>
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="icon" onClick={() => handleDelete(major.id)}>
                            <Trash2 className="h-4 w-4" />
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
      </div>

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editTarget ? 'Chỉnh sửa ngành học' : 'Thêm ngành học mới'}</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Mã ngành</Label>
                <Input
                  placeholder="VD: CNTT"
                  value={form.code}
                  onChange={e => setForm(f => ({ ...f, code: e.target.value }))}
                />
              </div>
              <div className="space-y-2">
                <Label>Khoa</Label>
                <Input
                  placeholder="VD: Khoa Công nghệ thông tin"
                  value={form.description}
                  onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Tên ngành</Label>
              <Input
                placeholder="VD: Công nghệ thông tin"
                value={form.name}
                onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Hủy</Button>
            <Button onClick={handleSave} disabled={!form.code || !form.name || saving}>
              {saving && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              {editTarget ? 'Cập nhật' : 'Thêm mới'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
