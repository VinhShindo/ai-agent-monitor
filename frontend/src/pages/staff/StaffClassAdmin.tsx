import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Plus, Search, Edit, Eye, Users, Loader2 } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useState, useEffect } from 'react';
import { staffService, StaffClassAdmin as ClassAdminType, Cohort, Major, LecturerItem } from '@/services';
import { toast } from 'sonner';

export default function StaffClassAdmin() {
  const [loading, setLoading] = useState(true);
  const [classes, setClasses] = useState<ClassAdminType[]>([]);
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [majors, setMajors] = useState<Major[]>([]);
  const [lecturers, setLecturers] = useState<LecturerItem[]>([]);
  const [cohortFilter, setCohortFilter] = useState('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  useEffect(() => {
    fetchData();
  }, [retryToken]);

  const fetchData = async () => {
    try {
      const [classesData, cohortsData, majorsData, lecturersData] = await Promise.all([
        staffService.getClasses(),
        staffService.getCohorts(),
        staffService.getMajors(),
        staffService.getLecturers(),
      ]);
      setError(null);
      setClasses(classesData);
      setCohorts(cohortsData);
      setMajors(majorsData);
      setLecturers(lecturersData);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể tải dữ liệu lớp hành chính';
      console.error('Error fetching data:', err);
      setError(message);
      setClasses([]);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const cohortMap = new Map(cohorts.map((c) => [c.id, c]));
  const majorMap = new Map(majors.map((m) => [m.id, m]));
  const lecturerMap = new Map(lecturers.map((l) => [l.id, l]));

  const filteredClasses = classes.filter(c => {
    const matchesSearch = c.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.code.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCohort = cohortFilter === 'all' || String(c.cohort_id) === cohortFilter;
    return matchesSearch && matchesCohort;
  });

  if (loading) {
    return (
      <AppLayout title="Quản lý lớp hành chính">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }
  return (
    <AppLayout title="Quản lý lớp hành chính" subtitle="Danh sách các lớp hành chính theo khóa - ngành">
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="flex gap-4 flex-1">
            <Select value={cohortFilter} onValueChange={setCohortFilter}>
              <SelectTrigger className="w-32">
                <SelectValue placeholder="Khóa" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Tất cả</SelectItem>
                {cohorts.map(cohort => (
                  <SelectItem key={cohort.id} value={String(cohort.id)}>{cohort.code}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Tìm kiếm lớp..."
                className="pl-9"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
          </div>
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Thêm lớp
          </Button>
        </div>

        {error && (
          <Card>
            <CardContent className="p-4 flex items-center justify-between gap-4">
              <p className="text-sm text-destructive">{error}</p>
              <Button variant="outline" onClick={() => setRetryToken(t => t + 1)}>Thử lại</Button>
            </CardContent>
          </Card>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="h-5 w-5" />
              Danh sách lớp hành chính
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Mã lớp</TableHead>
                  <TableHead>Tên lớp</TableHead>
                  <TableHead>Khóa</TableHead>
                  <TableHead>Ngành</TableHead>
                  <TableHead>CVHT</TableHead>
                  <TableHead>Sĩ số</TableHead>
                  <TableHead>Trạng thái</TableHead>
                  <TableHead className="text-right">Thao tác</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredClasses.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={8} className="text-center text-muted-foreground py-8">
                      Không có lớp hành chính nào
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredClasses.map((cls) => (
                    <TableRow key={cls.id}>
                      <TableCell className="font-medium">{cls.code}</TableCell>
                      <TableCell>{cls.name}</TableCell>
                      <TableCell>{cohortMap.get(cls.cohort_id)?.code ?? '—'}</TableCell>
                      <TableCell>{majorMap.get(cls.major_id)?.name ?? '—'}</TableCell>
                      <TableCell>{(cls.advisor_id && lecturerMap.get(cls.advisor_id)?.full_name) ?? cls.advisor_name ?? 'Chưa phân công'}</TableCell>
                      <TableCell>{cls.student_count ?? 0}</TableCell>
                      <TableCell>{cls.status ?? 'Đang hoạt động'}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button variant="ghost" size="icon">
                            <Eye className="h-4 w-4" />
                          </Button>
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
