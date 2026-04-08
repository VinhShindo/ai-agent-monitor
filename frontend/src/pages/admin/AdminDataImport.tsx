import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Upload, FileSpreadsheet, Users, BookOpen, Loader2 } from 'lucide-react';
import { useState, useRef } from 'react';
import { toast } from 'sonner';
import { adminService } from '@/services';

interface ImportType {
  id: string;
  title: string;
  description: string;
  icon: typeof Users;
  accept: string;
}

const IMPORT_TYPES: ImportType[] = [
  { id: 'students', title: 'Sinh viên', description: 'Nhập danh sách sinh viên từ file Excel', icon: Users, accept: '.xlsx,.xls,.csv' },
  { id: 'courses', title: 'Môn học', description: 'Nhập danh sách môn học và học phần', icon: BookOpen, accept: '.xlsx,.xls,.csv' },
  { id: 'grades', title: 'Điểm số', description: 'Nhập bảng điểm theo học kỳ', icon: FileSpreadsheet, accept: '.xlsx,.xls,.csv' },
  { id: 'enrollment', title: 'Đăng ký học phần', description: 'Nhập danh sách đăng ký học phần', icon: Upload, accept: '.xlsx,.xls,.csv' },
];

export default function AdminDataImport() {
  const [activeType, setActiveType] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [importing, setImporting] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const currentType = IMPORT_TYPES.find((t) => t.id === activeType);

  const handleSelectType = (type: ImportType) => {
    setActiveType(type.id);
    setSelectedFile(null);
    setTimeout(() => fileInputRef.current?.click(), 50);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) setSelectedFile(file);
    e.target.value = '';
  };

  const handleImport = async () => {
    if (!activeType || !selectedFile) {
      toast.error('Vui lòng chọn loại dữ liệu và file');
      return;
    }
    setImporting(true);
    try {
      const result = await adminService.importData(activeType, selectedFile);
      toast.success(result.message ?? 'Import thành công!');
      setSelectedFile(null);
      setActiveType(null);
    } catch (err: any) {
      toast.error(err?.message ?? 'Import thất bại');
    } finally {
      setImporting(false);
    }
  };

  return (
    <AppLayout title="Import dữ liệu" subtitle="Nhập dữ liệu hệ thống từ file Excel">
      <div className="space-y-6 max-w-4xl mx-auto">
        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          className="hidden"
          accept={currentType?.accept}
          onChange={handleFileChange}
        />

        <div className="grid gap-4 md:grid-cols-2">
          {IMPORT_TYPES.map((type) => {
            const Icon = type.icon;
            const isActive = activeType === type.id;
            return (
              <Card
                key={type.id}
                className={`cursor-pointer transition-all hover:border-primary/50 ${isActive ? 'border-primary ring-1 ring-primary' : ''}`}
                onClick={() => handleSelectType(type)}
              >
                <CardContent className="p-5 flex items-start gap-4">
                  <div className={`rounded-lg p-3 ${isActive ? 'bg-primary text-primary-foreground' : 'bg-primary/10'}`}>
                    <Icon className={`h-5 w-5 ${isActive ? '' : 'text-primary'}`} />
                  </div>
                  <div>
                    <h3 className="font-semibold">{type.title}</h3>
                    <p className="text-sm text-muted-foreground mt-0.5">{type.description}</p>
                    {isActive && selectedFile && (
                      <Badge className="mt-2 font-mono text-xs">{selectedFile.name}</Badge>
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {activeType && selectedFile && (
          <Card>
            <CardHeader>
              <CardTitle>Xác nhận import</CardTitle>
              <CardDescription>
                File: <span className="font-mono font-medium">{selectedFile.name}</span> ({(selectedFile.size / 1024).toFixed(1)} KB)
              </CardDescription>
            </CardHeader>
            <CardContent className="flex gap-3">
              <Button onClick={handleImport} disabled={importing}>
                {importing ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Upload className="mr-2 h-4 w-4" />}
                Bắt đầu import
              </Button>
              <Button variant="outline" onClick={() => { setSelectedFile(null); setActiveType(null); }}>
                Hủy
              </Button>
            </CardContent>
          </Card>
        )}
      </div>
    </AppLayout>
  );
}
