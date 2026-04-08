import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Users, Search, Eye, MessageCircle, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { advisorService, AdvisedStudent, ClassAdmin } from '@/services';
import { toast } from 'sonner';

const statusConfig = {
  normal: { label: 'Tốt', className: 'bg-green-100 text-green-700' },
  warning: { label: 'Cảnh báo', className: 'bg-yellow-100 text-yellow-700' },
  probation: { label: 'Thử thách', className: 'bg-destructive/10 text-destructive' },
};

export default function AdvisorStudents() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [loadingClasses, setLoadingClasses] = useState(true);
  const [students, setStudents] = useState<AdvisedStudent[]>([]);
  const [classes, setClasses] = useState<ClassAdmin[]>([]);
  const [selectedClass, setSelectedClass] = useState<string>('all');
  const [error, setError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  useEffect(() => {
    const fetchClasses = async () => {
      try {
        const classData = await advisorService.getClasses();
        setClasses(classData);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp';
        setError(message);
        toast.error(message);
      } finally {
        setLoadingClasses(false);
      }
    };
    fetchClasses();
  }, []);

  useEffect(() => {
    const fetchStudents = async () => {
      setLoading(true);
      setError(null);
      try {
        const classId = selectedClass === 'all' ? undefined : Number(selectedClass);
        const data = await advisorService.getStudents(classId);
        setStudents(data);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách sinh viên';
        setError(message);
        setStudents([]);
      } finally {
        setLoading(false);
      }
    };

    if (!loadingClasses) {
      fetchStudents();
    }
  }, [selectedClass, loadingClasses, reloadToken]);

  const filteredStudents = students.filter((student) => {
    const matchesSearch = student.full_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      student.student_code.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || student.academic_status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (loading || loadingClasses) {
    return (
      <AppLayout title="Danh sách sinh viên">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Danh sách sinh viên" subtitle="Quản lý sinh viên trong lớp cố vấn">
      <div className="space-y-6">
        {/* Summary */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{students.length}</p>
              <p className="text-xs text-muted-foreground">Tổng sinh viên</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-green-600">{students.filter(s => s.academic_status === 'normal').length}</p>
              <p className="text-xs text-muted-foreground">Học tập tốt</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-yellow-600">{students.filter(s => s.academic_status === 'warning').length}</p>
              <p className="text-xs text-muted-foreground">Cảnh báo</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-destructive">{students.filter(s => s.academic_status === 'probation').length}</p>
              <p className="text-xs text-muted-foreground">Thử thách</p>
            </CardContent>
          </Card>
        </div>

        {/* Students table */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Users className="h-5 w-5 text-primary" />
              Danh sách sinh viên
            </CardTitle>
            <div className="flex gap-3">
              <Select value={selectedClass} onValueChange={setSelectedClass}>
                <SelectTrigger className="w-[220px]">
                  <SelectValue placeholder="Chọn lớp" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả lớp được phân công</SelectItem>
                  {classes.map((cls) => (
                    <SelectItem key={cls.id} value={String(cls.id)}>{cls.code} - {cls.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <div className="relative w-64">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Tìm sinh viên..."
                  className="pl-9"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="Trạng thái" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả</SelectItem>
                  <SelectItem value="normal">Tốt</SelectItem>
                  <SelectItem value="warning">Cảnh báo</SelectItem>
                  <SelectItem value="probation">Thử thách</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {error ? (
              <div className="text-center py-8">
                <p className="text-sm text-destructive mb-3">{error}</p>
                <Button variant="outline" onClick={() => setReloadToken((n) => n + 1)}>Thử lại</Button>
              </div>
            ) : filteredStudents.length === 0 ? (
              <p className="text-center text-muted-foreground py-8">Không có sinh viên nào</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Sinh viên</TableHead>
                    <TableHead>MSSV</TableHead>
                    <TableHead className="text-center">GPA (4.0)</TableHead>
                    <TableHead className="text-center">Tín chỉ</TableHead>
                    <TableHead>Trạng thái</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredStudents.map((student) => (
                    <TableRow key={student.id}>
                      <TableCell>
                        <div className="flex items-center gap-3">
                          <Avatar className="h-8 w-8">
                            <AvatarFallback className="bg-primary text-primary-foreground text-xs">
                              {student.full_name.split(' ').slice(-2).map(n => n[0]).join('')}
                            </AvatarFallback>
                          </Avatar>
                          <div>
                            <p className="font-medium">{student.full_name}</p>
                            <p className="text-xs text-muted-foreground">{student.email}</p>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell className="font-mono text-sm">{student.student_code}</TableCell>
                      <TableCell className="text-center">
                        <span className={`font-medium ${
                          (student.gpa_4 || 0) >= 3.2 ? 'text-green-600' :
                          (student.gpa_4 || 0) >= 2.5 ? 'text-yellow-600' : 'text-destructive'
                        }`}>
                          {student.gpa_4?.toFixed(2) || '--'}
                        </span>
                      </TableCell>
                      <TableCell className="text-center">{student.credits_earned}</TableCell>
                      <TableCell>
                        <Badge className={statusConfig[student.academic_status as keyof typeof statusConfig]?.className || 'bg-gray-100'}>
                          {statusConfig[student.academic_status as keyof typeof statusConfig]?.label || student.academic_status}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button variant="ghost" size="sm" onClick={() => navigate(`/advisor/students/${student.id}`)}>
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="sm" onClick={() => navigate('/advisor/advising-session')}>
                            <MessageCircle className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
