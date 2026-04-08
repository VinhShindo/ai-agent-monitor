import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Plus, Search, Edit, Calendar, Loader2 } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { useState, useEffect } from 'react';
import { staffService, Term } from '@/services';
import { toast } from 'sonner';

export default function StaffTerms() {
  const [loading, setLoading] = useState(true);
  const [terms, setTerms] = useState<Term[]>([]);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchTerms();
  }, []);

  const fetchTerms = async () => {
    try {
      const data = await staffService.getTerms();
      setTerms(data);
    } catch (error) {
      console.error('Error fetching terms:', error);
      toast.error('Không thể tải danh sách học kỳ');
    } finally {
      setLoading(false);
    }
  };

  const filteredTerms = terms.filter(t =>
    t.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    t.code.toLowerCase().includes(searchTerm.toLowerCase())
  );

  if (loading) {
    return (
      <AppLayout title="Quản lý học kỳ">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }
  return (
    <AppLayout title="Quản lý học kỳ" subtitle="Cấu hình các học kỳ và thời gian đăng ký">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Tìm kiếm học kỳ..."
              className="pl-9"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Thêm học kỳ
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5" />
              Danh sách học kỳ
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Mã HK</TableHead>
                  <TableHead>Tên học kỳ</TableHead>
                  <TableHead>Thời gian học</TableHead>
                  <TableHead>Đăng ký HP</TableHead>
                  <TableHead>Trạng thái</TableHead>
                  <TableHead className="text-right">Thao tác</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredTerms.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} className="text-center text-muted-foreground py-8">
                      Không có học kỳ nào
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredTerms.map((term) => (
                    <TableRow key={term.id}>
                      <TableCell className="font-medium">{term.code}</TableCell>
                      <TableCell>{term.name}</TableCell>
                      <TableCell className="text-sm">
                        {new Date(term.start_date).toLocaleDateString('vi-VN')} - {new Date(term.end_date).toLocaleDateString('vi-VN')}
                      </TableCell>
                      <TableCell className="text-sm">
                        {term.registration_start ? new Date(term.registration_start).toLocaleDateString('vi-VN') : '--'} - {term.registration_end ? new Date(term.registration_end).toLocaleDateString('vi-VN') : '--'}
                      </TableCell>
                      <TableCell>
                        <Badge variant={term.is_current ? 'default' : 'outline'}>
                          {term.status || (term.is_current ? 'Đang mở' : 'Đóng')}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button variant="ghost" size="icon">
                            <Edit className="h-4 w-4" />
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
    </AppLayout>
  );
}
