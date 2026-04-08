import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from '@/components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Shield, Plus, Edit, Trash2, Loader2 } from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import { adminService } from '@/services';
import type { RoleResponse } from '@/services/admin.service';

export default function AdminRoles() {
  const [roles, setRoles] = useState<RoleResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newRole, setNewRole] = useState({ name: '', description: '' });
  const [editRole, setEditRole] = useState<RoleResponse | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({ name: '', description: '' });

  const fetchRoles = useCallback(async () => {
    setLoading(true);
    try {
      setRoles(await adminService.getRoles());
    } catch {
      toast.error('Không thể tải danh sách vai trò');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchRoles(); }, [fetchRoles]);

  const handleCreate = async () => {
    if (!newRole.name) { toast.error('Vui lòng nhập tên vai trò'); return; }
    setCreating(true);
    try {
      await adminService.createRole({ name: newRole.name, description: newRole.description || undefined });
      toast.success('Đã tạo vai trò');
      setCreateOpen(false);
      setNewRole({ name: '', description: '' });
      fetchRoles();
    } catch { toast.error('Tạo vai trò thất bại'); }
    finally { setCreating(false); }
  };

  const handleEdit = (role: RoleResponse) => {
    setEditRole(role);
    setEditForm({ name: role.name, description: role.description ?? '' });
    setEditOpen(true);
  };

  const handleUpdate = async () => {
    if (!editRole) return;
    setEditing(true);
    try {
      await adminService.updateRole(editRole.id, { name: editForm.name, description: editForm.description || undefined });
      toast.success('Đã cập nhật vai trò');
      setEditOpen(false);
      fetchRoles();
    } catch { toast.error('Cập nhật thất bại'); }
    finally { setEditing(false); }
  };

  const handleDelete = async (role: RoleResponse) => {
    if (!confirm(`Xóa vai trò "${role.name}"?`)) return;
    try {
      await adminService.deleteRole(role.id);
      toast.success('Đã xóa vai trò');
      fetchRoles();
    } catch { toast.error('Xóa thất bại'); }
  };

  return (
    <AppLayout title="Quản lý vai trò" subtitle="Định nghĩa các vai trò và quyền trong hệ thống">
      <div className="space-y-6">
        <div className="flex justify-end">
          <Dialog open={createOpen} onOpenChange={setCreateOpen}>
            <DialogTrigger asChild>
              <Button><Plus className="mr-2 h-4 w-4" />Thêm vai trò</Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader><DialogTitle>Thêm vai trò mới</DialogTitle></DialogHeader>
              <div className="space-y-3 py-2">
                <Input placeholder="Tên vai trò *" value={newRole.name} onChange={(e) => setNewRole({ ...newRole, name: e.target.value })} />
                <Input placeholder="Mô tả" value={newRole.description} onChange={(e) => setNewRole({ ...newRole, description: e.target.value })} />
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setCreateOpen(false)}>Hủy</Button>
                <Button onClick={handleCreate} disabled={creating}>
                  {creating && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Tạo
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-5 w-5 text-primary" />
              Vai trò ({roles.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-12 text-muted-foreground">
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />Đang tải...
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Tên vai trò</TableHead>
                    <TableHead>Mô tả</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {roles.map((role) => (
                    <TableRow key={role.id}>
                      <TableCell className="font-medium">{role.name}</TableCell>
                      <TableCell className="text-muted-foreground">{role.description ?? '—'}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <Button size="sm" variant="ghost" onClick={() => handleEdit(role)}>
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button size="sm" variant="ghost" className="text-destructive" onClick={() => handleDelete(role)}>
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                  {roles.length === 0 && (
                    <TableRow><TableCell colSpan={3} className="text-center text-muted-foreground">Chưa có vai trò</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Dialog open={editOpen} onOpenChange={setEditOpen}>
          <DialogContent>
            <DialogHeader><DialogTitle>Chỉnh sửa vai trò</DialogTitle></DialogHeader>
            <div className="space-y-3 py-2">
              <Input placeholder="Tên vai trò" value={editForm.name} onChange={(e) => setEditForm({ ...editForm, name: e.target.value })} />
              <Input placeholder="Mô tả" value={editForm.description} onChange={(e) => setEditForm({ ...editForm, description: e.target.value })} />
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setEditOpen(false)}>Hủy</Button>
              <Button onClick={handleUpdate} disabled={editing}>
                {editing && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Lưu
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </AppLayout>
  );
}
