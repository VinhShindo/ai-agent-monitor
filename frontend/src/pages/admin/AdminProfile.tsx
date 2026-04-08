import { useEffect, useRef, useState } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { toast } from 'sonner';
import { authService, type UserProfile } from '@/services';
import { api } from '@/lib/api';
import {
  User, Mail, Phone, Shield, Lock, History, CheckCircle, XCircle, Monitor, Upload, Loader2, Save, Key, Building, BookOpen
} from 'lucide-react';

interface LoginRecord {
  id: number;
  ip_address: string;
  user_agent: string;
  login_at: string;
  status: string;
}

export default function AdminProfile() {
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);
  const [avatarUploading, setAvatarUploading] = useState(false);
  const avatarInputRef = useRef<HTMLInputElement>(null);

  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [changingPassword, setChangingPassword] = useState(false);

  const [loginHistory, setLoginHistory] = useState<LoginRecord[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const data = await authService.getProfile();
        setProfile(data);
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
      await authService.changePassword(oldPassword, newPassword);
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

  if (loading) {
    return (
      <AppLayout title="Hồ sơ cá nhân">
        <div className="flex items-center justify-center h-[60vh]">
          <Loader2 className="h-10 w-10 animate-spin text-primary" />
        </div>
      </AppLayout>
    );
  }

  const initials = profile?.full_name
    ? profile.full_name.split(' ').map((n) => n[0]).join('').slice(0, 2).toUpperCase()
    : 'QP';

  return (
    <AppLayout title="Hồ sơ quản trị viên" subtitle="Thông tin tài khoản hệ thống">
       <div className="space-y-6 animate-in fade-in duration-500">
        
        {/* Header Banner */}
        <div className="relative rounded-xl overflow-hidden bg-white shadow-sm border border-slate-100 dark:bg-slate-950 dark:border-slate-800">
             <div className="h-32 bg-gradient-to-r from-slate-900 via-slate-800 to-slate-900 relative">
                <div className="absolute inset-0 bg-[url('/grid-pattern.svg')] opacity-10"></div>
             </div>
             
             <div className="px-6 pb-6 pt-0 relative flex flex-col sm:flex-row items-center sm:items-end -mt-12 sm:-mt-10 gap-6">
                <div className="relative group">
                   <div className="h-28 w-28 rounded-full ring-4 ring-white dark:ring-slate-950 bg-white dark:bg-slate-900 shadow-md flex items-center justify-center overflow-hidden">
                      <Avatar className="h-28 w-28">
                         <AvatarImage src={avatarUrl || undefined} />
                         <AvatarFallback className="bg-slate-950 text-white text-3xl font-bold">
                            {initials}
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
                      <Badge className="bg-slate-900 text-white hover:bg-slate-800 border-none">
                        Quản trị hệ thống
                      </Badge>
                      <span className="hidden sm:inline">•</span>
                       <span className="flex items-center gap-1">
                         <Mail className="h-3.5 w-3.5" />
                         {profile?.email}
                      </span>
                   </div>
                </div>
             </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
             {/* Left side info */}
             <div className="lg:col-span-4 space-y-6">
                <Card className="border-slate-200 dark:border-slate-800 shadow-sm">
                   <CardHeader className="bg-slate-50 dark:bg-slate-900/50 pb-4">
                      <CardTitle className="text-base font-medium flex items-center gap-2">
                         <Shield className="h-4 w-4 text-slate-900 dark:text-slate-100" />
                         Quyền hạn
                      </CardTitle>
                   </CardHeader>
                   <CardContent className="pt-4 grid gap-4">
                      <div className="flex items-center gap-3 p-2">
                         <div className="h-9 w-9 rounded-full bg-slate-100 text-slate-900 flex items-center justify-center">
                            <Key className="h-4 w-4" />
                         </div>
                         <div className="flex-1">
                            <p className="text-xs text-muted-foreground">Cấp độ truy cập</p>
                            <p className="font-medium text-red-600">Full Access (Root)</p>
                         </div>
                      </div>
                      <Separator />
                      <div className="flex items-center gap-3 p-2">
                         <div className="h-9 w-9 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center">
                            <Shield className="h-4 w-4" />
                         </div>
                         <div className="flex-1">
                            <p className="text-xs text-muted-foreground">Trạng thái bảo mật</p>
                            <div className="flex items-center gap-1 text-green-600 font-medium">
                              <CheckCircle className="h-3 w-3" /> Đã xác thực
                            </div>
                         </div>
                      </div>
                   </CardContent>
                </Card>
             </div>

             {/* Right side Tabs */}
             <div className="lg:col-span-8">
                <Tabs defaultValue="info">
                   <TabsList className="grid w-full grid-cols-2 mb-4">
                      <TabsTrigger value="info">Thông tin chung</TabsTrigger>
                      <TabsTrigger value="security">Bảo mật & Tài khoản</TabsTrigger>
                   </TabsList>
                   
                   <TabsContent value="info" className="space-y-4 animate-in slide-in-from-bottom-2">
                      <Card>
                         <CardHeader>
                            <CardTitle>Thông tin cá nhân</CardTitle>
                            <CardDescription>Thông tin cơ bản của tài khoản</CardDescription>
                         </CardHeader>
                         <CardContent className="space-y-4">
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                               <div className="space-y-2">
                                  <Label>Họ và tên</Label>
                                  <div className="relative">
                                     <User className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                                     <Input value={profile?.full_name} disabled className="pl-9 bg-slate-50" />
                                  </div>
                               </div>
                               <div className="space-y-2">
                                  <Label>Email</Label>
                                  <div className="relative">
                                     <Mail className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                                     <Input value={profile?.email} disabled className="pl-9 bg-slate-50" />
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
