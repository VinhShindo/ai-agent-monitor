import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Users, Search, Mail, GraduationCap, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { lecturerService, type CourseSection, type SectionStudent } from '@/services';
import { toast } from 'sonner';

export default function LecturerSectionStudents() {
  const [searchParams] = useSearchParams();
  const [searchTerm, setSearchTerm] = useState('');
  const [sections, setSections] = useState<CourseSection[]>([]);
  const [students, setStudents] = useState<SectionStudent[]>([]);
  const [selectedSectionId, setSelectedSectionId] = useState<string>('');
  const [loadingSections, setLoadingSections] = useState(true);
  const [loadingStudents, setLoadingStudents] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  useEffect(() => {
    const fetchSections = async () => {
      setLoadingSections(true);
      try {
        setError(null);
        const data = await lecturerService.getSections();
        setSections(data);
        const preselect = searchParams.get('section');
        if (preselect && data.find(s => String(s.id) === preselect)) {
          setSelectedSectionId(preselect);
        } else if (data.length > 0) {
          setSelectedSectionId(String(data[0].id));
        }
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách lớp học phần';
        setError(message);
        setSections([]);
        toast.error(message);
      } finally {
        setLoadingSections(false);
      }
    };
    fetchSections();
  }, [searchParams, retryToken]);

  useEffect(() => {
    if (!selectedSectionId) return;
    const fetchStudents = async () => {
      setLoadingStudents(true);
      try {
        setError(null);
        const data = await lecturerService.getSectionStudents(Number(selectedSectionId));
        setStudents(data);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Không thể tải danh sách sinh viên';
        setError(message);
        setStudents([]);
        toast.error(message);
      } finally {
        setLoadingStudents(false);
      }
    };
    fetchStudents();
  }, [selectedSectionId]);

  const filtered = students.filter(
    (s) =>
      s.full_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      s.student_code.toLowerCase().includes(searchTerm.toLowerCase()),
  );

  const selectedSection = sections.find((s) => String(s.id) === selectedSectionId);

  return (
    <AppLayout title="Danh sách sinh viên" subtitle="Xem danh sách sinh viên theo lớp học phần">
      <div className="space-y-6">
        {/* Section selector */}
        <Card>
          <CardContent className="p-4">
            <div className="flex flex-wrap gap-4 items-center">
              <div className="flex-1 min-w-[200px]">
                {loadingSections ? (
                  <div className="flex items-center gap-2 text-muted-foreground">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Đang tải lớp học phần...
                  </div>
                ) : error ? (
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-destructive">{error}</span>
                    <Button variant="outline" size="sm" onClick={() => setRetryToken((t) => t + 1)}>Thử lại</Button>
                  </div>
                ) : (
                  <Select value={selectedSectionId} onValueChange={setSelectedSectionId}>
                    <SelectTrigger>
                      <SelectValue placeholder="Chọn lớp học phần" />
                    </SelectTrigger>
                    <SelectContent>
                      {sections.map((section) => (
                        <SelectItem key={section.id} value={String(section.id)}>
                          {section.course?.code || section.code} - {section.course?.name} ({section.current_students} SV)
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              </div>
              <div className="relative w-64">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Tìm sinh viên..."
                  className="pl-9"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
              <Badge variant="outline" className="text-sm">
                {filtered.length} sinh viên
              </Badge>
            </div>
          </CardContent>
        </Card>

        {/* Students table */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="h-5 w-5 text-primary" />
              {selectedSection
                ? `${selectedSection.course?.code || selectedSection.code} - ${selectedSection.course?.name}`
                : 'Danh sách sinh viên'}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loadingStudents ? (
              <div className="flex items-center justify-center py-10 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Đang tải...
              </div>
            ) : error ? (
              <div className="text-center py-10">
                <p className="text-destructive mb-4">{error}</p>
                <Button variant="outline" onClick={() => setRetryToken((t) => t + 1)}>Thử lại</Button>
              </div>
            ) : filtered.length === 0 ? (
              <p className="text-center text-muted-foreground py-10">
                {students.length === 0 ? 'Chưa có sinh viên trong lớp này' : 'Không tìm thấy sinh viên'}
              </p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Sinh viên</TableHead>
                    <TableHead>MSSV</TableHead>
                    <TableHead>Email</TableHead>
                    <TableHead>Lớp</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filtered.map((student) => (
                    <TableRow key={student.student_id}>
                      <TableCell>
                        <div className="flex items-center gap-3">
                          <Avatar className="h-8 w-8">
                            <AvatarFallback className="bg-primary text-primary-foreground text-xs">
                              {student.full_name
                                .split(' ')
                                .slice(-2)
                                .map((n: string) => n[0])
                                .join('')}
                            </AvatarFallback>
                          </Avatar>
                          <span className="font-medium">{student.full_name}</span>
                        </div>
                      </TableCell>
                      <TableCell className="font-mono text-sm">{student.student_code}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1 text-sm text-muted-foreground">
                          <Mail className="h-3 w-3" />
                          {student.email}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline">{student.class_code || '—'}</Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <Button variant="ghost" size="sm">
                          <GraduationCap className="h-4 w-4" />
                        </Button>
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
