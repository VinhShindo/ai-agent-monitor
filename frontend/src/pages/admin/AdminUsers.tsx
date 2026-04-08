import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Users, Search, Plus, Edit, Trash2, Loader2, CheckCircle, XCircle } from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import { adminService } from '@/services';
import type { UserResponse, RoleResponse } from '@/services/admin.service';

const PAGE_SIZE = 50;

export default function AdminUsers() {
  const [users, setUsers] = useState<UserResponse[]>([]);
  const [roles, setRoles] = useState<RoleResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);

  const [createOpen, setCreateOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newUser, setNewUser] = useState({ email: '', full_name: '', phone: '', password: '', role_id: '' });

  const [editOpen, setEditOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editUser, setEditUser] = useState<UserResponse | null>(null);
  const [editForm, setEditForm] = useState({ full_name: '', phone: '', role_id: '', is_active: true });

  const fetchData = useCallback(async (nextOffset: number = offset, nextSearch: string = debouncedSearch) => {
    setLoading(true);
    try {
      const [usersData, rolesData] = await Promise.all([
        adminService.getUsers({
          limit: PAGE_SIZE,
          offset: nextOffset,
          q: nextSearch || undefined,
        }),
        adminService.getRoles(),
      ]);
      setUsers(usersData.items);
      setTotal(usersData.total);
      setOffset(usersData.offset);
      setRoles(rolesData);
    } catch {
      toast.error('Không thể tải dữ liệu người dùng');
    } finally {
      setLoading(false);
    }
  }, [offset, debouncedSearch]);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search.trim());
      setOffset(0);
    }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    fetchData(offset, debouncedSearch);
  }, [fetchData, offset, debouncedSearch]);

  const handleCreate = async () => {
    if (!newUser.email || !newUser.full_name || !newUser.password || !newUser.role_id) {
      toast.error('Vui lòng điền đầy đủ thông tin bắt buộc');
      return;
    }
    setCreating(true);
    try {
      await adminService.createUser({
        email: newUser.email,
        full_name: newUser.full_name,
        phone: newUser.phone || undefined,
        password: newUser.password,
        role_id: Number(newUser.role_id),
      });
      toast.success('Đã tạo người dùng thành công');
      setCreateOpen(false);
      setNewUser({ email: '', full_name: '', phone: '', password: '', role_id: '' });
      fetchData(0, debouncedSearch);
    } catch {
      toast.error('Tạo người dùng thất bại');
    } finally {
      setCreating(false);
    }
  };

  const handleEdit = (user: UserResponse) => {
    setEditUser(user);
    setEditForm({
      full_name: user.full_name,
      phone: user.phone ?? '',
      role_id: String(user.role_id),
      is_active: user.is_active,
    });
    setEditOpen(true);
  };

  const handleUpdate = async () => {
    if (!editUser) return;
    setEditing(true);
    try {
      await adminService.updateUser(editUser.id, {
        full_name: editForm.full_name,
        phone: editForm.phone || undefined,
        role_id: Number(editForm.role_id),
        is_active: editForm.is_active,
      });
      toast.success('Đã cập nhật người dùng');
      setEditOpen(false);
      fetchData(offset, debouncedSearch);
    } catch {
      toast.error('Cập nhật thất bại');
    } finally {
      setEditing(false);
    }
  };

  const handleDelete = async (user: UserResponse) => {
    if (!confirm(`Xóa người dùng ${user.full_name}?`)) return;
    try {
      await adminService.deleteUser(user.id);
      toast.success('Đã xóa người dùng');
      fetchData(offset, debouncedSearch);
    } catch {
      toast.error('Xóa thất bại');
    }
  };

  const currentPage = Math.floor(offset / PAGE_SIZE) + 1;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const canPrev = offset > 0;
  const canNext = offset + PAGE_SIZE < total;

  return (
    <AppLayout title="Quản lý người dùng" subtitle="Danh sách và phân quyền người dùng trong hệ thống">
      <div className="space-y-6">
        <div className="flex items-center gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input className="pl-9" placeholder="Tìm kiếm tên, email..." value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <Dialog open={createOpen} onOpenChange={setCreateOpen}>
            <DialogTrigger asChild>
              <Button><Plus className="mr-2 h-4 w-4" />Thêm người dùng</Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader><DialogTitle>Thêm người dùng mới</DialogTitle></DialogHeader>
              <div className="space-y-3 py-2">
                <Input placeholder="Họ và tên *" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} />
                <Input placeholder="Email *" type="email" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} />
                <Input placeholder="Số điện thoại" value={newUser.phone} onChange={(e) => setNewUser({ ...newUser, phone: e.target.value })} />
                <Input placeholder="Mật khẩu *" type="password" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} />
                <Select value={newUser.role_id} onValueChange={(v) => setNewUser({ ...newUser, role_id: v })}>
                  <SelectTrigger><SelectValue placeholder="Vai trò *" /></SelectTrigger>
                  <SelectContent>
                    {roles.map((r) => <SelectItem key={r.id} value={String(r.id)}>{r.name}</SelectItem>)}
                  </SelectContent>
                </Select>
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
              <Users className="h-5 w-5 text-primary" />
              Người dùng ({total})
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
                    <TableHead>Họ tên</TableHead>
                    <TableHead>Email</TableHead>
                    <TableHead>Vai trò</TableHead>
                    <TableHead>Trạng thái</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {users.map((user) => (
                    <TableRow key={user.id}>
                      <TableCell className="font-medium">{user.full_name}</TableCell>
                      <TableCell className="text-muted-foreground">{user.email}</TableCell>
                      <TableCell>
                        <Badge variant="outline">{user.role?.name ?? `Role ${user.role_id}`}</Badge>
                      </TableCell>
                      <TableCell>
                        {user.is_active ? (
                          <span className="flex items-center gap-1 text-green-600 text-sm"><CheckCircle className="h-4 w-4" />Hoạt động</span>
                        ) : (
                          <span className="flex items-center gap-1 text-muted-foreground text-sm"><XCircle className="h-4 w-4" />Vô hiệu</span>
                        )}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <Button size="sm" variant="ghost" onClick={() => handleEdit(user)}>
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button size="sm" variant="ghost" className="text-destructive" onClick={() => handleDelete(user)}>
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                  {users.length === 0 && (
                    <TableRow><TableCell colSpan={5} className="text-center text-muted-foreground">Không tìm thấy người dùng</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            )}
            <div className="mt-4 flex items-center justify-between">
              <p className="text-sm text-muted-foreground">Trang {currentPage}/{totalPages}</p>
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={!canPrev || loading}
                  onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                >
                  Trước
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={!canNext || loading}
                  onClick={() => setOffset(offset + PAGE_SIZE)}
                >
                  Sau
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        <Dialog open={editOpen} onOpenChange={setEditOpen}>
          <DialogContent>
            <DialogHeader><DialogTitle>Chỉnh sửa: {editUser?.full_name}</DialogTitle></DialogHeader>
            <div className="space-y-3 py-2">
              <Input placeholder="Họ và tên" value={editForm.full_name} onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })} />
              <Input placeholder="Số điện thoại" value={editForm.phone} onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })} />
              <Select value={editForm.role_id} onValueChange={(v) => setEditForm({ ...editForm, role_id: v })}>
                <SelectTrigger><SelectValue placeholder="Vai trò" /></SelectTrigger>
                <SelectContent>
                  {roles.map((r) => <SelectItem key={r.id} value={String(r.id)}>{r.name}</SelectItem>)}
                </SelectContent>
              </Select>
              <div className="flex items-center gap-2 pt-1">
                <input type="checkbox" id="is_active" checked={editForm.is_active} onChange={(e) => setEditForm({ ...editForm, is_active: e.target.checked })} />
                <label htmlFor="is_active" className="text-sm">Hoạt động</label>
              </div>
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
