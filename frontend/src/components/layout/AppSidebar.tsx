import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { UserRole } from '@/types/auth';
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarHeader,
  SidebarFooter,
} from '@/components/ui/sidebar';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
  DropdownMenuLabel,
} from '@/components/ui/dropdown-menu';
import {
  Home,
  User,
  Bell,
  BookOpen,
  Calendar,
  GraduationCap,
  CreditCard,
  FileText,
  Bot,
  History,
  Users,
  ClipboardList,
  BarChart3,
  Settings,
  Database,
  Shield,
  Activity,
  LogOut,
  ChevronUp,
  Clock,
  CheckSquare,
  Building,
  Layers,
  BookMarked,
  Lock,
  ListTodo,
  Target,
  Network,
  Sparkles,
  Cpu,
  MessageCircle,
  Trophy,
  Medal,
  Star,
  Mic,
  MessageSquareText,
  Zap,
} from 'lucide-react';
import Logo from '@/assets/DN.webp';

interface NavItem {
  title: string;
  url: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface NavGroup {
  label: string;
  items: NavItem[];
}

const navigationConfig: Record<UserRole, NavGroup[]> = {
  student: [
    {
      label: 'Tổng quan',
      items: [
        { title: 'Dashboard', url: '/student/dashboard', icon: Home },
        { title: 'Hồ sơ cá nhân', url: '/student/profile', icon: User },
        { title: 'Thông báo', url: '/student/notifications', icon: Bell },
      ],
    },
    {
      label: 'Học tập',
      items: [
        { title: 'Chương trình đào tạo', url: '/student/curriculum', icon: BookOpen },
        { title: 'Sơ đồ môn học', url: '/student/roadmap', icon: Network },
        { title: 'Lộ trình học tập', url: '/student/study-plan', icon: Calendar },
        { title: 'Đăng ký học phần', url: '/student/enrollments', icon: ClipboardList },
        { title: 'Thời khóa biểu', url: '/student/timetable', icon: Clock },
        { title: 'Kết quả học tập', url: '/student/grades', icon: GraduationCap },
        { title: 'Điểm danh', url: '/student/attendance', icon: CheckSquare },
      ],
    },
    {
      label: 'Tài chính',
      items: [
        { title: 'Học phí', url: '/student/finance', icon: CreditCard },
        { title: 'Lịch sử giao dịch', url: '/student/finance-history', icon: History },
      ],
    },
    {
      label: 'Hỗ trợ',
      items: [
        { title: 'Tài liệu', url: '/student/documents', icon: FileText },
        { title: 'System Docs', url: '/docs', icon: BookOpen },
        { title: 'EduConnectX Classroom', url: '/openmaic', icon: Bot },
        { title: 'AI Cố vấn', url: '/student/ai-advisor', icon: Bot },
        { title: 'Dự báo học tập AI', url: '/student/academic-prediction', icon: BarChart3 },
        { title: 'Trò chuyện AI (Voice)', url: '/voice-chat', icon: Mic },
        { title: 'Lịch sử tư vấn', url: '/student/advising-history', icon: History },
      ],
    },
    {
      label: 'Cộng đồng',
      items: [
        { title: 'Social Chat', url: '/social', icon: MessageCircle },
        { title: 'Bài kiểm tra Quiz', url: '/student/quiz', icon: Trophy },
        { title: 'Bảng xếp hạng', url: '/student/ranking', icon: Medal },
        { title: 'Đánh giá môn học', url: '/student/feedback', icon: Star },
      ],
    },
    {
      label: 'AI Agent',
      items: [
        { title: 'Mục tiêu học tập', url: '/student/goals', icon: Target },
        { title: 'Đối soát CTĐT', url: '/student/degree-audit', icon: Target },
        { title: 'AI Tasks', url: '/student/tasks', icon: ListTodo },
        { title: 'Agent Panel', url: '/student/agent-panel', icon: Sparkles },
      ],
    },
  ],
  lecturer: [
    {
      label: 'Tổng quan',
      items: [
        { title: 'Dashboard', url: '/lecturer/dashboard', icon: Home },
        { title: 'Thông báo', url: '/lecturer/notifications', icon: Bell },
      ],
    },
    {
      label: 'Giảng dạy',
      items: [
        { title: 'Thời khóa biểu', url: '/lecturer/timetable', icon: Clock },
        { title: 'Lớp học phần', url: '/lecturer/sections', icon: BookOpen },
        { title: 'Danh sách sinh viên', url: '/lecturer/section-students', icon: Users },
        { title: 'Điểm danh', url: '/lecturer/attendance', icon: CheckSquare },
        { title: 'Nhập điểm', url: '/lecturer/grades', icon: GraduationCap },
        { title: 'Thống kê', url: '/lecturer/statistics', icon: BarChart3 },
        { title: 'Quiz AI', url: '/lecturer/quiz', icon: Trophy },
        { title: 'Phản hồi môn học', url: '/lecturer/feedback', icon: Star },
      ],
    },
    {
      label: 'Hỗ trợ',
      items: [
        { title: 'Tài liệu', url: '/lecturer/documents', icon: FileText },
        { title: 'System Docs', url: '/docs', icon: BookOpen },
        { title: 'EduConnectX Classroom', url: '/openmaic', icon: Bot },
        { title: 'AI Trợ giảng', url: '/lecturer/ai-assistant', icon: Bot },
        { title: 'Dự báo học tập AI', url: '/lecturer/academic-prediction', icon: BarChart3 },
        { title: 'Quản lý Zalo', url: '/lecturer/zalo', icon: MessageSquareText },
        { title: 'Trò chuyện AI (Voice)', url: '/voice-chat', icon: Mic },
      ],
    },
    {
      label: 'Cá nhân',
      items: [
        { title: 'Hồ sơ', url: '/lecturer/profile', icon: User },
      ],
    },
    {
      label: 'Cộng đồng',
      items: [
        { title: 'Social Chat', url: '/social', icon: MessageCircle },
      ],
    },
    {
      label: 'AI Agent',
      items: [
        { title: 'Agent Panel', url: '/lecturer/agent-panel', icon: Sparkles },
      ],
    },
  ],
  advisor: [
    {
      label: 'Tổng quan',
      items: [
        { title: 'Dashboard', url: '/advisor/dashboard', icon: Home },
        { title: 'Thông báo', url: '/advisor/notifications', icon: Bell },
      ],
    },
    {
      label: 'Quản lý lớp',
      items: [
        { title: 'Lớp hành chính', url: '/advisor/classes', icon: Building },
        { title: 'Danh sách sinh viên', url: '/advisor/students', icon: Users },
      ],
    },
    {
      label: 'Tư vấn',
      items: [
        { title: 'Ghi nhận tư vấn', url: '/advisor/advising-session', icon: ClipboardList },
        { title: 'Lịch sử tư vấn', url: '/advisor/advising-history', icon: History },
        { title: 'Thống kê lớp', url: '/advisor/statistics', icon: BarChart3 },
        { title: 'System Docs', url: '/docs', icon: BookOpen },
        { title: 'EduConnectX Classroom', url: '/openmaic', icon: Bot },
        { title: 'AI Phân tích', url: '/advisor/ai-support', icon: Bot },
        { title: 'Dự báo học tập AI', url: '/advisor/academic-prediction', icon: BarChart3 },
      ],
    },
    {
      label: 'Báo cáo & Hỗ trợ',
      items: [
        { title: 'SV nguy cơ', url: '/advisor/at-risk', icon: BarChart3 },
        { title: 'Bảng điểm lớp', url: '/advisor/class-grades', icon: GraduationCap },
        { title: 'Gửi lời khuyên', url: '/advisor/recommendations', icon: Bell },
        { title: 'Lịch tư vấn', url: '/advisor/schedule', icon: Calendar },
      ],
    },
    {
      label: 'Cộng đồng',
      items: [
        { title: 'Social Chat', url: '/social', icon: MessageCircle },
      ],
    },
    {
      label: 'AI Agent',
      items: [
        { title: 'Agent Panel', url: '/advisor/agent-panel', icon: Sparkles },
      ],
    },
    {
      label: 'Cá nhân',
      items: [
        { title: 'Hồ sơ', url: '/advisor/profile', icon: User },
      ],
    },
  ],
  staff: [
    {
      label: 'Tổng quan',
      items: [
        { title: 'Dashboard', url: '/staff/dashboard', icon: Home },
        { title: 'Thông báo', url: '/staff/notifications', icon: Bell },
      ],
    },
    {
      label: 'Danh mục',
      items: [
        { title: 'Khóa học', url: '/staff/cohorts', icon: Layers },
        { title: 'Ngành học', url: '/staff/majors', icon: BookMarked },
        { title: 'Khóa - Ngành', url: '/staff/cohort-majors', icon: Building },
        { title: 'Môn học', url: '/staff/courses', icon: BookOpen },
        { title: 'Môn tiên quyết', url: '/staff/course-prerequisites', icon: ClipboardList },
        { title: 'Chương trình đào tạo', url: '/staff/curriculum', icon: FileText },
        { title: 'Học kỳ', url: '/staff/terms', icon: Calendar },
      ],
    },
    {
      label: 'Đào tạo',
      items: [
        { title: 'Lớp học phần', url: '/staff/course-sections', icon: ClipboardList },
        { title: 'Phân công giảng viên', url: '/staff/assign-lecturer', icon: Users },
        { title: 'Lớp hành chính', url: '/staff/class-admin', icon: Building },
      ],
    },
    {
      label: 'Tài chính',
      items: [
        { title: 'Tổng hợp học phí', url: '/staff/finance-summary', icon: CreditCard },
        { title: 'Giao dịch', url: '/staff/finance-transactions', icon: History },
      ],
    },
    {
      label: 'Tài liệu & Báo cáo',
      items: [
        { title: 'Tài liệu', url: '/staff/documents', icon: FileText },
        { title: 'System Docs', url: '/docs', icon: BookOpen },
        { title: 'EduConnectX Classroom', url: '/openmaic', icon: Bot },
        { title: 'Báo cáo', url: '/staff/reports', icon: BarChart3 },
        { title: 'Thống kê toàn trường', url: '/staff/statistics', icon: Activity },
        { title: 'Phân tích', url: '/staff/analytics', icon: Activity },
        { title: 'AI Analytics', url: '/staff/ai-analytics', icon: Bot },
        { title: 'Dự báo học tập AI', url: '/staff/academic-prediction', icon: BarChart3 },
      ],
    },
    {
      label: 'Cá nhân',
      items: [
        { title: 'Hồ sơ', url: '/staff/profile', icon: User },
      ],
    },
    {
      label: 'Cộng đồng',
      items: [
        { title: 'Social Chat', url: '/social', icon: MessageCircle },
      ],
    },
  ],
  admin: [
    {
      label: 'Hệ thống',
      items: [
        { title: 'Dashboard', url: '/admin/dashboard', icon: Home },
        { title: 'Người dùng', url: '/admin/users', icon: Users },
        { title: 'Phân quyền', url: '/admin/roles', icon: Shield },
        { title: 'System Docs', url: '/docs', icon: BookOpen },
        { title: 'EduConnectX Classroom', url: '/openmaic', icon: Bot },
        { title: 'Cấu hình', url: '/admin/system-config', icon: Settings },
      ],
    },
    {
      label: 'Dữ liệu',
      items: [
        { title: 'Import dữ liệu', url: '/admin/data-import', icon: Database },
        { title: 'Vector Index', url: '/admin/vector-index', icon: Layers },
      ],
    },
    {
      label: 'Giám sát',
      items: [
        { title: 'AI Logs', url: '/admin/ai-logs', icon: Bot },
        { title: 'Monitoring', url: '/admin/monitoring', icon: Activity },
        { title: 'Theo dõi Agent', url: '/admin/agent-monitoring', icon: Zap },
      ],
    },
    {
      label: 'AI Agent',
      items: [
        { title: 'Governance', url: '/admin/agent-panel', icon: Sparkles },
        { title: 'AI Settings', url: '/admin/ai-settings', icon: Cpu },
      ],
    },
    {
      label: 'Cá nhân',
      items: [
        { title: 'Hồ sơ', url: '/admin/profile', icon: User },
      ],
    },
    {
      label: 'Cộng đồng',
      items: [
        { title: 'Social Chat', url: '/social', icon: MessageCircle },
      ],
    },
  ],
};

const roleLabels: Record<UserRole, string> = {
  student: 'Sinh viên',
  lecturer: 'Giảng viên',
  advisor: 'Cố vấn học tập',
  staff: 'Giáo vụ',
  admin: 'Quản trị viên',
};

const roleIcons: Record<UserRole, React.ComponentType<{ className?: string }>> = {
  student: User,
  lecturer: GraduationCap,
  advisor: Users,
  staff: Building,
  admin: Shield,
};

export function AppSidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  if (!user) return null;

  const navGroups = navigationConfig[user.role];

  return (
    <Sidebar>
      <SidebarHeader className="border-b border-sidebar-border p-4">
        <div className="flex items-center gap-3">
          <img
            src={Logo}
            alt="EduConnect logo"
            className="h-10 w-10 object-contain"
          />
          <div>
            <h1 className="font-semibold text-sidebar-foreground">EduConnect</h1>
            <p className="text-xs text-muted-foreground">{roleLabels[user.role]}</p>
          </div>
        </div>
      </SidebarHeader>

      <SidebarContent>
        {navGroups.map((group) => (
          <SidebarGroup key={group.label}>
            <SidebarGroupLabel>{group.label}</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {group.items.map((item) => (
                  <SidebarMenuItem key={item.url}>
                    <SidebarMenuButton
                      asChild
                      isActive={location.pathname === item.url}
                    >
                      <a href={item.url} onClick={(e) => { e.preventDefault(); navigate(item.url); }}>
                        <item.icon className="h-4 w-4" />
                        <span>{item.title}</span>
                      </a>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        ))}
      </SidebarContent>

      <SidebarFooter className="border-t border-sidebar-border p-4">
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="w-full justify-start gap-3 px-2">
              <Avatar className="h-8 w-8">
                <AvatarFallback className="bg-primary text-primary-foreground text-sm">
                  {user.name.split(' ').map(n => n[0]).join('').slice(0, 2)}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 text-left">
                <p className="text-sm font-medium truncate">{user.name}</p>
                <p className="text-xs text-muted-foreground truncate">{user.email}</p>
              </div>
              <ChevronUp className="h-4 w-4 text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel>
              <div className="flex items-center gap-2 text-sm font-semibold">
                {(() => {
                  const Icon = roleIcons[user.role];
                  return <Icon className="h-4 w-4 text-primary" />;
                })()}
                {roleLabels[user.role]}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Vai trò hiện tại
              </p>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => navigate('/change-password')}>
              <Lock className="mr-2 h-4 w-4" />
              Đổi mật khẩu
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => { logout(); navigate('/login'); }}>
              <LogOut className="mr-2 h-4 w-4" />
              Đăng xuất
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </SidebarFooter>
    </Sidebar>
  );
}
