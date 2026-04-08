import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Loader2, Sparkles, User, Lock, ArrowRight } from 'lucide-react';
import { toast } from 'sonner';
import heroCampus from '@/assets/hero-campus.jpg';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { login, user, isAuthenticated, loading } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (loading) return;
    if (!isAuthenticated || !user) return;

    const roleRoutes: Record<string, string> = {
      student: '/student/dashboard',
      lecturer: '/lecturer/dashboard',
      advisor: '/advisor/dashboard',
      staff: '/staff/dashboard',
      admin: '/admin/dashboard',
    };
    navigate(roleRoutes[user.role] || '/student/dashboard', { replace: true });
  }, [isAuthenticated, user, navigate]);

  // Wait for auth check to complete before deciding to redirect
  if (loading) return null;

  if (isAuthenticated && user) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!email || !password) {
      toast.error('Vui lòng nhập Email và Mật khẩu');
      return;
    }
    
    setIsLoading(true);
    try {
      // Pass a dummy role since the backend ignores it and fetches the actual role via /auth/me
      await login(email, password, 'student');
      toast.success('Đăng nhập thành công!');
    } catch (error: any) {
      console.error('Login error:', error);
      toast.error(error.message || 'Đăng nhập thất bại. Vui lòng kiểm tra lại thông tin.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="relative flex h-screen w-screen overflow-hidden bg-slate-950 font-body">
      {/* Left side - Hero section */}
      <div className="hidden lg:flex relative w-[60%] h-full overflow-hidden">
        <div className="absolute inset-0">
          <img
            src={heroCampus}
            alt="University campus"
            className="w-full h-full object-cover opacity-90 scale-105 transition-transform ease-out"
            style={{ transitionDuration: '18s' }}
          />
          <div className="absolute inset-0 bg-gradient-to-t from-slate-950/85 via-slate-900/40 to-transparent" />
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_18%_20%,rgba(59,130,246,0.28),transparent_40%)]" />
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_70%_70%,rgba(251,191,36,0.16),transparent_50%)]" />
        </div>

        <div className="relative z-10 flex flex-col justify-end p-20 h-full text-white">
          <div className="flex items-center gap-4 mb-10">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white/10 backdrop-blur-md border border-white/20 shadow-2xl">
              <Sparkles className="h-7 w-7 text-amber-300" />
            </div>
            <h1 className="text-4xl font-semibold tracking-tight font-display">
              EduConnect
            </h1>
          </div>
          <p className="text-xl text-slate-100/90 max-w-lg leading-relaxed">
            Nền tảng quản lý đào tạo thông minh tích hợp AI. Tinh gọn nghiệp vụ, nâng tầm trải nghiệm học tập.
          </p>
          <div className="mt-10 text-sm text-slate-300/70">
            © 2026 Bản quyền thuộc về EduConnect.
          </div>
        </div>
      </div>

      {/* Right side - Login form */}
      <div className="relative flex w-full lg:w-[40%] h-full items-center justify-center overflow-hidden bg-[#f7f8fb]">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_85%_12%,rgba(59,130,246,0.18),transparent_40%),radial-gradient(circle_at_15%_80%,rgba(251,191,36,0.2),transparent_38%)]" />
        <div className="absolute -right-24 top-24 h-64 w-64 rounded-full border border-amber-200/40" />
        <div className="absolute -left-32 bottom-20 h-72 w-72 rounded-full border border-sky-200/40" />
        <div className="absolute left-0 top-1/2 -translate-y-1/2 h-64 w-64 rounded-full bg-amber-200/30 blur-3xl opacity-70" />

        <div className="relative z-10 w-full max-w-[440px] px-6 flex flex-col items-center">
          <div className="mb-10 text-center w-full">
            <div className="lg:hidden flex justify-center mb-6">
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-amber-500 to-orange-600 shadow-xl">
                <Sparkles className="h-8 w-8 text-white" />
              </div>
            </div>
            <h2 className="text-4xl font-semibold tracking-tight text-slate-900 font-display">Chào mừng trở lại</h2>
            <p className="mt-3 text-sm text-slate-500 leading-relaxed">
              Đăng nhập để tiếp tục phiên làm việc của bạn
            </p>
          </div>

          <div className="w-full mx-auto rounded-2xl border border-white/70 bg-white/70 p-8 shadow-[0_30px_80px_rgba(15,23,42,0.12),0_12px_26px_rgba(30,41,59,0.10)] backdrop-blur-[15px]">
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="space-y-5">
                <div className="space-y-2">
                  <Label htmlFor="email" className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">Email</Label>
                  <div className="relative group">
                    <User className="absolute left-3 top-3.5 h-4 w-4 text-slate-400/80 pointer-events-none z-10" strokeWidth={1.5} />
                    <Input
                      id="email"
                      type="email"
                      placeholder="name@edu.vn"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      className="pl-10 h-12 bg-white/80 border-slate-200 focus:border-amber-500 focus:ring-amber-500/20 shadow-sm rounded-xl transition-all duration-300 group-focus-within:translate-y-[-1px]"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="password" className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">Mật khẩu</Label>
                    <a href="#" className="text-xs font-semibold text-amber-700 hover:text-amber-600 transition-colors">
                      Quên mật khẩu?
                    </a>
                  </div>
                  <div className="relative group">
                    <Lock className="absolute left-3 top-3.5 h-4 w-4 text-slate-400/80 pointer-events-none z-10" strokeWidth={1.5} />
                    <Input
                      id="password"
                      type="password"
                      placeholder="••••••••"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="pl-10 h-12 bg-white/80 border-slate-200 focus:border-amber-500 focus:ring-amber-500/20 shadow-sm rounded-xl transition-all duration-300 group-focus-within:translate-y-[-1px]"
                    />
                  </div>
                </div>
              </div>

              <Button
                type="submit"
                disabled={isLoading}
                className="w-full h-12 text-base font-semibold bg-amber-600 hover:bg-amber-500 text-white shadow-[0_18px_36px_rgba(245,158,11,0.22)] rounded-xl transition-all hover:-translate-y-0.5 active:translate-y-[1px] flex items-center justify-center group"
              >
                {isLoading ? (
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                ) : (
                  <>
                    Hoàn tất đăng nhập
                    <ArrowRight className="ml-2 h-5 w-5 opacity-80 group-hover:translate-x-1 transition-transform" />
                  </>
                )}
              </Button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
