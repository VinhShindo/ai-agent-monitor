import { useState, useEffect, useCallback } from 'react';
import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { adminService } from '@/services/admin.service';
import { toast } from 'sonner';
import {
    Cpu, Key, Zap, Brain, Plus, Trash2, TestTube,
    Check, X, Loader2, RefreshCw, ExternalLink,
    ChevronDown, Shield, Sparkles, Eye, EyeOff, Save
} from 'lucide-react';

interface PlatformModel {
    id: string;
    name: string;
    provider: string;
    tier: string;
}

interface Platform {
    name: string;
    description: string;
    base_url: string;
    key_prefix: string;
    docs_url: string;
    models: {
        free: PlatformModel[];
        paid: PlatformModel[];
    };
}

interface AISettings {
    active_platform: string;
    platforms: Record<string, Platform>;
    current_config: {
        api_keys_count: number;
        api_keys_masked: string[];
        api_keys_details?: { masked: string; provider: string }[];
        fast_model: string;
        deep_model: string;
        fast_fallbacks: string[];
        deep_fallbacks: string[];
        total_requests_made: number;
    };
}

export default function AdminAISettings() {
    const [settings, setSettings] = useState<AISettings | null>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [activePlatform, setActivePlatform] = useState('openrouter');
    const [newKey, setNewKey] = useState('');
    const [showNewKey, setShowNewKey] = useState(false);
    const [testingKey, setTestingKey] = useState<string | null>(null);
    const [testResults, setTestResults] = useState<Record<string, { valid: boolean; message: string }>>({});
    const [apiKeys, setApiKeys] = useState<string[]>([]);
    const [fastModel, setFastModel] = useState('');
    const [deepModel, setDeepModel] = useState('');
    const [hasChanges, setHasChanges] = useState(false);

    const loadSettings = useCallback(async () => {
        try {
            setLoading(true);
            const data = await adminService.getAISettings();
            setSettings(data);
            setActivePlatform(data.active_platform);
            setFastModel(data.current_config.fast_model);
            setDeepModel(data.current_config.deep_model);
        } catch (err) {
            toast.error('Không thể tải cấu hình AI');
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => { loadSettings(); }, [loadSettings]);

    // Track changes automatically
    useEffect(() => {
        if (!settings) return;
        const keysChanged = apiKeys.length > 0;
        const platformChanged = activePlatform !== settings.active_platform;
        const fastChanged = fastModel !== settings.current_config.fast_model;
        const deepChanged = deepModel !== settings.current_config.deep_model;

        setHasChanges(keysChanged || platformChanged || fastChanged || deepChanged);
    }, [activePlatform, fastModel, deepModel, apiKeys, settings]);

    const handleTestKey = async (key: string) => {
        setTestingKey(key);
        try {
            const result = await adminService.testAIKey(activePlatform, key);
            setTestResults(prev => ({ ...prev, [key]: result }));
            if (result.valid) {
                toast.success(result.message);
            } else {
                toast.error(result.message);
            }
        } catch {
            setTestResults(prev => ({ ...prev, [key]: { valid: false, message: 'Lỗi kết nối' } }));
            toast.error('Lỗi khi test key');
        } finally {
            setTestingKey(null);
        }
    };

    const handleAddKey = () => {
        if (!newKey.trim()) return;
        if (apiKeys.includes(newKey.trim())) {
            toast.error('Key này đã tồn tại');
            return;
        }
        setApiKeys(prev => [...prev, newKey.trim()]);
        setNewKey('');
        setHasChanges(true);
        toast.success('Đã thêm key (nhấn Lưu để áp dụng)');
    };

    const handleRemoveKey = (index: number) => {
        setApiKeys(prev => prev.filter((_, i) => i !== index));
        setHasChanges(true);
    };

    const handleSave = async () => {
        setSaving(true);
        try {
            const updateData: any = {};
            if (activePlatform) updateData.active_platform = activePlatform;
            if (apiKeys.length > 0) updateData.api_keys = apiKeys;
            if (fastModel) updateData.fast_model = fastModel;
            if (deepModel) updateData.deep_model = deepModel;

            const result = await adminService.updateAISettings(updateData);
            toast.success(result.message || 'Đã lưu cấu hình');
            setHasChanges(false);
            loadSettings();
        } catch {
            toast.error('Không thể lưu cấu hình');
        } finally {
            setSaving(false);
        }
    };

    if (loading || !settings) {
        return (
            <AppLayout title="AI Settings" subtitle="Cấu hình nền tảng AI">
                <div className="flex items-center justify-center h-96">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                </div>
            </AppLayout>
        );
    }

    const currentPlatform = settings.platforms[activePlatform];
    const allModels = [
        ...(currentPlatform?.models.free || []).map(m => ({ ...m, isFree: true })),
        ...(currentPlatform?.models.paid || []).map(m => ({ ...m, isFree: false }))
    ];

    return (
        <AppLayout title="AI Settings" subtitle="Quản lý nền tảng AI, models và API keys">
            <div className="space-y-6 max-w-5xl">

                {/* Platform Selector */}
                <Card className="border-primary/20 shadow-lg">
                    <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                            <Cpu className="h-5 w-5 text-primary" />
                            Chọn nền tảng AI
                        </CardTitle>
                        <CardDescription>
                            Chọn nhà cung cấp AI cho hệ thống cố vấn
                        </CardDescription>
                    </CardHeader>
                    <CardContent>
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            {Object.entries(settings.platforms).map(([key, platform]) => (
                                <button
                                    key={key}
                                    onClick={() => setActivePlatform(key)}
                                    className={`relative p-4 rounded-xl border-2 transition-all duration-300 text-left
                    ${activePlatform === key
                                            ? 'border-primary bg-primary/5 shadow-lg shadow-primary/10 scale-[1.02]'
                                            : 'border-border hover:border-primary/40 hover:bg-muted/50'
                                        }`}
                                >
                                    {activePlatform === key && (
                                        <div className="absolute top-2 right-2">
                                            <Badge variant="default" className="text-xs px-1.5 py-0.5">
                                                <Check className="h-3 w-3 mr-1" />Đang dùng
                                            </Badge>
                                        </div>
                                    )}
                                    <div className="flex items-center gap-3 mb-2">
                                        <div className={`p-2 rounded-lg ${activePlatform === key ? 'bg-primary/10' : 'bg-muted'}`}>
                                            {key === 'openrouter' && <Sparkles className="h-5 w-5 text-purple-500" />}
                                            {key === 'groq' && <Zap className="h-5 w-5 text-orange-500" />}
                                            {key === 'gemini' && <Brain className="h-5 w-5 text-blue-500" />}
                                        </div>
                                        <div>
                                            <h3 className="font-semibold">{platform.name}</h3>
                                        </div>
                                    </div>
                                    <p className="text-sm text-muted-foreground mt-1">{platform.description}</p>
                                    <div className="flex items-center gap-2 mt-3">
                                        <Badge variant="secondary" className="text-xs">
                                            {platform.models.free.length} free
                                        </Badge>
                                        {platform.models.paid.length > 0 && (
                                            <Badge variant="outline" className="text-xs">
                                                {platform.models.paid.length} paid
                                            </Badge>
                                        )}
                                    </div>
                                </button>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Status Overview */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <Card>
                        <CardContent className="pt-6">
                            <div className="flex items-center gap-3">
                                <div className="p-3 rounded-xl bg-green-500/10">
                                    <Key className="h-5 w-5 text-green-500" />
                                </div>
                                <div>
                                    <p className="text-2xl font-bold">{settings.current_config.api_keys_count}</p>
                                    <p className="text-sm text-muted-foreground">API Keys</p>
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardContent className="pt-6">
                            <div className="flex items-center gap-3">
                                <div className="p-3 rounded-xl bg-blue-500/10">
                                    <Zap className="h-5 w-5 text-blue-500" />
                                </div>
                                <div>
                                    <p className="text-2xl font-bold">{settings.current_config.total_requests_made}</p>
                                    <p className="text-sm text-muted-foreground">Requests đã gửi</p>
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardContent className="pt-6">
                            <div className="flex items-center gap-3">
                                <div className="p-3 rounded-xl bg-purple-500/10">
                                    <Brain className="h-5 w-5 text-purple-500" />
                                </div>
                                <div>
                                    <p className="text-sm font-medium truncate max-w-[180px]" title={settings.current_config.fast_model}>
                                        {settings.current_config.fast_model.split('/').pop()?.replace(':free', '') || '-'}
                                    </p>
                                    <p className="text-sm text-muted-foreground">Model chính</p>
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                </div>

                {/* API Keys Management */}
                <Card className="border-amber-500/20">
                    <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                            <Key className="h-5 w-5 text-amber-500" />
                            API Keys — {currentPlatform?.name}
                        </CardTitle>
                        <CardDescription className="flex items-center gap-2">
                            Quản lý API keys (hệ thống xoay vòng tự động)
                            <a
                                href={currentPlatform?.docs_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-primary hover:underline inline-flex items-center gap-1"
                            >
                                Lấy key <ExternalLink className="h-3 w-3" />
                            </a>
                        </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        {/* Existing keys with provider info */}
                        {(settings.current_config.api_keys_details || settings.current_config.api_keys_masked.map(k => ({ masked: k, provider: 'Unknown' }))).map((detail, index) => (
                            <div
                                key={index}
                                className="flex items-center gap-3 p-3 rounded-lg bg-muted/50 border border-border/50"
                            >
                                <div className="p-1.5 rounded-md bg-amber-500/10">
                                    <Shield className="h-4 w-4 text-amber-500" />
                                </div>
                                <code className="flex-1 text-sm font-mono text-muted-foreground">
                                    {detail.masked}
                                </code>
                                <Badge variant="outline" className="text-xs mr-2">
                                    {detail.provider}
                                </Badge>
                                {(detail.provider === 'Groq' || detail.provider === 'OpenRouter') ? (
                                    <Badge className={`text-xs ${detail.provider === 'Groq' ? 'bg-orange-500/10 text-orange-600' : 'bg-purple-500/10 text-purple-600'}`}>
                                        {detail.provider}
                                    </Badge>
                                ) : null}
                                <Badge variant="secondary" className="text-xs">
                                    Key {index + 1}
                                </Badge>
                                {testResults[detail.masked] && (
                                    <Badge variant={testResults[detail.masked].valid ? 'default' : 'destructive'} className="text-xs">
                                        {testResults[detail.masked].valid ? <Check className="h-3 w-3 mr-1" /> : <X className="h-3 w-3 mr-1" />}
                                        {testResults[detail.masked].valid ? 'OK' : 'Lỗi'}
                                    </Badge>
                                )}
                            </div>
                        ))}

                        {/* New keys added but not saved */}
                        {apiKeys.map((key, index) => (
                            <div
                                key={`new-${index}`}
                                className="flex items-center gap-3 p-3 rounded-lg bg-green-500/5 border border-green-500/20"
                            >
                                <div className="p-1.5 rounded-md bg-green-500/10">
                                    <Plus className="h-4 w-4 text-green-500" />
                                </div>
                                <code className="flex-1 text-sm font-mono text-muted-foreground">
                                    {'•'.repeat(Math.max(0, key.length - 8))}{key.slice(-8)}
                                </code>
                                <Badge className="text-xs bg-green-500/10 text-green-600 border-green-500/20">Mới</Badge>
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => handleTestKey(key)}
                                    disabled={testingKey === key}
                                    className="h-7 px-2"
                                >
                                    {testingKey === key ? <Loader2 className="h-3 w-3 animate-spin" /> : <TestTube className="h-3 w-3" />}
                                </Button>
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => handleRemoveKey(index)}
                                    className="h-7 px-2 text-destructive hover:text-destructive"
                                >
                                    <Trash2 className="h-3 w-3" />
                                </Button>
                                {testResults[key] && (
                                    <Badge variant={testResults[key].valid ? 'default' : 'destructive'} className="text-xs">
                                        {testResults[key].message}
                                    </Badge>
                                )}
                            </div>
                        ))}

                        {/* Add new key */}
                        <div className="flex gap-3 pt-2">
                            <div className="relative flex-1">
                                <Input
                                    type={showNewKey ? 'text' : 'password'}
                                    placeholder={`Nhập API key (bắt đầu bằng ${currentPlatform?.key_prefix || ''}...)`}
                                    value={newKey}
                                    onChange={(e) => setNewKey(e.target.value)}
                                    onKeyDown={(e) => e.key === 'Enter' && handleAddKey()}
                                    className="pr-10 font-mono text-sm"
                                />
                                {newKey && (
                                    <div className="absolute top-1/2 -translate-y-1/2 right-12 z-10">
                                        {newKey.trim().startsWith('gsk_') && <Badge className="bg-orange-500 text-xs">Groq</Badge>}
                                        {newKey.trim().startsWith('sk-or-') && <Badge className="bg-purple-500 text-xs">OpenRouter</Badge>}
                                    </div>
                                )}
                                <button
                                    type="button"
                                    onClick={() => setShowNewKey(!showNewKey)}
                                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                                >
                                    {showNewKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                                </button>
                            </div>
                            <Button onClick={handleAddKey} disabled={!newKey.trim()}>
                                <Plus className="h-4 w-4 mr-1" /> Thêm
                            </Button>
                            {newKey.trim() && (
                                <Button
                                    variant="outline"
                                    onClick={() => handleTestKey(newKey.trim())}
                                    disabled={testingKey === newKey.trim()}
                                >
                                    {testingKey === newKey.trim()
                                        ? <Loader2 className="h-4 w-4 animate-spin mr-1" />
                                        : <TestTube className="h-4 w-4 mr-1" />
                                    }
                                    Test
                                </Button>
                            )}
                        </div>
                    </CardContent>
                </Card>

                {/* Model Configuration */}
                <Card>
                    <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                            <Brain className="h-5 w-5 text-blue-500" />
                            Cấu hình Models
                        </CardTitle>
                        <CardDescription>
                            Chọn model chính cho từng mục đích sử dụng
                        </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-6">
                        {/* Fast Model */}
                        <div className="space-y-2">
                            <Label className="flex items-center gap-2">
                                <Zap className="h-4 w-4 text-yellow-500" />
                                Model nhanh (trả lời, agent, chat)
                            </Label>
                            <select
                                value={fastModel}
                                onChange={(e) => { setFastModel(e.target.value); setHasChanges(true); }}
                                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                            >
                                {allModels.filter(m => m.tier === 'fast').map(m => (
                                    <option key={m.id} value={m.id}>
                                        {m.name} ({m.provider}) {m.isFree ? '— Miễn phí' : '— Trả phí'}
                                    </option>
                                ))}
                            </select>
                            <p className="text-xs text-muted-foreground">
                                Dùng cho: ReAct Agent, câu trả lời, hội thoại thường
                            </p>
                        </div>

                        {/* Deep Model */}
                        <div className="space-y-2">
                            <Label className="flex items-center gap-2">
                                <Brain className="h-4 w-4 text-purple-500" />
                                Model sâu (phân tích phức tạp)
                            </Label>
                            <select
                                value={deepModel}
                                onChange={(e) => { setDeepModel(e.target.value); setHasChanges(true); }}
                                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                            >
                                {allModels.map(m => (
                                    <option key={m.id} value={m.id}>
                                        {m.name} ({m.provider}) {m.isFree ? '— Miễn phí' : '— Trả phí'}
                                    </option>
                                ))}
                            </select>
                            <p className="text-xs text-muted-foreground">
                                Dùng cho: phân tích xu hướng, dự đoán GPA, tư vấn nâng cao
                            </p>
                        </div>

                        {/* Current Fallback Models */}
                        <div className="space-y-2">
                            <Label className="text-muted-foreground">Models dự phòng hiện tại (tự động chuyển khi model chính lỗi)</Label>
                            <div className="flex flex-wrap gap-2">
                                {settings.current_config.fast_fallbacks.map((m, i) => (
                                    <Badge key={i} variant="outline" className="font-mono text-xs">
                                        {m.split('/').pop()?.replace(':free', '') || m}
                                    </Badge>
                                ))}
                            </div>
                        </div>
                    </CardContent>
                </Card>

                {/* Available Models Reference */}
                <Card>
                    <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                            <Sparkles className="h-5 w-5 text-emerald-500" />
                            Danh sách models — {currentPlatform?.name}
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                                <thead>
                                    <tr className="border-b">
                                        <th className="text-left py-2 px-3 font-medium text-muted-foreground">Model</th>
                                        <th className="text-left py-2 px-3 font-medium text-muted-foreground">Provider</th>
                                        <th className="text-left py-2 px-3 font-medium text-muted-foreground">Tier</th>
                                        <th className="text-left py-2 px-3 font-medium text-muted-foreground">Giá</th>
                                        <th className="text-left py-2 px-3 font-medium text-muted-foreground">ID</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {currentPlatform?.models.free.map((m) => (
                                        <tr key={m.id} className="border-b border-border/50 hover:bg-muted/50 transition-colors">
                                            <td className="py-2.5 px-3 font-medium">{m.name}</td>
                                            <td className="py-2.5 px-3 text-muted-foreground">{m.provider}</td>
                                            <td className="py-2.5 px-3">
                                                <Badge variant={m.tier === 'fast' ? 'default' : 'secondary'} className="text-xs">
                                                    {m.tier === 'fast' ? (
                                                        <><Zap className="h-3 w-3 mr-1" /> Fast</>
                                                    ) : (
                                                        <><Brain className="h-3 w-3 mr-1" /> Deep</>
                                                    )}
                                                </Badge>
                                            </td>
                                            <td className="py-2.5 px-3">
                                                <Badge className="text-xs bg-green-500/10 text-green-600 border-green-500/20">
                                                    Miễn phí
                                                </Badge>
                                            </td>
                                            <td className="py-2.5 px-3">
                                                <code className="text-xs text-muted-foreground bg-muted px-2 py-0.5 rounded">{m.id}</code>
                                            </td>
                                        </tr>
                                    ))}
                                    {currentPlatform?.models.paid.map((m) => (
                                        <tr key={m.id} className="border-b border-border/50 hover:bg-muted/50 transition-colors">
                                            <td className="py-2.5 px-3 font-medium">{m.name}</td>
                                            <td className="py-2.5 px-3 text-muted-foreground">{m.provider}</td>
                                            <td className="py-2.5 px-3">
                                                <Badge variant={m.tier === 'fast' ? 'default' : 'secondary'} className="text-xs">
                                                    {m.tier === 'fast' ? (
                                                        <><Zap className="h-3 w-3 mr-1" /> Fast</>
                                                    ) : (
                                                        <><Brain className="h-3 w-3 mr-1" /> Deep</>
                                                    )}
                                                </Badge>
                                            </td>
                                            <td className="py-2.5 px-3">
                                                <Badge variant="outline" className="text-xs">
                                                    Trả phí
                                                </Badge>
                                            </td>
                                            <td className="py-2.5 px-3">
                                                <code className="text-xs text-muted-foreground bg-muted px-2 py-0.5 rounded">{m.id}</code>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </CardContent>
                </Card>

                {/* Save Button */}
                {hasChanges && (
                    <div className="sticky bottom-6 z-10">
                        <div className="bg-background/80 backdrop-blur-lg border border-primary/30 rounded-xl p-4 shadow-xl flex items-center justify-between">
                            <p className="text-sm text-muted-foreground">
                                Bạn có thay đổi chưa lưu
                            </p>
                            <div className="flex gap-3">
                                <Button variant="outline" onClick={loadSettings}>
                                    Hủy
                                </Button>
                                <Button onClick={handleSave} disabled={saving} className="min-w-[120px]">
                                    {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Save className="h-4 w-4 mr-2" />}
                                    Lưu cấu hình
                                </Button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Reload Button */}
                <div className="flex justify-end">
                    <Button variant="ghost" size="sm" onClick={loadSettings} className="text-muted-foreground">
                        <RefreshCw className="h-4 w-4 mr-2" /> Tải lại
                    </Button>
                </div>
            </div>
        </AppLayout>
    );
}
