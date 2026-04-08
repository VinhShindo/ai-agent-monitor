import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import {
    Wand2, BookOpen, FileText, Plus,
    ChevronRight, Sparkles, Copy,
    Layers, Trash2, Edit3, Eye,
    ListOrdered, Download, PenTool
} from 'lucide-react';
import { useState } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type ContentType = 'syllabus' | 'assignment' | 'quiz' | 'lecture_note' | 'rubric' | 'announcement';

export interface ContentItem {
    id: string;
    type: ContentType;
    title: string;
    content: string;
    status: 'draft' | 'published' | 'archived';
    createdAt: string;
    updatedAt: string;
    aiGenerated: boolean;
    week?: number;
}

export interface ContentTemplate {
    id: string;
    type: ContentType;
    title: string;
    description: string;
    template: string;
}

interface ContentBuilderStudioProps {
    items: ContentItem[];
    courseName?: string;
    onSave?: (item: ContentItem) => void;
    onDelete?: (id: string) => void;
    onGenerate?: (type: ContentType, prompt: string) => Promise<string>;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const contentTypeConfig: Record<ContentType, { label: string; color: string; bg: string; icon: typeof FileText }> = {
    syllabus: { label: 'Đề cương', color: 'text-blue-700', bg: 'bg-blue-50', icon: BookOpen },
    assignment: { label: 'Bài tập', color: 'text-violet-700', bg: 'bg-violet-50', icon: Edit3 },
    quiz: { label: 'Quiz', color: 'text-amber-700', bg: 'bg-amber-50', icon: ListOrdered },
    lecture_note: { label: 'Bài giảng', color: 'text-emerald-700', bg: 'bg-emerald-50', icon: FileText },
    rubric: { label: 'Rubric', color: 'text-red-700', bg: 'bg-red-50', icon: Layers },
    announcement: { label: 'Thông báo', color: 'text-slate-700', bg: 'bg-slate-100', icon: PenTool },
};

const statusConfig: Record<string, { label: string; color: string }> = {
    draft: { label: 'Nháp', color: 'text-slate-500' },
    published: { label: 'Đã đăng', color: 'text-emerald-600' },
    archived: { label: 'Lưu trữ', color: 'text-slate-400' },
};

// ─────────────────────────────────────────────
// AI Generation Panel
// ─────────────────────────────────────────────
function AIGeneratePanel({
    onGenerate,
    courseName,
}: {
    onGenerate?: (type: ContentType, prompt: string) => void;
    courseName?: string;
}) {
    const [genType, setGenType] = useState<ContentType>('assignment');
    const [prompt, setPrompt] = useState('');
    const [generating, setGenerating] = useState(false);

    const handleGenerate = async () => {
        if (!prompt.trim()) return;
        setGenerating(true);
        onGenerate?.(genType, prompt);
        setGenerating(false);
    };

    return (
        <Card className="border-indigo-200/50 bg-gradient-to-br from-indigo-50/30 to-violet-50/20">
            <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-indigo-500" />
                    Tạo nội dung bằng AI
                </CardTitle>
                <CardDescription className="text-xs">
                    Mô tả nội dung bạn cần, AI sẽ tạo bản nháp cho bạn
                </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
                <div className="grid grid-cols-2 gap-2">
                    <div>
                        <label className="text-[10px] font-medium text-slate-600 mb-1 block">Loại nội dung</label>
                        <Select value={genType} onValueChange={v => setGenType(v as ContentType)}>
                            <SelectTrigger className="text-xs h-8">
                                <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                                {Object.entries(contentTypeConfig).map(([key, conf]) => (
                                    <SelectItem key={key} value={key}>
                                        <span className="flex items-center gap-1.5">
                                            <conf.icon className={cn('h-3 w-3', conf.color)} />
                                            {conf.label}
                                        </span>
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>
                    </div>
                    <div>
                        <label className="text-[10px] font-medium text-slate-600 mb-1 block">Môn học</label>
                        <Input value={courseName || ''} disabled className="text-xs h-8 bg-slate-50" />
                    </div>
                </div>
                <div>
                    <label className="text-[10px] font-medium text-slate-600 mb-1 block">Mô tả yêu cầu</label>
                    <Textarea
                        value={prompt}
                        onChange={e => setPrompt(e.target.value)}
                        placeholder={`VD: Tạo bài tập tuần 5 về chủ đề "Mảng và Con trỏ", yêu cầu viết chương trình C/C++ cơ bản, gồm 5 bài, từ dễ đến khó...`}
                        className="text-xs min-h-[80px]"
                    />
                </div>
                <Button
                    className="w-full gap-2 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700"
                    size="sm"
                    disabled={!prompt.trim() || generating}
                    onClick={handleGenerate}
                >
                    <Wand2 className="h-4 w-4" />
                    {generating ? 'Đang tạo...' : 'Tạo bằng AI'}
                </Button>
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────
// Content Card
// ─────────────────────────────────────────────
function ContentCard({
    item,
    onDelete,
}: {
    item: ContentItem;
    onDelete?: () => void;
}) {
    const [expanded, setExpanded] = useState(false);
    const conf = contentTypeConfig[item.type] || contentTypeConfig.lecture_note;
    const status = statusConfig[item.status] || statusConfig.draft;
    const TypeIcon = conf.icon;

    return (
        <Card className="hover:shadow-sm transition-shadow">
            <CardContent className="p-3">
                <div className="flex items-start gap-2">
                    <div className={cn('h-8 w-8 rounded-md flex items-center justify-center shrink-0', conf.bg)}>
                        <TypeIcon className={cn('h-4 w-4', conf.color)} />
                    </div>
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                            <h4 className="text-xs font-semibold text-slate-900 truncate">{item.title}</h4>
                            {item.aiGenerated && (
                                <Badge className="text-[8px] h-3.5 px-1 bg-indigo-100 text-indigo-700">AI</Badge>
                            )}
                            <Badge variant="outline" className={cn('text-[8px] h-3.5 px-1', status.color)}>
                                {status.label}
                            </Badge>
                        </div>
                        <div className="flex items-center gap-2 mt-1 text-[10px] text-slate-400">
                            <span>{conf.label}</span>
                            {item.week && <span>• Tuần {item.week}</span>}
                            <span>• {new Date(item.updatedAt).toLocaleDateString('vi-VN')}</span>
                        </div>
                        {expanded && (
                            <div className="mt-2 p-2 rounded-md bg-slate-50 border">
                                <pre className="text-[10px] text-slate-600 whitespace-pre-wrap font-sans leading-relaxed">
                                    {item.content.slice(0, 500)}
                                    {item.content.length > 500 && '...'}
                                </pre>
                            </div>
                        )}
                    </div>
                    <div className="flex flex-col gap-1 shrink-0">
                        <Button
                            variant="ghost"
                            size="icon"
                            className="h-6 w-6"
                            onClick={() => setExpanded(!expanded)}
                        >
                            <Eye className={cn('h-3 w-3', expanded ? 'text-indigo-500' : 'text-slate-400')} />
                        </Button>
                        <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => navigator.clipboard.writeText(item.content)}>
                            <Copy className="h-3 w-3 text-slate-400" />
                        </Button>
                        {onDelete && (
                            <Button variant="ghost" size="icon" className="h-6 w-6" onClick={onDelete}>
                                <Trash2 className="h-3 w-3 text-red-400" />
                            </Button>
                        )}
                    </div>
                </div>
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function ContentBuilderStudio({
    items,
    courseName,
    onSave,
    onDelete,
    onGenerate,
    className,
}: ContentBuilderStudioProps) {
    const [filterType, setFilterType] = useState<ContentType | 'all'>('all');
    const [showGenerator, setShowGenerator] = useState(true);

    const filtered = filterType === 'all'
        ? items
        : items.filter(i => i.type === filterType);

    const sorted = filtered.sort((a, b) =>
        new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
    );

    return (
        <div className={cn('space-y-4', className)}>
            {/* Header */}
            <div className="flex items-start justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <PenTool className="h-4 w-4 text-violet-500" />
                        Content Builder Studio
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                        {courseName && `${courseName} • `}{items.length} nội dung
                    </p>
                </div>
                <Button
                    variant="outline"
                    size="sm"
                    className={cn('h-7 text-[10px] gap-1', showGenerator && 'bg-indigo-50 text-indigo-700')}
                    onClick={() => setShowGenerator(!showGenerator)}
                >
                    <Wand2 className="h-3 w-3" />
                    AI Generator
                </Button>
            </div>

            {/* AI Generator */}
            {showGenerator && (
                <AIGeneratePanel
                    onGenerate={(type, prompt) => onGenerate?.(type, prompt)}
                    courseName={courseName}
                />
            )}

            {/* Filter */}
            <div className="flex gap-1.5 flex-wrap">
                <Button
                    variant={filterType === 'all' ? 'default' : 'outline'}
                    size="sm"
                    className="h-6 text-[10px]"
                    onClick={() => setFilterType('all')}
                >
                    Tất cả ({items.length})
                </Button>
                {Object.entries(contentTypeConfig).map(([key, conf]) => {
                    const count = items.filter(i => i.type === key).length;
                    if (count === 0) return null;
                    const CIcon = conf.icon;
                    return (
                        <Button
                            key={key}
                            variant={filterType === key ? 'default' : 'outline'}
                            size="sm"
                            className={cn('h-6 text-[10px] gap-1', filterType !== key && conf.color)}
                            onClick={() => setFilterType(key as ContentType)}
                        >
                            <CIcon className="h-3 w-3" />
                            {conf.label} ({count})
                        </Button>
                    );
                })}
            </div>

            {/* Content list */}
            {sorted.length === 0 ? (
                <Card>
                    <CardContent className="py-8 text-center">
                        <FileText className="h-10 w-10 mx-auto mb-3 text-slate-300" />
                        <p className="text-slate-600 font-medium">Chưa có nội dung nào</p>
                        <p className="text-xs text-slate-400 mt-1">Sử dụng AI Generator để tạo nội dung mới</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="space-y-2">
                    {sorted.map(item => (
                        <ContentCard
                            key={item.id}
                            item={item}
                            onDelete={onDelete ? () => onDelete(item.id) : undefined}
                        />
                    ))}
                </div>
            )}
        </div>
    );
}

export default ContentBuilderStudio;
