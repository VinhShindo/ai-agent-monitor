import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { ClipboardList, Search, Trash2, AlertCircle, CheckCircle2, Loader2, Plus, AlertTriangle, Lock } from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { studentService, type Enrollment, type AvailableSectionItem } from '@/services';

export default function StudentEnrollments() {
  const [searchTerm, setSearchTerm] = useState('');
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [loading, setLoading] = useState(true);
  const [cancelling, setCancelling] = useState<number | null>(null);
  const [availSections, setAvailSections] = useState<AvailableSectionItem[]>([]);
  const [availLoading, setAvailLoading] = useState(false);
  const [availSearch, setAvailSearch] = useState('');
  const [registering, setRegistering] = useState<number | null>(null);

  useEffect(() => {
    const fetchEnrollments = async () => {
      setLoading(true);
      try {
        const data = await studentService.getEnrollments();
        setEnrollments(data);
      } catch {
        toast.error('Không thể tải danh sách đăng ký');
      } finally {
        setLoading(false);
      }
    };
    fetchEnrollments();
  }, []);

  const fetchAvailableSections = async () => {
    if (availSections.length > 0) return; // already loaded
    setAvailLoading(true);
    try {
      const data = await studentService.getAvailableSections();
      setAvailSections(data);
    } catch {
      toast.error('Không thể tải danh sách lớp học phần');
    } finally {
      setAvailLoading(false);
    }
  };

  const handleRegister = async (section: AvailableSectionItem) => {
    if (registering) return;
    setRegistering(section.section_id);
    try {
      await studentService.registerSection(section.section_id);
      toast.success(`Đăng ký thành công: ${section.course_name}`);
      // refresh both lists
      const [newEnrollments, newAvail] = await Promise.all([
        studentService.getEnrollments(),
        studentService.getAvailableSections(),
      ]);
      setEnrollments(newEnrollments);
      setAvailSections(newAvail);
    } catch (err: unknown) {
      const msg = (err as { detail?: string })?.detail || 'Đăng ký thất bại';
      toast.error(msg);
    } finally {
      setRegistering(null);
    }
  };

  const handleUnregister = async (enrollment: Enrollment) => {
    if (cancelling) return;
    setCancelling(enrollment.id);
    try {
      await studentService.cancelEnrollment(enrollment.id);
      setEnrollments((prev) => prev.filter((e) => e.id !== enrollment.id));
      toast.success(`Đã hủy đăng ký: ${enrollment.course_name}`);
    } catch {
      toast.error('Hủy đăng ký thất bại');
    } finally {
      setCancelling(null);
    }
  };

  const filtered = enrollments.filter(
    (e) =>
      e.course_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      e.course_code.toLowerCase().includes(searchTerm.toLowerCase()),
  );

  const filteredAvail = availSections.filter((s) => {
    const q = availSearch.toLowerCase();
    return s.course_name.toLowerCase().includes(q) || s.course_code.toLowerCase().includes(q);
  });

  const totalCredits = enrollments.reduce((sum, e) => sum + e.credits, 0);
  const MAX_CREDITS = 300;

  return (
    <AppLayout title="Đăng ký học phần" subtitle="Quản lý các môn học đã đăng ký">
      <div className="space-y-6">
        {/* Summary cards */}
        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <ClipboardList className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{enrollments.length}</p>
                  <p className="text-sm text-muted-foreground">Môn đã đăng ký</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-green-100 p-3">
                  <CheckCircle2 className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{totalCredits}</p>
                  <p className="text-sm text-muted-foreground">Tín chỉ đăng ký</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className={`rounded-lg p-3 ${totalCredits >= MAX_CREDITS ? 'bg-destructive/10' : 'bg-yellow-100'}`}>
                  <AlertCircle className={`h-5 w-5 ${totalCredits >= MAX_CREDITS ? 'text-destructive' : 'text-yellow-700'}`} />
                </div>
                <div>
                  <p className="text-2xl font-bold">{MAX_CREDITS - totalCredits}</p>
                  <p className="text-sm text-muted-foreground">TC còn có thể đăng ký</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <Tabs defaultValue="enrolled">
          <TabsList>
            <TabsTrigger value="enrolled">Đã đăng ký ({enrollments.length})</TabsTrigger>
            <TabsTrigger value="register" onClick={fetchAvailableSections}>
              <Plus className="h-4 w-4 mr-1" />
              Đăng ký mới
            </TabsTrigger>
          </TabsList>

          {/* TAB ĐÃ ĐĂNG KÝ */}
          <TabsContent value="enrolled" className="mt-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Học phần đã đăng ký</CardTitle>
                <div className="relative w-64">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    placeholder="Tìm học phần..."
                    className="pl-9"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </div>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <div className="flex items-center justify-center py-10 text-muted-foreground">
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Đang tải...
                  </div>
                ) : filtered.length === 0 ? (
                  <p className="text-center text-muted-foreground py-10">
                    {enrollments.length === 0 ? 'Chưa đăng ký học phần nào' : 'Không tìm thấy học phần'}
                  </p>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Mã HP</TableHead>
                        <TableHead>Tên học phần</TableHead>
                        <TableHead className="text-center">Tín chỉ</TableHead>
                        <TableHead>Lịch học</TableHead>
                        <TableHead>Phòng</TableHead>
                        <TableHead>Giảng viên</TableHead>
                        <TableHead>Trạng thái</TableHead>
                        <TableHead className="text-center">Thao tác</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {filtered.map((enrollment) => (
                        <TableRow key={enrollment.id}>
                          <TableCell className="font-medium">{enrollment.course_code}</TableCell>
                          <TableCell>{enrollment.course_name}</TableCell>
                          <TableCell className="text-center">{enrollment.credits}</TableCell>
                          <TableCell className="text-sm">{enrollment.schedule || '—'}</TableCell>
                          <TableCell>{enrollment.room || '—'}</TableCell>
                          <TableCell>{enrollment.lecturer_name || '—'}</TableCell>
                          <TableCell>
                            <span className="text-xs font-medium text-primary">{enrollment.status}</span>
                          </TableCell>
                          <TableCell className="text-center">
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-destructive hover:text-destructive"
                              disabled={cancelling === enrollment.id}
                              onClick={() => handleUnregister(enrollment)}
                            >
                              {cancelling === enrollment.id ? (
                                <Loader2 className="h-4 w-4 animate-spin" />
                              ) : (
                                <Trash2 className="h-4 w-4" />
                              )}
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
                {!loading && enrollments.length > 0 && (
                  <div className="mt-4 pt-4 border-t text-right">
                    <p className="text-lg font-semibold">
                      Tổng tín chỉ: <span className="text-primary">{totalCredits}</span>
                      <span className="text-sm text-muted-foreground ml-2">/ {MAX_CREDITS} tối đa</span>
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* TAB ĐĂNG KÝ MỚI */}
          <TabsContent value="register" className="mt-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Lớp học phần có thể đăng ký</CardTitle>
                <div className="relative w-64">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    placeholder="Tìm theo tên, mã HP..."
                    className="pl-9"
                    value={availSearch}
                    onChange={(e) => setAvailSearch(e.target.value)}
                  />
                </div>
              </CardHeader>
              <CardContent>
                {availLoading ? (
                  <div className="flex items-center justify-center py-10 text-muted-foreground">
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Đang tải...
                  </div>
                ) : filteredAvail.length === 0 ? (
                  <p className="text-center text-muted-foreground py-10">
                    {availSections.length === 0 ? 'Không có lớp học phần nào mở đăng ký' : 'Không tìm thấy kết quả'}
                  </p>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Mã HP</TableHead>
                        <TableHead>Tên học phần</TableHead>
                        <TableHead className="text-center">TC</TableHead>
                        <TableHead>Lịch</TableHead>
                        <TableHead>Phòng</TableHead>
                        <TableHead>Giảng viên</TableHead>
                        <TableHead className="text-center">Sĩ số</TableHead>
                        <TableHead className="text-center">Trạng thái</TableHead>
                        <TableHead className="text-center">Đăng ký</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {filteredAvail.map((sec) => {
                        const canRegister = sec.prereqs_met && !sec.has_conflict && sec.current_students < sec.max_students && totalCredits + sec.credits <= MAX_CREDITS;
                        return (
                          <TableRow key={sec.section_id} className={sec.has_conflict ? 'bg-yellow-50' : ''}>
                            <TableCell className="font-medium">{sec.course_code}</TableCell>
                            <TableCell>
                              <div>
                                <p>{sec.course_name}</p>
                                {sec.prerequisites.length > 0 && (
                                  <p className="text-xs text-muted-foreground">
                                    Tiên quyết: {sec.prerequisites.join(', ')}
                                  </p>
                                )}
                              </div>
                            </TableCell>
                            <TableCell className="text-center">{sec.credits}</TableCell>
                            <TableCell className="text-sm">{sec.schedule_text || '—'}</TableCell>
                            <TableCell>{sec.room || '—'}</TableCell>
                            <TableCell className="text-sm">{sec.lecturer_name || '—'}</TableCell>
                            <TableCell className="text-center">
                              <span className={sec.current_students >= sec.max_students ? 'text-destructive' : ''}>
                                {sec.current_students}/{sec.max_students}
                              </span>
                            </TableCell>
                            <TableCell className="text-center">
                              <div className="flex flex-col gap-1 items-center">
                                {!sec.prereqs_met && (
                                  <Badge variant="outline" className="text-xs bg-red-50 text-red-600 border-red-200">
                                    <Lock className="h-3 w-3 mr-1" />
                                    Chưa đủ TQ
                                  </Badge>
                                )}
                                {sec.has_conflict && (
                                  <Badge variant="outline" className="text-xs bg-yellow-50 text-yellow-700 border-yellow-200">
                                    <AlertTriangle className="h-3 w-3 mr-1" />
                                    Trùng lịch
                                  </Badge>
                                )}
                                {totalCredits + sec.credits > MAX_CREDITS && (
                                  <Badge variant="outline" className="text-xs bg-orange-50 text-orange-700 border-orange-200">
                                    Vượt TC
                                  </Badge>
                                )}
                                {canRegister && (
                                  <Badge variant="outline" className="text-xs bg-green-50 text-green-700 border-green-200">
                                    Có thể đăng ký
                                  </Badge>
                                )}
                              </div>
                            </TableCell>
                            <TableCell className="text-center">
                              <Button
                                size="sm"
                                disabled={!canRegister || registering === sec.section_id}
                                onClick={() => handleRegister(sec)}
                              >
                                {registering === sec.section_id ? (
                                  <Loader2 className="h-4 w-4 animate-spin" />
                                ) : (
                                  <Plus className="h-4 w-4" />
                                )}
                              </Button>
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </AppLayout>
  );
}
