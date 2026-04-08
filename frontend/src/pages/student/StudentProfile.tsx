import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  User, Mail, Phone, MapPin, Calendar, BookOpen, Award, Edit2, Save, Loader2, Star, 
  GraduationCap, School, FileText, CheckCircle2, Clock, XCircle 
} from 'lucide-react';
import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { studentService, StudentProfile as ProfileData, type Attendance } from '@/services';

export default function StudentProfile() {
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [attendanceRate, setAttendanceRate] = useState<number | null>(null);
  const [attendanceStats, setAttendanceStats] = useState({ present: 0, late: 0, absent: 0, total: 0 });
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    email: '',
    phone: '',
    address: '',
  });

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const data = await studentService.getProfile();
        setProfile(data);
        setFormData({
          email: data.email || '',
          phone: data.phone || '',
          address: data.address || '',
        });
        
        // Tính tỉ lệ chuyên cần
        try {
          const attendance = await studentService.getAttendance();
          const total = attendance.length;
          const present = attendance.filter((a: Attendance) => a.status === 'present').length;
          const late = attendance.filter((a: Attendance) => a.status === 'late').length;
          const absent = attendance.filter((a: Attendance) => a.status === 'absent').length;
          
          setAttendanceStats({ present, late, absent, total });
          
          if (total > 0) {
            setAttendanceRate(Math.round((present + late) / total * 100));
          }
        } catch { /* không bắt buộc */ }
      } catch (error) {
        console.error('Error fetching profile:', error);
        toast.error('Không thể tải thông tin hồ sơ');
      } finally {
        setLoading(false);
      }
    };
    fetchProfile();
  }, []);

  const handleSave = async () => {
    try {
      await studentService.updateProfile(formData);
      toast.success('Cập nhật thông tin thành công!');
      setIsEditing(false);
      // Refresh data optionally
      if (profile) {
        setProfile({ ...profile, ...formData });
      }
    } catch (error) {
      toast.error('Không thể cập nhật thông tin');
    }
  };

  if (loading) {
    return (
      <AppLayout title="Hồ sơ cá nhân">
        <div className="flex items-center justify-center h-[60vh]">
          <Loader2 className="h-10 w-10 animate-spin text-primary" />
        </div>
      </AppLayout>
    );
  }

  const getInitials = (name?: string) => {
    return name?.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase() || 'SV';
  };

  return (
    <AppLayout title="Hồ sơ sinh viên" subtitle="Quản lý thông tin và thành tích học tập">
      <div className="space-y-6 animate-in fade-in duration-500">
        
        {/* Header Banner Section */}
        <div className="relative rounded-xl overflow-hidden bg-white shadow-sm border border-slate-100 dark:bg-slate-950 dark:border-slate-800">
          <div className="h-32 bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 relative">
            <div className="absolute inset-0 bg-[url('/grid-pattern.svg')] opacity-10"></div>
          </div>
          
          <div className="px-6 pb-6 pt-0 relative flex flex-col sm:flex-row items-center sm:items-end -mt-12 sm:-mt-10 gap-6">
            <div className="relative">
              <div className="h-28 w-28 rounded-full ring-4 ring-white dark:ring-slate-950 bg-white dark:bg-slate-900 shadow-md flex items-center justify-center overflow-hidden">
                <Avatar className="h-28 w-28">
                  <AvatarImage src={profile?.avatar_url} />
                  <AvatarFallback className="bg-slate-100 text-slate-600 text-3xl font-bold">
                    {getInitials(profile?.full_name)}
                  </AvatarFallback>
                </Avatar>
              </div>
              {attendanceRate !== null && attendanceRate >= 95 && (
                  <div className="absolute bottom-1 right-1 bg-amber-400 text-white p-1 rounded-full shadow-sm ring-2 ring-white" title="Sinh viên xuất sắc">
                    <Star className="h-5 w-5 fill-current" />
                  </div>
              )}
            </div>
            
            <div className="flex-1 text-center sm:text-left space-y-1 pb-2">
              <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">{profile?.full_name}</h1>
              <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2 text-sm text-muted-foreground">
                <span className="flex items-center gap-1">
                  <FileText className="h-3.5 w-3.5" />
                  {profile?.student_code}
                </span>
                <span className="hidden sm:inline">•</span>
                <span className="flex items-center gap-1">
                  <School className="h-3.5 w-3.5" />
                  {profile?.class_name || 'Chưa phân lớp'}
                </span>
                <span className="hidden sm:inline">•</span>
                 <Badge variant={profile?.enrollment_status === 'enrolled' ? 'default' : 'secondary'} className="h-5">
                    {profile?.enrollment_status === 'enrolled' ? 'Đang học' : profile?.enrollment_status}
                 </Badge>
              </div>
            </div>

            <div className="flex gap-2 pb-2">
              <Button onClick={() => isEditing ? handleSave() : setIsEditing(true)}>
                {isEditing ? (
                  <>
                    <Save className="h-4 w-4 mr-2" /> Lưu
                  </>
                ) : (
                  <>
                    <Edit2 className="h-4 w-4 mr-2" /> Chỉnh sửa
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          
          {/* Left Column: Quick Stats & Contact */}
          <div className="lg:col-span-4 space-y-6">
            <Card className="overflow-hidden border-slate-200 dark:border-slate-800 shadow-sm">
              <CardHeader className="bg-slate-50 dark:bg-slate-900/50 pb-4">
                <CardTitle className="text-base font-medium flex items-center gap-2">
                  <GraduationCap className="h-4 w-4 text-primary" />
                  Thông tin học tập
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-4 grid gap-4">
                <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-100 dark:border-slate-800">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center">
                      <BookOpen className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground font-medium">Ngành học</p>
                      <p className="text-sm font-semibold truncate max-w-[160px]" title={profile?.major_name}>{profile?.major_name}</p>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-100 dark:border-slate-800">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-full bg-purple-100 text-purple-600 flex items-center justify-center">
                      <Calendar className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground font-medium">Khóa học</p>
                      <p className="text-sm font-semibold">{profile?.cohort_code}</p>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-100 dark:border-slate-800">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-full bg-amber-100 text-amber-600 flex items-center justify-center">
                      <Award className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground font-medium">GPA Tích lũy</p>
                      <p className="text-sm font-semibold">{profile?.gpa_4?.toFixed(2) || '0.00'} <span className="text-xs font-normal text-muted-foreground">/ 4.0</span></p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="overflow-hidden border-slate-200 dark:border-slate-800 shadow-sm">
               <CardHeader className="bg-slate-50 dark:bg-slate-900/50 pb-4">
                <CardTitle className="text-base font-medium flex items-center gap-2">
                  <Clock className="h-4 w-4 text-green-600" />
                  Thống kê chuyên cần
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-6">
                <div className="flex flex-col items-center justify-center mb-6">
                   <div className="relative h-32 w-32 flex items-center justify-center">
                      <svg className="h-full w-full -rotate-90" viewBox="0 0 36 36">
                        <path className="text-slate-100" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="currentColor" strokeWidth="3" />
                        <path className="text-green-500 transition-all duration-1000 ease-out" strokeDasharray={`${attendanceRate || 0}, 100`} d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="currentColor" strokeWidth="3" />
                      </svg>
                      <div className="absolute flex flex-col items-center">
                         <span className="text-2xl font-bold text-slate-900 dark:text-white">{attendanceRate || 0}%</span>
                         <span className="text-xs text-muted-foreground">Tỉ lệ</span>
                      </div>
                   </div>
                </div>
                
                <div className="grid grid-cols-3 gap-2 text-center text-sm">
                   <div className="p-2 rounded bg-green-50 text-green-700">
                      <div className="font-bold text-lg">{attendanceStats.present}</div>
                      <div className="text-xs opacity-80">Có mặt</div>
                   </div>
                   <div className="p-2 rounded bg-amber-50 text-amber-700">
                      <div className="font-bold text-lg">{attendanceStats.late}</div>
                      <div className="text-xs opacity-80">Đi muộn</div>
                   </div>
                   <div className="p-2 rounded bg-red-50 text-red-700">
                      <div className="font-bold text-lg">{attendanceStats.absent}</div>
                      <div className="text-xs opacity-80">Vắng</div>
                   </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Right Column: Detailed Info Tabs */}
          <div className="lg:col-span-8">
            <Tabs defaultValue="personal" className="w-full">
              <TabsList className="grid w-full grid-cols-2 mb-4 bg-slate-100 dark:bg-slate-800 p-1 rounded-lg">
                <TabsTrigger value="personal" className="rounded-md data-[state=active]:bg-white data-[state=active]:dark:bg-slate-900 data-[state=active]:shadow-sm">Thông tin cá nhân</TabsTrigger>
                <TabsTrigger value="guardian" className="rounded-md data-[state=active]:bg-white data-[state=active]:dark:bg-slate-900 data-[state=active]:shadow-sm">Liên hệ & Gia đình</TabsTrigger>
              </TabsList>

              <TabsContent value="personal" className="space-y-4 animate-in slide-in-from-bottom-2 duration-300">
                <Card className="border-slate-200 dark:border-slate-800 shadow-sm">
                  <CardHeader>
                    <CardTitle>Chi tiết liên hệ</CardTitle>
                    <CardDescription>Thông tin liên lạc chính của sinh viên</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="space-y-2">
                        <Label htmlFor="email">Email sinh viên</Label>
                        <div className="relative">
                          <Mail className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input 
                            id="email" 
                            className="pl-9" 
                            value={formData.email} 
                            onChange={(e) => setFormData({...formData, email: e.target.value})}
                            disabled={!isEditing} 
                          />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="phone">Số điện thoại</Label>
                        <div className="relative">
                          <Phone className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input 
                            id="phone" 
                            className="pl-9" 
                            value={formData.phone} 
                            onChange={(e) => setFormData({...formData, phone: e.target.value})}
                            disabled={!isEditing} 
                          />
                        </div>
                      </div>
                      <div className="space-y-2 md:col-span-2">
                        <Label htmlFor="address">Địa chỉ thường trú</Label>
                        <div className="relative">
                          <MapPin className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input 
                            id="address" 
                            className="pl-9" 
                            value={formData.address} 
                            onChange={(e) => setFormData({...formData, address: e.target.value})}
                            disabled={!isEditing} 
                          />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <Label>Ngày sinh</Label>
                        <div className="relative">
                          <Calendar className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input className="pl-9 bg-slate-50 dark:bg-slate-900" value={profile?.date_of_birth ? new Date(profile.date_of_birth).toLocaleDateString('vi-VN') : ''} disabled />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <Label>Giới tính</Label>
                        <div className="relative">
                          <User className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input className="pl-9 bg-slate-50 dark:bg-slate-900" value={profile?.gender === 'M' ? 'Nam' : profile?.gender === 'F' ? 'Nữ' : 'Khác'} disabled />
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>

              <TabsContent value="guardian" className="space-y-4 animate-in slide-in-from-bottom-2 duration-300">
                <Card className="border-slate-200 dark:border-slate-800 shadow-sm">
                  <CardHeader>
                     <CardTitle>Thông tin phụ huynh</CardTitle>
                     <CardDescription>Người liên hệ trong trường hợp khẩn cấp</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                     <div className="p-4 rounded-lg bg-orange-50 border border-orange-100 text-orange-800 text-sm flex items-center gap-2">
                        <Star className="h-4 w-4" />
                        <span>Thông tin này được đồng bộ từ hệ thống đào tạo. Vui lòng liên hệ phòng Công tác sinh viên nếu cần thay đổi.</span>
                     </div>
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
