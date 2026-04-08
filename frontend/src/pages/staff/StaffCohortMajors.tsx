import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Plus, Search, Trash2, Link, Loader2 } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useState, useEffect } from 'react';
import { staffService, Cohort, Major } from '@/services';
import { CohortMajor } from '@/services/staff.service';
import { toast } from 'sonner';

export default function StaffCohortMajors() {
  const [loading, setLoading] = useState(true);
  const [cohortMajors, setCohortMajors] = useState<CohortMajor[]>([]);
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [majors, setMajors] = useState<Major[]>([]);
  const [filterCohortId, setFilterCohortId] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [newCohortId, setNewCohortId] = useState<string>('');
  const [newMajorId, setNewMajorId] = useState<string>('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    Promise.all([
      staffService.getCohorts(),
      staffService.getMajors(),
    ]).then(([cohortData, majorData]) => {
      setCohorts(cohortData);
      setMajors(majorData);
    }).catch(() => toast.error('Không thể tải danh mục'));

    fetchCohortMajors();
  }, []);

  const fetchCohortMajors = async () => {
    setLoading(true);
    try {
      const data = await staffService.getCohortMajors();
      setCohortMajors(data);
    } catch {
      toast.error('Không thể tải danh sách khóa-ngành');
    } finally {
      setLoading(false);
    }
  };

  const getCohortName = (id: number) => cohorts.find(c => c.id === id)?.name ?? `#${id}`;
  const getCohortCode = (id: number) => cohorts.find(c => c.id === id)?.code ?? `#${id}`;
  const getMajorName = (id: number) => majors.find(m => m.id === id)?.name ?? `#${id}`;

  const handleCreate = async () => {
    if (!newCohortId || !newMajorId) return;
    setSaving(true);
    try {
      await staffService.createCohortMajor({ cohort_id: Number(newCohortId), major_id: Number(newMajorId) });
      toast.success('Đã thêm liên kết khóa-ngành');
      setDialogOpen(false);
      setNewCohortId('');
      setNewMajorId('');
      fetchCohortMajors();
    } catch {
      toast.error('Không thể thêm liên kết');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Bạn có chắc muốn xóa liên kết này?')) return;
    try {
      await staffService.deleteCohortMajor(id);
      toast.success('Đã xóa liên kết');
      fetchCohortMajors();
    } catch {
      toast.error('Không thể xóa liên kết');
    }
  };

  const filtered = cohortMajors.filter(cm => {
    const cohortCode = getCohortCode(cm.cohort_id);
    const majorName = getMajorName(cm.major_id);
    const matchSearch = cohortCode.toLowerCase().includes(searchTerm.toLowerCase()) ||
      majorName.toLowerCase().includes(searchTerm.toLowerCase());
    const matchCohort = filterCohortId === 'all' || cm.cohort_id === Number(filterCohortId);
    return matchSearch && matchCohort;
  });

  if (loading && cohortMajors.length === 0) {
    return (
      <AppLayout title="Khóa - Ngành">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Khóa - Ngành" subtitle="Quản lý liên kết khóa học và ngành đào tạo">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="flex gap-4 flex-1 flex-wrap">
            <Select value={filterCohortId} onValueChange={setFilterCohortId}>
              <SelectTrigger className="w-44">
                <SelectValue placeholder="Chọn khóa" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Tất cả</SelectItem>
                {cohorts.map(c => (
                  <SelectItem key={c.id} value={String(c.id)}>{c.code} — {c.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Tìm kiếm..."
                className="pl-9"
                value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
              />
            </div>
          </div>
          <Button onClick={() => setDialogOpen(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Thêm liên kết
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Link className="h-5 w-5" />
              Danh sách khóa - ngành ({filtered.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin" /></div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Mã khóa</TableHead>
                    <TableHead>Tên khóa</TableHead>
                    <TableHead>Ngành</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filtered.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={4} className="text-center text-muted-foreground py-8">
                        Không có dữ liệu
                      </TableCell>
                    </TableRow>
                  ) : (
                    filtered.map(cm => (
                      <TableRow key={cm.id}>
                        <TableCell className="font-medium">{getCohortCode(cm.cohort_id)}</TableCell>
                        <TableCell>{getCohortName(cm.cohort_id)}</TableCell>
                        <TableCell>{getMajorName(cm.major_id)}</TableCell>
                        <TableCell className="text-right">
                          <Button variant="ghost" size="icon" onClick={() => handleDelete(cm.id)}>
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
            <DialogTitle>Thêm liên kết Khóa - Ngành</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label>Khóa học</Label>
              <Select value={newCohortId} onValueChange={setNewCohortId}>
                <SelectTrigger>
                  <SelectValue placeholder="Chọn khóa..." />
                </SelectTrigger>
                <SelectContent>
                  {cohorts.map(c => (
                    <SelectItem key={c.id} value={String(c.id)}>{c.code} — {c.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Ngành đào tạo</Label>
              <Select value={newMajorId} onValueChange={setNewMajorId}>
                <SelectTrigger>
                  <SelectValue placeholder="Chọn ngành..." />
                </SelectTrigger>
                <SelectContent>
                  {majors.map(m => (
                    <SelectItem key={m.id} value={String(m.id)}>{m.code} — {m.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Hủy</Button>
            <Button onClick={handleCreate} disabled={!newCohortId || !newMajorId || saving}>
              {saving && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              Thêm liên kết
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
