import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Plus, Search, Edit, Trash2, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { staffService, Cohort } from '@/services';
import { toast } from 'sonner';

export default function StaffCohorts() {
  const [loading, setLoading] = useState(true);
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editTarget, setEditTarget] = useState<Cohort | null>(null);
  const [form, setForm] = useState({ code: '', name: '', start_year: '', total_credits: '' });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchCohorts();
  }, []);

  const fetchCohorts = async () => {
    try {
      const data = await staffService.getCohorts();
      setCohorts(data);
    } catch (error) {
      console.error('Error fetching cohorts:', error);
      toast.error('Không thể tải danh sách khóa học');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Bạn có chắc muốn xóa khóa học này?')) return;
    try {
      await staffService.deleteCohort(id);
      toast.success('Đã xóa khóa học');
      fetchCohorts();
    } catch (error) {
      console.error('Error deleting cohort:', error);
      toast.error('Không thể xóa khóa học');
    }
  };

  const openCreate = () => {
    setEditTarget(null);
    setForm({ code: '', name: '', start_year: '', total_credits: '' });
    setDialogOpen(true);
  };

  const openEdit = (cohort: Cohort) => {
    setEditTarget(cohort);
    setForm({
      code: cohort.code,
      name: cohort.name,
      start_year: String(cohort.start_year),
      total_credits: String(cohort.total_credits),
    });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.code || !form.name || !form.start_year || !form.total_credits) return;
    setSaving(true);
    try {
      const payload = {
        code: form.code,
        name: form.name,
        start_year: Number(form.start_year),
        total_credits: Number(form.total_credits),
      };
      if (editTarget) {
        await staffService.updateCohort(editTarget.id, payload);
        toast.success('Đã cập nhật khóa học');
      } else {
        await staffService.createCohort(payload);
        toast.success('Đã thêm khóa học');
      }
      setDialogOpen(false);
      fetchCohorts();
    } catch {
      toast.error('Không thể lưu khóa học');
    } finally {
      setSaving(false);
    }
  };

  const filteredCohorts = cohorts.filter(c =>
    c.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    c.code.toLowerCase().includes(searchTerm.toLowerCase())
  );

  if (loading) {
    return (
      <AppLayout title="Quản lý khóa học">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }
  return (
    <AppLayout title="Quản lý khóa học" subtitle="Danh sách các khóa học trong trường">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Tìm kiếm khóa học..."
              className="pl-9"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4 mr-2" />
            Thêm khóa học
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Danh sách khóa học</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Mã khóa</TableHead>
                  <TableHead>Tên khóa</TableHead>
                  <TableHead>Năm bắt đầu</TableHead>
                  <TableHead>Năm kết thúc</TableHead>
                  <TableHead>Số SV</TableHead>
                  <TableHead>Trạng thái</TableHead>
                  <TableHead className="text-right">Thao tác</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredCohorts.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={7} className="text-center text-muted-foreground py-8">
                      Không có khóa học nào
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredCohorts.map((cohort) => (
                    <TableRow key={cohort.id}>
                      <TableCell className="font-medium">{cohort.code}</TableCell>
                      <TableCell>{cohort.name}</TableCell>
                      <TableCell>{cohort.start_year}</TableCell>
                      <TableCell>{cohort.end_year ?? (cohort.start_year + 4)}</TableCell>
                      <TableCell>{cohort.student_count ?? 0}</TableCell>
                      <TableCell>{cohort.status ?? (cohort.is_active ? 'Đang hoạt động' : 'Ngừng hoạt động')}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button variant="ghost" size="icon" onClick={() => openEdit(cohort)}>
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="icon" onClick={() => handleDelete(cohort.id)}>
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
            <DialogTitle>{editTarget ? 'Chỉnh sửa khóa học' : 'Thêm khóa học mới'}</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Mã khóa</Label>
                <Input
                  placeholder="VD: K2024"
                  value={form.code}
                  onChange={e => setForm(f => ({ ...f, code: e.target.value }))}
                />
              </div>
              <div className="space-y-2">
                <Label>Tên khóa</Label>
                <Input
                  placeholder="VD: Khóa 2024"
                  value={form.name}
                  onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Năm bắt đầu</Label>
                <Input
                  type="number"
                  placeholder="VD: 2024"
                  value={form.start_year}
                  onChange={e => setForm(f => ({ ...f, start_year: e.target.value }))}
                />
              </div>
              <div className="space-y-2">
                <Label>Tổng tín chỉ CTĐT</Label>
                <Input
                  type="number"
                  placeholder="VD: 141"
                  value={form.total_credits}
                  onChange={e => setForm(f => ({ ...f, total_credits: e.target.value }))}
                />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Hủy</Button>
            <Button onClick={handleSave} disabled={!form.code || !form.name || !form.start_year || !form.total_credits || saving}>
              {saving && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              {editTarget ? 'Cập nhật' : 'Thêm mới'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
