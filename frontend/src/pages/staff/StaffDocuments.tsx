import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { FileText, Search, Upload, Trash2, Loader2, RefreshCw } from 'lucide-react';
import { useState, useEffect, useRef } from 'react';
import { toast } from 'sonner';
import { documentService, type Document as DocumentType } from '@/services/document.service';

const CATEGORIES = ['Quy chế', 'Hướng dẫn', 'Biểu mẫu', 'Thông báo', 'Kế hoạch', 'Quy định', 'Khác'];

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function StaffDocuments() {
  const [documents, setDocuments] = useState<DocumentType[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [uploadOpen, setUploadOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [uploadForm, setUploadForm] = useState({
    title: '',
    category: 'Thông báo',
    file: null as File | null,
  });

  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const data = await documentService.getStaffDocuments(
        categoryFilter !== 'all' ? { category: categoryFilter } : undefined,
      );
      setDocuments(data);
    } catch {
      toast.error('Không thể tải danh sách tài liệu');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchDocuments(); }, [categoryFilter]);

  const handleUpload = async () => {
    if (!uploadForm.title || !uploadForm.file) {
      toast.error('Vui lòng nhập tiêu đề và chọn file');
      return;
    }
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('title', uploadForm.title);
      formData.append('category', uploadForm.category);
      formData.append('file', uploadForm.file);
      await documentService.uploadStaffDocument(formData);
      toast.success('Đã tải lên tài liệu thành công');
      setUploadOpen(false);
      setUploadForm({ title: '', category: 'Thông báo', file: null });
      fetchDocuments();
    } catch {
      toast.error('Tải lên thất bại');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (doc: DocumentType) => {
    if (!confirm(`Xóa tài liệu "${doc.title}"?`)) return;
    try {
      await documentService.deleteStaffDocument(doc.id);
      toast.success('Đã xóa tài liệu');
      fetchDocuments();
    } catch {
      toast.error('Xóa thất bại');
    }
  };

  const filtered = documents.filter(
    (d) =>
      d.title.toLowerCase().includes(search.toLowerCase()) ||
      d.category.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <AppLayout title="Tài liệu" subtitle="Quản lý tài liệu và văn bản của phòng ban">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input className="pl-9" placeholder="Tìm kiếm tài liệu..." value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <Select value={categoryFilter} onValueChange={setCategoryFilter}>
            <SelectTrigger className="w-44"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Tất cả danh mục</SelectItem>
              {CATEGORIES.map((c) => <SelectItem key={c} value={c}>{c}</SelectItem>)}
            </SelectContent>
          </Select>
          <Button size="sm" variant="outline" onClick={fetchDocuments} disabled={loading}>
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          </Button>
          <Dialog open={uploadOpen} onOpenChange={setUploadOpen}>
            <DialogTrigger asChild>
              <Button><Upload className="mr-2 h-4 w-4" />Tải lên</Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader><DialogTitle>Tải lên tài liệu mới</DialogTitle></DialogHeader>
              <div className="space-y-3 py-2">
                <Input placeholder="Tiêu đề tài liệu *" value={uploadForm.title} onChange={(e) => setUploadForm({ ...uploadForm, title: e.target.value })} />
                <Select value={uploadForm.category} onValueChange={(v) => setUploadForm({ ...uploadForm, category: v })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {CATEGORIES.map((c) => <SelectItem key={c} value={c}>{c}</SelectItem>)}
                  </SelectContent>
                </Select>
                <div
                  className="border-2 border-dashed rounded-lg p-6 text-center cursor-pointer hover:bg-muted/50"
                  onClick={() => fileInputRef.current?.click()}
                >
                  {uploadForm.file ? (
                    <p className="text-sm font-medium">{uploadForm.file.name}</p>
                  ) : (
                    <p className="text-sm text-muted-foreground">Chọn file để tải lên</p>
                  )}
                  <input ref={fileInputRef} type="file" className="hidden" onChange={(e) => setUploadForm({ ...uploadForm, file: e.target.files?.[0] ?? null })} />
                </div>
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setUploadOpen(false)}>Hủy</Button>
                <Button onClick={handleUpload} disabled={uploading}>
                  {uploading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Tải lên
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              Tài liệu ({filtered.length})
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
                    <TableHead>Tên tài liệu</TableHead>
                    <TableHead>Danh mục</TableHead>
                    <TableHead>Kích thước</TableHead>
                    <TableHead>Ngày tải</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filtered.map((doc) => (
                    <TableRow key={doc.id}>
                      <TableCell className="font-medium">{doc.title}</TableCell>
                      <TableCell><Badge variant="outline" className="text-xs">{doc.category}</Badge></TableCell>
                      <TableCell className="text-sm text-muted-foreground">{doc.file_size ? formatBytes(doc.file_size) : '—'}</TableCell>
                      <TableCell className="text-xs text-muted-foreground">{new Date(doc.created_at).toLocaleDateString('vi-VN')}</TableCell>
                      <TableCell className="text-right">
                        <Button size="sm" variant="ghost" className="text-destructive" onClick={() => handleDelete(doc)}>
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                  {filtered.length === 0 && (
                    <TableRow><TableCell colSpan={5} className="text-center text-muted-foreground">Không có tài liệu</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
