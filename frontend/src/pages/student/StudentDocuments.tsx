import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { FileText, Search, Download, Eye, BookOpen, FileCode, Scale, Loader2 } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { studentService, Document as StudentDocument } from '@/services/student.service';
import { toast } from 'sonner';
import { API_BASE_URL } from '@/lib/api';

const categoryConfig = {
  regulation: { label: 'Quy chế', icon: Scale, className: 'bg-purple-100 text-purple-700' },
  syllabus: { label: 'Đề cương', icon: FileText, className: 'bg-blue-100 text-blue-700' },
  textbook: { label: 'Giáo trình', icon: BookOpen, className: 'bg-green-100 text-green-700' },
  material: { label: 'Tài liệu', icon: FileCode, className: 'bg-yellow-100 text-yellow-700' },
  template: { label: 'Mẫu biểu', icon: FileText, className: 'bg-primary/10 text-primary' },
};

export default function StudentDocuments() {
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [documents, setDocuments] = useState<StudentDocument[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDocuments = async () => {
      try {
        setLoading(true);
        const data = await studentService.getDocuments();
        setDocuments(data);
      } catch (error) {
        console.error('Error fetching student documents:', error);
        toast.error('Không thể tải danh sách tài liệu');
      } finally {
        setLoading(false);
      }
    };

    fetchDocuments();
  }, []);

  const categoryCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    documents.forEach((doc) => {
      if (doc.category) {
        counts[doc.category] = (counts[doc.category] || 0) + 1;
      }
    });
    return counts;
  }, [documents]);

  const filteredDocs = useMemo(() => {
    return documents.filter((doc) => {
      const matchesSearch = doc.title.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesCategory = categoryFilter === 'all' || doc.category === categoryFilter;
      return matchesSearch && matchesCategory;
    });
  }, [documents, searchTerm, categoryFilter]);

  const buildDocumentUrl = (filePath?: string | null) => {
    if (!filePath) return null;
    if (filePath.startsWith('http')) return filePath;
    return `${API_BASE_URL}${filePath.startsWith('/') ? '' : '/'}${filePath}`;
  };

  const formatFileSize = (bytes?: number | null) => {
    if (!bytes) return '—';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const formatDate = (dateStr?: string) => {
    if (!dateStr) return '—';
    const date = new Date(dateStr);
    if (Number.isNaN(date.getTime())) return '—';
    return date.toLocaleDateString('vi-VN');
  };

  const handleOpen = (doc: StudentDocument) => {
    const url = buildDocumentUrl(doc.file_path);
    if (!url) {
      toast.error('Tài liệu chưa sẵn sàng để xem');
      return;
    }
    window.open(url, '_blank');
  };

  const handleDownload = (doc: StudentDocument) => {
    const url = buildDocumentUrl(doc.file_path);
    if (!url) {
      toast.error('Không tìm thấy file để tải');
      return;
    }
    const link = document.createElement('a');
    link.href = url;
    link.download = doc.title;
    link.target = '_blank';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <AppLayout title="Tài liệu" subtitle="Tra cứu giáo trình, đề cương và quy chế">
      <div className="space-y-6">
        {/* Category cards */}
        <div className="grid gap-4 md:grid-cols-5">
          {Object.entries(categoryConfig).map(([key, config]) => {
            const count = categoryCounts[key] ?? 0;
            const Icon = config.icon;
            return (
              <Card
                key={key}
                className={`cursor-pointer transition-all hover:shadow-md ${categoryFilter === key ? 'ring-2 ring-primary' : ''}`}
                onClick={() => setCategoryFilter(categoryFilter === key ? 'all' : key)}
              >
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <div className={`rounded-lg p-2 ${config.className}`}>
                      <Icon className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-lg font-bold">{count}</p>
                      <p className="text-xs text-muted-foreground">{config.label}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Search and documents list */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Danh sách tài liệu</CardTitle>
            <div className="flex gap-3">
              <div className="relative w-64">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Tìm kiếm tài liệu..."
                  className="pl-9"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
              <Select value={categoryFilter} onValueChange={setCategoryFilter}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="Danh mục" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả</SelectItem>
                  {Object.entries(categoryConfig).map(([key, config]) => (
                    <SelectItem key={key} value={key}>{config.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-16">
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Loader2 className="h-5 w-5 animate-spin" />
                  Đang tải tài liệu...
                </div>
              </div>
            ) : filteredDocs.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-center text-muted-foreground">
                <FileText className="h-10 w-10 mb-3" />
                <p>Không tìm thấy tài liệu nào phù hợp.</p>
                <p className="text-sm">Thử đổi bộ lọc hoặc kiểm tra lại từ khóa tìm kiếm.</p>
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {filteredDocs.map((doc) => {
                  const config = categoryConfig[doc.category as keyof typeof categoryConfig] || categoryConfig.material;
                  const Icon = config.icon;
                  return (
                    <Card key={doc.id} className="hover:shadow-md transition-shadow">
                      <CardContent className="p-4">
                        <div className="flex items-start gap-3">
                          <div className={`rounded-lg p-3 ${config.className}`}>
                            <Icon className="h-6 w-6" />
                          </div>
                          <div className="flex-1 min-w-0">
                            <h4 className="font-medium truncate" title={doc.title}>{doc.title}</h4>
                            <div className="flex items-center gap-2 mt-1">
                              <Badge variant="outline" className="text-xs">
                                {doc.file_type?.toUpperCase() || 'FILE'}
                              </Badge>
                              <span className="text-xs text-muted-foreground">{formatFileSize(doc.file_size)}</span>
                            </div>
                            <p className="text-xs text-muted-foreground mt-1">{formatDate(doc.created_at)}</p>
                          </div>
                        </div>
                        <div className="flex gap-2 mt-4">
                          <Button
                            variant="outline"
                            size="sm"
                            className="flex-1"
                            onClick={() => handleOpen(doc)}
                            disabled={!doc.file_path}
                          >
                            <Eye className="h-4 w-4 mr-1" />
                            Xem
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            className="flex-1"
                            onClick={() => handleDownload(doc)}
                            disabled={!doc.file_path}
                          >
                            <Download className="h-4 w-4 mr-1" />
                            Tải
                          </Button>
                        </div>
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}

