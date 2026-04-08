import { cn } from '@/lib/utils';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Input } from '@/components/ui/input';
import { Separator } from '@/components/ui/separator';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import {
    Brain, Pencil, Trash2, Search, RefreshCw, Plus,
    Settings, Lock, Unlock, Tag, Star, Clock,
    HelpCircle, Heart, Ban, Repeat, BarChart3, MessageSquare
} from 'lucide-react';
import { useState } from 'react';
import { toast } from 'sonner';

export type MemoryType = 'preference' | 'constraint' | 'habit' | 'fact' | 'context';
export type MemorySource = 'user_input' | 'inferred' | 'system';

export interface AgentMemoryItem {
    id: number;
    type: MemoryType;
    key: string;
    value: any;
    source: MemorySource;
    confidence: number;
    isEditable: boolean;
    isDeletable: boolean;
    isActive: boolean;
    usageCount?: number;
    lastUsedAt?: string;
    context?: string;
    tags?: string[];
}

interface MemoryDrawerProps {
    isOpen: boolean;
    onClose: () => void;
    memories: AgentMemoryItem[];
    onEdit?: (id: number, value: any) => void;
    onForget?: (id: number) => void;
    onToggleActive?: (id: number) => void;
    onAddMemory?: (memory: Partial<AgentMemoryItem>) => void;
    onRefresh?: () => void;
    title?: string;
}

const memoryTypeConfig: Record<MemoryType, { icon: typeof Brain; color: string; bgColor: string; label: string }> = {
    preference: {
        icon: Heart,
        color: 'text-pink-600',
        bgColor: 'bg-pink-50',
        label: 'Ưu tiên',
    },
    constraint: {
        icon: Ban,
        color: 'text-red-600',
        bgColor: 'bg-red-50',
        label: 'Ràng buộc',
    },
    habit: {
        icon: Repeat,
        color: 'text-blue-600',
        bgColor: 'bg-blue-50',
        label: 'Thói quen',
    },
    fact: {
        icon: BarChart3,
        color: 'text-emerald-600',
        bgColor: 'bg-emerald-50',
        label: 'Dữ kiện',
    },
    context: {
        icon: MessageSquare,
        color: 'text-purple-600',
        bgColor: 'bg-purple-50',
        label: 'Ngữ cảnh',
    },
};

const sourceConfig: Record<MemorySource, { icon: typeof Brain; label: string; description: string }> = {
    user_input: {
        icon: Pencil,
        label: 'Bạn đã nhập',
        description: 'Thông tin bạn đã cung cấp trực tiếp',
    },
    inferred: {
        icon: Brain,
        label: 'AI suy luận',
        description: 'Được suy luận từ hành vi và dữ liệu',
    },
    system: {
        icon: Settings,
        label: 'Hệ thống',
        description: 'Thông tin từ hệ thống, không thể sửa',
    },
};

function MemoryCard({
    memory,
    onEdit,
    onForget,
    onToggleActive,
}: {
    memory: AgentMemoryItem;
    onEdit?: () => void;
    onForget?: () => void;
    onToggleActive?: () => void;
}) {
    const typeConfig = memoryTypeConfig[memory.type];
    const TypeIcon = typeConfig.icon;
    const srcConfig = sourceConfig[memory.source];
    const SourceIcon = srcConfig.icon;

    const displayValue = typeof memory.value === 'object'
        ? JSON.stringify(memory.value)
        : String(memory.value);

    return (
        <div
            className={cn(
                'p-3 rounded-xl border transition-all',
                memory.isActive ? typeConfig.bgColor : 'bg-slate-50 opacity-60',
                memory.isActive ? '' : 'border-slate-200'
            )}
        >
            <div className="flex items-start justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                    <TypeIcon className={cn('h-4 w-4', typeConfig.color)} />
                    <div>
                        <h4 className="text-sm font-medium text-slate-800">{memory.key}</h4>
                        <div className="flex items-center gap-1.5 mt-0.5">
                            <Tooltip>
                                <TooltipTrigger asChild>
                                    <span className="flex items-center gap-1 text-[10px] text-slate-500">
                                        <SourceIcon className="h-3 w-3" />
                                        {srcConfig.label}
                                    </span>
                                </TooltipTrigger>
                                <TooltipContent>
                                    <p>{srcConfig.description}</p>
                                </TooltipContent>
                            </Tooltip>
                            {memory.confidence < 1 && (
                                <Badge variant="outline" className="text-[9px] h-4">
                                    {Math.round(memory.confidence * 100)}% tin cậy
                                </Badge>
                            )}
                        </div>
                    </div>
                </div>

                <div className="flex items-center gap-1">
                    {onToggleActive && (
                        <Tooltip>
                            <TooltipTrigger asChild>
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-6 w-6 p-0"
                                    onClick={onToggleActive}
                                >
                                    {memory.isActive ? (
                                        <Unlock className="h-3.5 w-3.5 text-emerald-500" />
                                    ) : (
                                        <Lock className="h-3.5 w-3.5 text-slate-400" />
                                    )}
                                </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                                <p>{memory.isActive ? 'Đang sử dụng' : 'Đã tạm dừng'}</p>
                            </TooltipContent>
                        </Tooltip>
                    )}
                    {memory.isEditable && onEdit && (
                        <Button
                            variant="ghost"
                            size="sm"
                            className="h-6 w-6 p-0 text-slate-500 hover:text-blue-500"
                            onClick={onEdit}
                        >
                            <Pencil className="h-3.5 w-3.5" />
                        </Button>
                    )}
                    {memory.isDeletable && onForget && (
                        <Button
                            variant="ghost"
                            size="sm"
                            className="h-6 w-6 p-0 text-slate-500 hover:text-red-500"
                            onClick={onForget}
                        >
                            <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                    )}
                    {!memory.isEditable && !memory.isDeletable && (
                        <Tooltip>
                            <TooltipTrigger asChild>
                                <Lock className="h-3.5 w-3.5 text-slate-400" />
                            </TooltipTrigger>
                            <TooltipContent>
                                <p>Thông tin hệ thống, không thể sửa đổi</p>
                            </TooltipContent>
                        </Tooltip>
                    )}
                </div>
            </div>

            <p className="text-sm text-slate-600 mb-2 line-clamp-2">{displayValue}</p>

            {memory.context && (
                <p className="text-[10px] text-slate-500 italic">
                    <HelpCircle className="inline h-3 w-3 mr-1" />
                    {memory.context}
                </p>
            )}

            <div className="flex items-center gap-3 mt-2 text-[10px] text-slate-400">
                {memory.usageCount !== undefined && memory.usageCount > 0 && (
                    <span className="flex items-center gap-1">
                        <Star className="h-3 w-3" />
                        Đã dùng {memory.usageCount} lần
                    </span>
                )}
                {memory.lastUsedAt && (
                    <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        Gần nhất: {new Date(memory.lastUsedAt).toLocaleDateString('vi-VN')}
                    </span>
                )}
            </div>

            {memory.tags && memory.tags.length > 0 && (
                <div className="flex items-center gap-1 mt-2">
                    <Tag className="h-3 w-3 text-slate-400" />
                    {memory.tags.map((tag, i) => (
                        <Badge key={i} variant="outline" className="text-[9px] h-4">
                            {tag}
                        </Badge>
                    ))}
                </div>
            )}
        </div>
    );
}

export function MemoryDrawer({
    isOpen,
    onClose,
    memories,
    onEdit,
    onForget,
    onToggleActive,
    onAddMemory,
    onRefresh,
    title = 'Bộ nhớ Agent',
}: MemoryDrawerProps) {
    const [search, setSearch] = useState('');
    const [editingId, setEditingId] = useState<number | null>(null);
    const [editValue, setEditValue] = useState('');
    const [selectedType, setSelectedType] = useState<MemoryType | 'all'>('all');

    // Filter memories
    const filteredMemories = memories.filter((m) => {
        const matchesSearch =
            search === '' ||
            m.key.toLowerCase().includes(search.toLowerCase()) ||
            String(m.value).toLowerCase().includes(search.toLowerCase());
        const matchesType = selectedType === 'all' || m.type === selectedType;
        return matchesSearch && matchesType;
    });

    // Group by type
    const groupedMemories = filteredMemories.reduce((acc, mem) => {
        if (!acc[mem.type]) acc[mem.type] = [];
        acc[mem.type].push(mem);
        return acc;
    }, {} as Record<MemoryType, AgentMemoryItem[]>);

    const handleStartEdit = (memory: AgentMemoryItem) => {
        setEditingId(memory.id);
        setEditValue(typeof memory.value === 'object' ? JSON.stringify(memory.value) : String(memory.value));
    };

    const handleSaveEdit = () => {
        if (editingId && onEdit) {
            try {
                const parsed = JSON.parse(editValue);
                onEdit(editingId, parsed);
            } catch {
                onEdit(editingId, editValue);
            }
            setEditingId(null);
            toast.success('Đã cập nhật thành công');
        }
    };

    const handleForget = (id: number, key: string) => {
        if (window.confirm(`Bạn có chắc muốn xóa "${key}" khỏi bộ nhớ?`)) {
            onForget?.(id);
            toast.success('Đã xóa khỏi bộ nhớ');
        }
    };

    return (
        <Sheet open={isOpen} onOpenChange={onClose}>
            <SheetContent className="w-[440px] sm:w-[540px] p-0">
                <SheetHeader className="p-6 pb-4 border-b border-slate-100">
                    <SheetTitle className="flex items-center gap-2">
                        <Brain className="h-5 w-5 text-primary" />
                        {title}
                    </SheetTitle>
                    <SheetDescription>
                        Xem và quản lý những gì Agent nhớ về bạn
                    </SheetDescription>
                </SheetHeader>

                {/* Search and filters */}
                <div className="p-4 border-b border-slate-100 space-y-3">
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                        <Input
                            placeholder="Tìm kiếm trong bộ nhớ..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="pl-9 text-sm"
                        />
                    </div>
                    <div className="flex items-center gap-2 flex-wrap">
                        <Button
                            variant={selectedType === 'all' ? 'secondary' : 'ghost'}
                            size="sm"
                            className="text-xs"
                            onClick={() => setSelectedType('all')}
                        >
                            Tất cả
                        </Button>
                        {Object.entries(memoryTypeConfig).map(([type, config]) => (
                            <Button
                                key={type}
                                variant={selectedType === type ? 'secondary' : 'ghost'}
                                size="sm"
                                className="text-xs"
                                onClick={() => setSelectedType(type as MemoryType)}
                            >
                                <config.icon className="h-3.5 w-3.5 mr-1" /> {config.label}
                            </Button>
                        ))}
                    </div>
                </div>

                <ScrollArea className="h-[calc(100vh-16rem)]">
                    <div className="p-4 space-y-4">
                        {Object.entries(groupedMemories).length === 0 ? (
                            <div className="flex flex-col items-center justify-center py-12 text-center">
                                <Brain className="h-12 w-12 text-slate-300 mb-3" />
                                <p className="text-sm font-medium text-slate-600">Chưa có dữ liệu</p>
                                <p className="text-xs text-slate-400 mt-1">Agent chưa lưu thông tin nào về bạn</p>
                            </div>
                        ) : (
                            Object.entries(groupedMemories).map(([type, items]) => {
                                const config = memoryTypeConfig[type as MemoryType];
                                const GroupIcon = config.icon;
                                return (
                                    <div key={type}>
                                        <div className="flex items-center gap-2 mb-2">
                                            <GroupIcon className={cn('h-3.5 w-3.5', config.color)} />
                                            <span className={cn('text-xs font-medium', config.color)}>
                                                {config.label} ({items.length})
                                            </span>
                                        </div>
                                        <div className="space-y-2">
                                            {items.map((memory) => (
                                                <MemoryCard
                                                    key={memory.id}
                                                    memory={memory}
                                                    onEdit={memory.isEditable && onEdit ? () => handleStartEdit(memory) : undefined}
                                                    onForget={memory.isDeletable && onForget ? () => handleForget(memory.id, memory.key) : undefined}
                                                    onToggleActive={onToggleActive ? () => onToggleActive(memory.id) : undefined}
                                                />
                                            ))}
                                        </div>
                                    </div>
                                );
                            })
                        )}
                    </div>
                </ScrollArea>

                {/* Footer */}
                <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-slate-100 bg-white flex items-center gap-2">
                    {onRefresh && (
                        <Button variant="outline" size="sm" className="text-xs" onClick={onRefresh}>
                            <RefreshCw className="h-3.5 w-3.5 mr-1" />
                            Làm mới
                        </Button>
                    )}
                    {onAddMemory && (
                        <Button variant="outline" size="sm" className="text-xs" onClick={() => onAddMemory({})}>
                            <Plus className="h-3.5 w-3.5 mr-1" />
                            Thêm mới
                        </Button>
                    )}
                    <Button variant="secondary" className="ml-auto text-xs" onClick={onClose}>
                        Đóng
                    </Button>
                </div>
            </SheetContent>
        </Sheet>
    );
}

export default MemoryDrawer;
