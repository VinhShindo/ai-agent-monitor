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
  User, Mail, Phone, BookOpen, Award, Edit2, Save, Loader2, GraduationCap, Building, 
  Upload, Lock, History, CheckCircle, XCircle, Monitor, Shield, Key
} from 'lucide-react';
import { useState, useEffect, useRef } from 'react';
import { toast } from 'sonner';
import { lecturerService, type LecturerProfile as ProfileData } from '@/services';
import { api } from '@/lib/api';

interface LoginRecord {
  id: number;
  ip_address: string;
  user_agent: string;
  login_at: string;
  status: string;
}

export default function LecturerProfile() {
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);
  const [avatarUploading, setAvatarUploading] = useState(false);
  const avatarInputRef = useRef<HTMLInputElement>(null);

  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    email: '',
    phone: '',
    department: '',
    title: '',
    specialization: '',
  });

  // Change password
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [changingPassword, setChangingPassword] = useState(false);

  // Login history
  const [loginHistory, setLoginHistory] = useState<LoginRecord[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const data = await lecturerService.getProfile();
        setProfile(data);
        setFormData({
          email: data.email || '',
          phone: data.phone || '',
          department: data.department || '',
          title: data.title || '',
          specialization: data.specialization || '',
        });
        // Fetch avatar + login history in parallel
        const [meData, historyData] = await Promise.all([
          api.get<{ avatar_url?: string }>('/auth/me').catch(() => ({})),
          api.get<LoginRecord[]>('/auth/login-history').catch(() => []),
        ]);
        if (meData && 'avatar_url' in meData && meData.avatar_url) {
          setAvatarUrl(meData.avatar_url as string);
        }
        setLoginHistory(historyData as LoginRecord[]);
      } catch (error) {
        console.error('Error fetching profile:', error);
        toast.error('Không thể tải thông tin hồ sơ');
      } finally {
        setLoading(false);
      }
    };
    fetchProfile();
  }, []);

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith('image/')) {
      toast.error('Chỉ chấp nhận file ảnh');
      return;
    }
    setAvatarUploading(true);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api.postFormData<{ avatar_url: string }>('/auth/upload-avatar', form);
      setAvatarUrl(res.avatar_url);
      if (profile) setProfile({...profile, avatar_url: res.avatar_url});
      toast.success('Ảnh đại diện đã được cập nhật');
    } catch {
      toast.error('Không thể upload ảnh');
    } finally {
      setAvatarUploading(false);
      if (avatarInputRef.current) avatarInputRef.current.value = '';
    }
  };

  const handleChangePassword = async () => {
    if (!oldPassword || !newPassword || !confirmPassword) {
      toast.error('Vui lòng điền đầy đủ thông tin');
      return;
    }
    if (newPassword !== confirmPassword) {
      toast.error('Mật khẩu mới không khớp');
      return;
    }
    if (newPassword.length < 6) {
      toast.error('Mật khẩu mới phải ít nhất 6 ký tự');
      return;
    }
    setChangingPassword(true);
    try {
      await api.put('/auth/change-password', { old_password: oldPassword, new_password: newPassword });
      toast.success('Đổi mật khẩu thành công!');
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : 'Đổi mật khẩu thất bại');
    } finally {
      setChangingPassword(false);
    }
  };

  const handleSave = async () => {
    try {
      await lecturerService.updateProfile(formData);
      setProfile(prev => prev ? { ...prev, ...formData } : prev);
      toast.success('Cập nhật thông tin thành công!');
      setIsEditing(false);
    } catch {
      toast.error('Không thể cập nhật thông tin');
    }
  };

  if (loading) {
     return (
       <AppLayout title="Hồ sơ giảng viên">
         <div className="flex items-center justify-center h-[60vh]">
           <Loader2 className="h-10 w-10 animate-spin text-primary" />
         </div>
       </AppLayout>
     );
  }

  const getInitials = (name?: string) => {
    return name?.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase() || 'GV';
  };

  return (
    <AppLayout title="Hồ sơ giảng viên" subtitle="Quản lý thông tin giảng dạy và tài khoản">
       <div className="space-y-6 animate-in fade-in duration-500">
          
          {/* Header Banner */}
          <div className="relative rounded-xl overflow-hidden bg-white shadow-sm border border-slate-100 dark:bg-slate-950 dark:border-slate-800">
             <div className="h-32 bg-gradient-to-r from-emerald-600 via-teal-600 to-cyan-600 relative">
                <div className="absolute inset-0 bg-[url('/grid-pattern.svg')] opacity-10"></div>
             </div>
             
             <div className="px-6 pb-6 pt-0 relative flex flex-col sm:flex-row items-center sm:items-end -mt-12 sm:-mt-10 gap-6">
                <div className="relative group">
                   <div className="h-28 w-28 rounded-full ring-4 ring-white dark:ring-slate-950 bg-white dark:bg-slate-900 shadow-md flex items-center justify-center overflow-hidden">
                      <Avatar className="h-28 w-28">
                         <AvatarImage src={avatarUrl || profile?.avatar_url} />
                         <AvatarFallback className="bg-slate-100 text-slate-600 text-3xl font-bold">
                            {getInitials(profile?.full_name)}
                         </AvatarFallback>
                      </Avatar>
                   </div>
                   <div className="absolute bottom-0 right-0 p-1 bg-white rounded-full shadow-sm cursor-pointer hover:bg-slate-100 transition-colors" onClick={() => avatarInputRef.current?.click()}>
                      <Upload className="h-4 w-4 text-slate-600" />
                   </div>
                   <input 
                      type="file" 
                      ref={avatarInputRef} 
                      className="hidden" 
                      accept="image/*"
                      onChange={handleAvatarChange}
                   />
                </div>
                
                <div className="flex-1 text-center sm:text-left space-y-1 pb-2">
                   <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">{profile?.full_name}</h1>
                   <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2 text-sm text-muted-foreground">
                      <span className="flex items-center gap-1">
                         <Badge variant="outline" className="bg-slate-50">{profile?.lecturer_code}</Badge>
                      </span>
                      <span className="hidden sm:inline">•</span>
                       <span className="flex items-center gap-1">
                         <Building className="h-3.5 w-3.5" />
                         {profile?.department || 'Chưa cập nhật khoa'}
                      </span>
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
             {/* Left side info */}
             <div className="lg:col-span-4 space-y-6">
                <Card className="border-slate-200 dark:border-slate-800 shadow-sm">
                   <CardHeader className="bg-slate-50 dark:bg-slate-900/50 pb-4">
                      <CardTitle className="text-base font-medium flex items-center gap-2">
                         <User className="h-4 w-4 text-emerald-600" />
                         Thông tin chuyên môn
                      </CardTitle>
                   </CardHeader>
                   <CardContent className="pt-4 grid gap-4">
                      <div className="flex items-center gap-3 p-2">
                         <div className="h-9 w-9 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center">
                            <Award className="h-4 w-4" />
                         </div>
                         <div className="flex-1">
                            <p className="text-xs text-muted-foreground">Học vị</p>
                            <p className="font-medium">{profile?.title || 'Chưa cập nhật'}</p>
                         </div>
                      </div>
                      <Separator />
                      <div className="flex items-center gap-3 p-2">
                         <div className="h-9 w-9 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center">
                            <BookOpen className="h-4 w-4" />
                         </div>
                         <div className="flex-1">
                            <p className="text-xs text-muted-foreground">Chuyên môn</p>
                            <p className="font-medium">{profile?.specialization || 'Chưa cập nhật'}</p>
                         </div>
                      </div>
                      <Separator />
                      <div className="flex items-center gap-3 p-2">
                         <div className="h-9 w-9 rounded-full bg-purple-100 text-purple-600 flex items-center justify-center">
                            <Building className="h-4 w-4" />
                         </div>
                         <div className="flex-1">
                            <p className="text-xs text-muted-foreground">Khoa/Phòng ban</p>
                            <p className="font-medium">{profile?.department || 'Chưa cập nhật'}</p>
                         </div>
                      </div>
                   </CardContent>
                </Card>
             </div>

             {/* Right side Tabs */}
             <div className="lg:col-span-8">
                <Tabs defaultValue="info">
                   <TabsList className="grid w-full grid-cols-2 mb-4">
                      <TabsTrigger value="info">Thông tin cá nhân</TabsTrigger>
                      <TabsTrigger value="security">Bảo mật & Tài khoản</TabsTrigger>
                   </TabsList>
                   
                   <TabsContent value="info" className="space-y-4 animate-in slide-in-from-bottom-2">
                      <Card>
                         <CardHeader>
                            <CardTitle>Chi tiết liên hệ</CardTitle>
                            <CardDescription>Thông tin liên hệ của giảng viên</CardDescription>
                         </CardHeader>
                         <CardContent className="space-y-4">
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                               <div className="space-y-2">
                                  <Label>Email</Label>
                                  <div className="relative">
                                     <Mail className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                                     <Input value={formData.email} onChange={(e) => setFormData({...formData, email: e.target.value})} disabled={!isEditing} className="pl-9" />
                                  </div>
                               </div>
                               <div className="space-y-2">
                                  <Label>Số điện thoại</Label>
                                  <div className="relative">
                                     <Phone className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                                     <Input value={formData.phone} onChange={(e) => setFormData({...formData, phone: e.target.value})} disabled={!isEditing} className="pl-9" />
                                  </div>
                               </div>
                               <div className="space-y-2">
                                  <Label>Học vị</Label>
                                  <div className="relative">
                                     <Award className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                                     <Input value={formData.title} onChange={(e) => setFormData({...formData, title: e.target.value})} disabled={!isEditing} className="pl-9" />
                                  </div>
                               </div>
                               <div className="space-y-2">
                                  <Label>Chuyên ngành</Label>
                                  <div className="relative">
                                     <BookOpen className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                                     <Input value={formData.specialization} onChange={(e) => setFormData({...formData, specialization: e.target.value})} disabled={!isEditing} className="pl-9" />
                                  </div>
                               </div>
                            </div>
                         </CardContent>
                      </Card>
                   </TabsContent>

                   <TabsContent value="security" className="space-y-4 animate-in slide-in-from-bottom-2">
                      <Card>
                         <CardHeader>
                            <CardTitle className="flex items-center gap-2">
                               <Lock className="h-5 w-5 text-amber-500" />
                               Đổi mật khẩu
                            </CardTitle>
                            <CardDescription>Thay đổi mật khẩu đăng nhập hệ thống</CardDescription>
                         </CardHeader>
                         <CardContent className="space-y-4">
                            <div className="space-y-2">
                               <Label>Mật khẩu hiện tại</Label>
                               <Input type="password" value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} />
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                               <div className="space-y-2">
                                  <Label>Mật khẩu mới</Label>
                                  <Input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
                               </div>
                               <div className="space-y-2">
                                  <Label>Xác nhận mật khẩu</Label>
                                  <Input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
                               </div>
                            </div>
                            <div className="flex justify-end pt-2">
                               <Button onClick={handleChangePassword} disabled={changingPassword}>
                                  {changingPassword && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                                  Cập nhật mật khẩu
                               </Button>
                            </div>
                         </CardContent>
                      </Card>

                      <Card>
                         <CardHeader>
                            <CardTitle className="flex items-center gap-2">
                               <History className="h-5 w-5 text-blue-500" />
                               Lịch sử đăng nhập
                            </CardTitle>
                         </CardHeader>
                         <CardContent>
                            <div className="space-y-4">
                               {loginHistory.length === 0 ? (
                                  <p className="text-sm text-muted-foreground text-center py-4">Chưa có lịch sử đăng nhập</p>
                               ) : (
                                  <div className="space-y-3">
                                     {loginHistory.slice(0, 5).map((record) => (
                                        <div key={record.id} className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-900 rounded-lg border border-slate-100 dark:border-slate-800">
                                           <div className="flex items-center gap-3">
                                              {record.user_agent.toLowerCase().includes('mobile') ? (
                                                 <div className="h-8 w-8 rounded bg-slate-200 flex items-center justify-center">
                                                    <BookOpen className="h-4 w-4" /> 
                                                 </div>
                                              ) : (
                                                 <div className="h-8 w-8 rounded bg-slate-200 flex items-center justify-center">
                                                    <Monitor className="h-4 w-4" />
                                                 </div>
                                              )}
                                              <div>
                                                 <p className="text-sm font-medium">{record.ip_address}</p>
                                                 <p className="text-xs text-muted-foreground" title={record.user_agent}>
                                                    {record.user_agent.slice(0, 30)}...
                                                 </p>
                                              </div>
                                           </div>
                                           <div className="text-right">
                                              <Badge variant={record.status === 'success' ? 'default' : 'destructive'} className="mb-1">
                                                 {record.status === 'success' ? 'Thành công' : 'Thất bại'}
                                              </Badge>
                                              <p className="text-xs text-muted-foreground">
                                                 {new Date(record.login_at).toLocaleString('vi-VN')}
                                              </p>
                                           </div>
                                        </div>
                                     ))}
                                  </div>
                               )}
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
