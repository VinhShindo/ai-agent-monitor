import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Progress } from '@/components/ui/progress';
import { FileText, Search, Upload, Download, Eye, Trash2, Plus, Loader2, CheckCircle, XCircle, Clock, Sparkles, Settings2 } from 'lucide-react';
import { Switch } from '@/components/ui/switch';
import { useState, useEffect, useRef } from 'react';
import { documentService, Document as DocumentType } from '@/services/document.service';
import { toast } from 'sonner';

export default function LecturerDocuments() {
  const [documents, setDocuments] = useState<DocumentType[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [uploadOpen, setUploadOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  const [uploadForm, setUploadForm] = useState({
    title: '',
    description: '',
    category: 'lecture',
    is_public: true,
    tags: '',
    file: null as File | null,
    auto_index: true  // Enable auto RAG indexing by default
  });

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const data = await documentService.getLecturerDocuments();
      setDocuments(data);
    } catch (error) {
      console.error('Error fetching documents:', error);
      toast.error('Không thể tải danh sách tài liệu');
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setUploadForm(prev => ({ ...prev, file, title: prev.title || file.name }));
    }
  };

  const handleUpload = async () => {
    if (!uploadForm.file) {
      toast.error('Vui lòng chọn file');
      return;
    }
    if (!uploadForm.title) {
      toast.error('Vui lòng nhập tiêu đề');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    try {
      const formData = new FormData();
      formData.append('file', uploadForm.file);
      formData.append('title', uploadForm.title);
      if (uploadForm.description) formData.append('description', uploadForm.description);
      formData.append('category', uploadForm.category);
      formData.append('is_public', String(uploadForm.is_public));
      formData.append('auto_index', String(uploadForm.auto_index));
      if (uploadForm.tags) {
        const tags = uploadForm.tags.split(',').map(t => t.trim());
        formData.append('tags', JSON.stringify(tags));
      }

      // Simulate progress
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => Math.min(prev + 10, 90));
      }, 200);

      await documentService.uploadLecturerDocument(formData);
      
      clearInterval(progressInterval);
      setUploadProgress(100);
      
      toast.success('Upload tài liệu thành công! Đang xử lý vector embeddings...');
      setUploadOpen(false);
      setUploadForm({ title: '', description: '', category: 'lecture', is_public: true, tags: '', file: null, auto_index: true });
      if (fileInputRef.current) fileInputRef.current.value = '';
      
      fetchDocuments();
    } catch (error) {
      console.error('Error uploading document:', error);
      toast.error('Không thể upload tài liệu');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Bạn có chắc muốn xóa tài liệu này?')) return;
    
    try {
      await documentService.deleteLecturerDocument(id);
      toast.success('Đã xóa tài liệu');
      fetchDocuments();
    } catch (error) {
      console.error('Error deleting document:', error);
      toast.error('Không thể xóa tài liệu');
    }
  };

  const handleIndex = async (id: number) => {
    try {
      toast.info('Đang xử lý vector embeddings...');
      await documentService.indexLecturerDocument(id);
      toast.success('Đã index tài liệu thành công!');
      fetchDocuments();
    } catch (error) {
      console.error('Error indexing document:', error);
      toast.error('Không thể index tài liệu');
    }
  };

  const filteredDocs = documents.filter(doc =>
    doc.title.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getIndexStatusIcon = (status?: string) => {
    switch (status) {
      case 'completed': return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'processing': return <Loader2 className="h-4 w-4 text-blue-500 animate-spin" />;
      case 'failed': return <XCircle className="h-4 w-4 text-red-500" />;
      default: return <Clock className="h-4 w-4 text-yellow-500" />;
    }
  };

  const getIndexStatusText = (status?: string) => {
    switch (status) {
      case 'completed': return 'Đã index';
      case 'processing': return 'Đang xử lý';
      case 'failed': return 'Lỗi';
      default: return 'Chờ xử lý';
    }
  };

  if (loading) {
    return (
      <AppLayout title="Tài liệu môn học">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Tài liệu môn học" subtitle="Quản lý và upload tài liệu giảng dạy">
      <div className="space-y-6">
        {/* RAG Info Banner */}
        <Card className="border-primary/20 bg-primary/5">
          <CardContent className="p-4">
            <div className="flex items-start gap-3">
              <Sparkles className="h-5 w-5 text-primary mt-0.5" />
              <div>
                <h3 className="font-semibold text-sm">RAG (Retrieval-Augmented Generation)</h3>
                <p className="text-sm text-muted-foreground mt-1">
                  Tài liệu bạn upload sẽ được xử lý thành vector embeddings. Sinh viên có thể chat với AI để hỏi về nội dung tài liệu.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Controls */}
        <Card>
          <CardContent className="p-4">
            <div className="flex flex-wrap gap-4 items-center justify-between">
              <div className="relative flex-1 max-w-md">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Tìm tài liệu..."
                  className="pl-9"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
              <Dialog open={uploadOpen} onOpenChange={setUploadOpen}>
                <DialogTrigger asChild>
                  <Button>
                    <Upload className="mr-2 h-4 w-4" />
                    Upload tài liệu
                  </Button>
                </DialogTrigger>
                <DialogContent className="sm:max-w-[500px]">
                  <DialogHeader>
                    <DialogTitle>Upload tài liệu mới</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 py-4">
                    <div className="space-y-2">
                      <Label htmlFor="file">File tài liệu *</Label>
                      <Input
                        id="file"
                        type="file"
                        ref={fileInputRef}
                        accept=".pdf,.docx,.pptx,.txt"
                        onChange={handleFileSelect}
                        disabled={uploading}
                      />
                      <p className="text-xs text-muted-foreground">Hỗ trợ: PDF (.pdf), Word (.docx), PowerPoint (.pptx), Text (.txt)</p>
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="title">Tiêu đề *</Label>
                      <Input
                        id="title"
                        value={uploadForm.title}
                        onChange={(e) => setUploadForm(prev => ({ ...prev, title: e.target.value }))}
                        placeholder="Ví dụ: Slide Chương 1 - Giới thiệu"
                        disabled={uploading}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="description">Mô tả</Label>
                      <Textarea
                        id="description"
                        value={uploadForm.description}
                        onChange={(e) => setUploadForm(prev => ({ ...prev, description: e.target.value }))}
                        placeholder="Mô tả ngắn về tài liệu..."
                        rows={3}
                        disabled={uploading}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="category">Loại tài liệu</Label>
                      <Select
                        value={uploadForm.category}
                        onValueChange={(value) => setUploadForm(prev => ({ ...prev, category: value }))}
                        disabled={uploading}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="lecture">Bài giảng</SelectItem>
                          <SelectItem value="exercise">Bài tập</SelectItem>
                          <SelectItem value="syllabus">Đề cương</SelectItem>
                          <SelectItem value="reference">Tài liệu tham khảo</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="tags">Tags (phân cách bằng dấu phẩy)</Label>
                      <Input
                        id="tags"
                        value={uploadForm.tags}
                        onChange={(e) => setUploadForm(prev => ({ ...prev, tags: e.target.value }))}
                        placeholder="Ví dụ: web, javascript, react"
                        disabled={uploading}
                      />
                    </div>
                    <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
                      <div className="flex items-center gap-2">
                        <Settings2 className="h-4 w-4 text-muted-foreground" />
                        <div>
                          <Label htmlFor="auto_index" className="text-sm font-medium">Tự động index RAG</Label>
                          <p className="text-xs text-muted-foreground">Cho phép AI tìm kiếm nội dung tài liệu</p>
                        </div>
                      </div>
                      <Switch
                        id="auto_index"
                        checked={uploadForm.auto_index}
                        onCheckedChange={(checked) => setUploadForm(prev => ({ ...prev, auto_index: checked }))}
                        disabled={uploading}
                      />
                    </div>
                    {uploading && (
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span>Đang upload...</span>
                          <span>{uploadProgress}%</span>
                        </div>
                        <Progress value={uploadProgress} />
                      </div>
                    )}
                  </div>
                  <DialogFooter>
                    <Button variant="outline" onClick={() => setUploadOpen(false)} disabled={uploading}>
                      Hủy
                    </Button>
                    <Button onClick={handleUpload} disabled={uploading || !uploadForm.file}>
                      {uploading ? (
                        <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Đang upload...</>
                      ) : (
                        <><Upload className="mr-2 h-4 w-4" /> Upload</>
                      )}
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
            </div>
          </CardContent>
        </Card>

        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{documents.length}</p>
              <p className="text-xs text-muted-foreground">Tổng tài liệu</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{documents.filter(d => d.vector_indexed).length}</p>
              <p className="text-xs text-muted-foreground">Đã index (RAG)</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{documents.filter(d => d.index_status === 'processing').length}</p>
              <p className="text-xs text-muted-foreground">Đang xử lý</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{documents.filter(d => d.is_public).length}</p>
              <p className="text-xs text-muted-foreground">Công khai</p>
            </CardContent>
          </Card>
        </div>

        {/* Documents grid */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              Danh sách tài liệu
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {filteredDocs.length === 0 ? (
                <div className="col-span-full text-center py-12 text-muted-foreground">
                  <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>Chưa có tài liệu nào</p>
                </div>
              ) : (
                filteredDocs.map((doc) => (
                  <Card key={doc.id} className="hover:shadow-md transition-shadow">
                    <CardContent className="p-4">
                      <div className="flex items-start gap-3">
                        <div className={`rounded-lg p-3 ${
                          doc.file_type?.includes('pdf') ? 'bg-red-100' :
                          doc.file_type?.includes('presentation') ? 'bg-orange-100' :
                          doc.file_type?.includes('document') ? 'bg-blue-100' : 'bg-gray-100'
                        }`}>
                          <FileText className={`h-6 w-6 ${
                            doc.file_type?.includes('pdf') ? 'text-red-600' :
                            doc.file_type?.includes('presentation') ? 'text-orange-600' :
                            doc.file_type?.includes('document') ? 'text-blue-600' : 'text-gray-600'
                          }`} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <h4 className="font-medium text-sm truncate" title={doc.title}>{doc.title}</h4>
                          <div className="flex items-center gap-2 mt-1 flex-wrap">
                            <Badge variant="outline" className="text-xs">{doc.category}</Badge>
                            {doc.file_size && (
                              <span className="text-xs text-muted-foreground">
                                {(doc.file_size / 1024 / 1024).toFixed(1)} MB
                              </span>
                            )}
                          </div>
                          <div className="flex items-center gap-2 mt-2">
                            {getIndexStatusIcon(doc.index_status)}
                            <span className="text-xs text-muted-foreground">
                              {getIndexStatusText(doc.index_status)}
                            </span>
                          </div>
                          {doc.tags && doc.tags.length > 0 && (
                            <div className="flex flex-wrap gap-1 mt-2">
                              {doc.tags.slice(0, 3).map((tag, i) => (
                                <Badge key={i} variant="secondary" className="text-xs">{tag}</Badge>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                      <div className="flex gap-2 mt-4">
                        {doc.index_status !== 'completed' && (
                          <Button 
                            variant="default" 
                            size="sm" 
                            className="flex-1"
                            onClick={() => handleIndex(doc.id)}
                            disabled={doc.index_status === 'processing'}
                          >
                            {doc.index_status === 'processing' ? (
                              <><Loader2 className="h-4 w-4 mr-1 animate-spin" /> Đang xử lý...</>
                            ) : (
                              <><Sparkles className="h-4 w-4 mr-1" /> Index RAG</>
                            )}
                          </Button>
                        )}
                        <Button variant="outline" size="sm">
                          <Eye className="h-4 w-4 mr-1" />
                          Xem
                        </Button>
                        <Button variant="outline" size="sm">
                          <Download className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-destructive hover:text-destructive"
                          onClick={() => handleDelete(doc.id)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                ))
              )}
              
              {/* Upload card */}
              <Card
                className="border-dashed hover:border-primary cursor-pointer"
                onClick={() => setUploadOpen(true)}
              >
                <CardContent className="p-4 flex flex-col items-center justify-center h-full min-h-[200px]">
                  <div className="rounded-lg bg-muted p-3 mb-2">
                    <Plus className="h-6 w-6 text-muted-foreground" />
                  </div>
                  <p className="text-sm font-medium text-muted-foreground">Upload tài liệu mới</p>
                  <p className="text-xs text-muted-foreground mt-1">Hỗ trợ RAG cho AI chat</p>
                </CardContent>
              </Card>
            </div>
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
