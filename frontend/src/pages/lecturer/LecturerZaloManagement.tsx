import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Loader2, Users, MessageSquare, Calendar, Plus } from 'lucide-react';
import { zaloService, ZaloGroup, ZaloStats } from '@/services/zalo.service';
import { useToast } from '@/hooks/use-toast';

export default function LecturerZaloManagement() {
  const [groups, setGroups] = useState<ZaloGroup[]>([]);
  const [stats, setStats] = useState<ZaloStats | null>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const { toast } = useToast();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      console.log('Loading Zalo data...');
      setLoading(true);
      const [groupsData, statsData] = await Promise.all([
        zaloService.getGroups(),
        zaloService.getStats()
      ]);
      console.log('Groups data:', groupsData);
      console.log('Stats data:', statsData);
      setGroups(groupsData);
      setStats(statsData);
    } catch (error: any) {
      console.error('Load data error:', error);
      toast({
        title: 'Lỗi',
        description: error.response?.data?.detail || error.message || 'Không thể tải dữ liệu',
        variant: 'destructive'
      });
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin" />
      </div>
    );
  }

  return (
    <AppLayout 
      title="Quản lý Zalo" 
      subtitle="Quản lý nhóm Zalo, chat và lịch hẹn với sinh viên"
      action={
        <Button onClick={() => navigate('/lecturer/ai-assistant')}>
          <Plus className="h-4 w-4 mr-2" />
          Tạo nhóm mới
        </Button>
      }
    >
      <div className="space-y-6">

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          <Card className="border-l-4 border-l-blue-500 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">Tổng nhóm</CardTitle>
              <div className="h-10 w-10 rounded-full bg-blue-100 dark:bg-blue-900/20 flex items-center justify-center">
                <Users className="h-5 w-5 text-blue-600 dark:text-blue-400" />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-blue-600 dark:text-blue-400">{stats.total_groups}</div>
              <p className="text-xs text-muted-foreground mt-1">Nhóm Zalo đang hoạt động</p>
            </CardContent>
          </Card>

          <Card className="border-l-4 border-l-green-500 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">Thành viên</CardTitle>
              <div className="h-10 w-10 rounded-full bg-green-100 dark:bg-green-900/20 flex items-center justify-center">
                <Users className="h-5 w-5 text-green-600 dark:text-green-400" />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-green-600 dark:text-green-400">{stats.total_members}</div>
              <p className="text-xs text-muted-foreground mt-1">Sinh viên trong các nhóm</p>
            </CardContent>
          </Card>

          <Card className="border-l-4 border-l-purple-500 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">Tin nhắn</CardTitle>
              <div className="h-10 w-10 rounded-full bg-purple-100 dark:bg-purple-900/20 flex items-center justify-center">
                <MessageSquare className="h-5 w-5 text-purple-600 dark:text-purple-400" />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-purple-600 dark:text-purple-400">{stats.total_messages}</div>
              <p className="text-xs text-muted-foreground mt-1">Tin nhắn đã trao đổi</p>
            </CardContent>
          </Card>

          <Card className="border-l-4 border-l-orange-500 shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">Sự kiện</CardTitle>
              <div className="h-10 w-10 rounded-full bg-orange-100 dark:bg-orange-900/20 flex items-center justify-center">
                <Calendar className="h-5 w-5 text-orange-600 dark:text-orange-400" />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-orange-600 dark:text-orange-400">{stats.upcoming_events}</div>
              <p className="text-xs text-muted-foreground mt-1">Lịch hẹn sắp tới</p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Groups List */}
      <div>
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold">Danh sách nhóm Zalo</h2>
            <p className="text-sm text-muted-foreground mt-1">
              {groups.length > 0 ? `${groups.length} nhóm đang hoạt động` : 'Chưa có nhóm nào'}
            </p>
          </div>
        </div>
        
        {!groups || groups.length === 0 ? (
          <Card className="border-dashed border-2">
            <CardContent className="flex flex-col items-center justify-center py-16">
              <div className="h-20 w-20 rounded-full bg-muted flex items-center justify-center mb-4">
                <Users className="h-10 w-10 text-muted-foreground" />
              </div>
              <h3 className="text-lg font-semibold mb-2">Chưa có nhóm Zalo nào</h3>
              <p className="text-muted-foreground mb-6 text-center max-w-md">
                Tạo nhóm Zalo đầu tiên để bắt đầu quản lý lớp học và trao đổi với sinh viên
              </p>
              <Button onClick={() => navigate('/lecturer/ai-assistant')} size="lg">
                <Plus className="h-5 w-5 mr-2" />
                Tạo nhóm đầu tiên
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
            {groups.map((group) => (
              <Card
                key={group.id}
                className="group cursor-pointer hover:shadow-xl hover:scale-[1.02] transition-all duration-300 border-2 hover:border-primary/50 overflow-hidden"
                onClick={() => navigate(`/lecturer/zalo/${group.id}`)}
              >
                <div className="h-2 bg-gradient-to-r from-blue-500 via-purple-500 to-pink-500" />
                <CardHeader className="pb-4">
                  <div className="flex justify-between items-start gap-3">
                    <div className="flex-1 min-w-0">
                      <CardTitle className="text-xl mb-2 line-clamp-2 group-hover:text-primary transition-colors">
                        {group.name}
                      </CardTitle>
                      <div className="flex flex-wrap gap-2 mt-3">
                        {group.course_code && (
                          <Badge variant="default" className="font-medium">
                            {group.course_code}
                          </Badge>
                        )}
                        <Badge variant="secondary" className="font-medium">
                          {group.class_code}
                        </Badge>
                      </div>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  {group.description && (
                    <p className="text-sm text-muted-foreground line-clamp-2 leading-relaxed">
                      {group.description}
                    </p>
                  )}
                  
                  <div className="flex items-center justify-between pt-3 border-t">
                    <div className="flex items-center gap-2 text-sm font-medium">
                      <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center">
                        <Users className="h-4 w-4 text-primary" />
                      </div>
                      <span className="text-foreground">{group.member_count} thành viên</span>
                    </div>
                    
                    <div className="text-xs text-muted-foreground">
                      {new Date(group.created_at).toLocaleDateString('vi-VN', {
                        day: '2-digit',
                        month: '2-digit',
                        year: 'numeric'
                      })}
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
      </div>
    </AppLayout>
  );
}
