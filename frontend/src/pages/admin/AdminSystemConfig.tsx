import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Settings, Bell, Shield, Save, Loader2 } from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import { adminService } from '@/services/admin.service';
import type { SystemConfig } from '@/services/admin.service';

export default function AdminSystemConfig() {
  const [config, setConfig] = useState<SystemConfig>({
    app_name: 'Student Advisor System',
    maintenance_mode: false,
    max_enrollments_per_term: 8,
    registration_enabled: true,
    ai_enabled: true,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const fetchConfig = useCallback(async () => {
    try {
      const data = await adminService.getSystemConfig();
      setConfig(data);
    } catch {
      toast.error('Không thể tải cấu hình hệ thống');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchConfig(); }, [fetchConfig]);

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await adminService.updateSystemConfig(config);
      setConfig(updated);
      toast.success('Đã lưu cấu hình hệ thống');
    } catch {
      toast.error('Lưu cấu hình thất bại');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <AppLayout title="Cấu hình hệ thống" subtitle="Thiết lập các tham số hệ thống">
        <div className="flex items-center justify-center py-20 text-muted-foreground">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" />Đang tải...
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Cấu hình hệ thống" subtitle="Thiết lập các tham số hệ thống">
      <div className="space-y-6 max-w-4xl">
        <Card>
          <CardHeader><CardTitle className="flex items-center gap-2"><Settings className="h-5 w-5" />Cài đặt chung</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-2">
              <Label>Tên ứng dụng</Label>
              <Input value={config.app_name} onChange={(e) => setConfig({ ...config, app_name: e.target.value })} />
            </div>
            <div className="grid gap-2">
              <Label>Số học phần tối đa / học kỳ</Label>
              <Input type="number" value={config.max_enrollments_per_term} onChange={(e) => setConfig({ ...config, max_enrollments_per_term: Number(e.target.value) })} />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle className="flex items-center gap-2"><Bell className="h-5 w-5" />Tính năng hệ thống</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">Cho phép đăng ký tài khoản</p>
                <p className="text-sm text-muted-foreground">Sinh viên/giảng viên có thể tự đăng ký</p>
              </div>
              <Switch checked={config.registration_enabled} onCheckedChange={(v) => setConfig({ ...config, registration_enabled: v })} />
            </div>
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">Bật tính năng AI</p>
                <p className="text-sm text-muted-foreground">Cho phép sử dụng AI trong toàn hệ thống</p>
              </div>
              <Switch checked={config.ai_enabled} onCheckedChange={(v) => setConfig({ ...config, ai_enabled: v })} />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle className="flex items-center gap-2"><Shield className="h-5 w-5" />Bảo trì</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">Chế độ bảo trì</p>
                <p className="text-sm text-muted-foreground">Khi bật, chỉ admin mới truy cập được hệ thống</p>
              </div>
              <Switch checked={config.maintenance_mode} onCheckedChange={(v) => setConfig({ ...config, maintenance_mode: v })} />
            </div>
          </CardContent>
        </Card>

        <Button className="w-full" onClick={handleSave} disabled={saving}>
          {saving ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Save className="h-4 w-4 mr-2" />}
          Lưu cấu hình
        </Button>
      </div>
    </AppLayout>
  );
}
