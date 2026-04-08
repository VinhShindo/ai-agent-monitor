
import { useState, useEffect } from 'react';
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogFooter,
    DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import { Goal } from './GoalChips';
import { Calendar } from '@/components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { CalendarIcon, Loader2 } from 'lucide-react';
import { format } from 'date-fns';
import { cn } from '@/lib/utils';
import { vi } from 'date-fns/locale';

interface GoalDialogProps {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    goal?: Goal; // If provided, edit mode
    onSubmit: (data: Partial<Goal>) => Promise<void>;
}

const GOAL_TYPES: { value: Goal['type']; label: string }[] = [
    { value: 'custom', label: 'Tùy chỉnh' },
    { value: 'gpa_target', label: 'Mục tiêu GPA' },
    { value: 'skill', label: 'Kỹ năng/Chứng chỉ' },
    { value: 'graduation', label: 'Tốt nghiệp' },
    { value: 'career', label: 'Sự nghiệp' },
    { value: 'course', label: 'Môn học' },
];

export function GoalDialog({ open, onOpenChange, goal, onSubmit }: GoalDialogProps) {
    const [title, setTitle] = useState('');
    const [description, setDescription] = useState('');
    const [type, setType] = useState<Goal['type']>('custom');
    const [targetValue, setTargetValue] = useState('');
    const [deadline, setDeadline] = useState<Date | undefined>(undefined);
    const [isSubmitting, setIsSubmitting] = useState(false);

    useEffect(() => {
        if (goal) {
            setTitle(goal.title);
            setDescription((goal as any).description || '');
            setType(goal.type);
            setTargetValue(goal.targetValue ? JSON.stringify(goal.targetValue) : '');
            setDeadline(goal.deadline ? new Date(goal.deadline) : undefined);
        } else {
            resetForm();
        }
    }, [goal, open]);

    const resetForm = () => {
        setTitle('');
        setDescription('');
        setType('custom');
        setTargetValue('');
        setDeadline(undefined);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsSubmitting(true);
        try {
            let parsedTarget = {};
            if (targetValue.trim()) {
                try {
                    parsedTarget = JSON.parse(targetValue);
                } catch {
                    parsedTarget = { value: targetValue };
                }
            }
            await onSubmit({
                id: goal?.id,
                title,
                description: description || undefined,
                type,
                targetValue: parsedTarget,
                deadline: deadline?.toISOString(),
                status: goal?.status || 'active',
                progress: goal?.progress || 0,
            } as any);
            onOpenChange(false);
        } catch (error) {
            console.error('Failed to save goal', error);
        } finally {
            setIsSubmitting(false);
        }
    };

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="sm:max-w-[425px]">
                <DialogHeader>
                    <DialogTitle>{goal ? 'Chỉnh sửa mục tiêu' : 'Thêm mục tiêu mới'}</DialogTitle>
                    <DialogDescription>
                        Đặt mục tiêu giúp bạn tập trung và để NeuroCore hỗ trợ lập kế hoạch.
                    </DialogDescription>
                </DialogHeader>
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div className="space-y-2">
                        <Label htmlFor="title">Tiêu đề</Label>
                        <Input
                            id="title"
                            value={title}
                            onChange={(e) => setTitle(e.target.value)}
                            placeholder="Ví dụ: Đạt IELTS 7.0"
                            required
                        />
                    </div>

                    <div className="space-y-2">
                        <Label htmlFor="description">Mô tả (tùy chọn)</Label>
                        <Textarea
                            id="description"
                            value={description}
                            onChange={(e) => setDescription(e.target.value)}
                            placeholder="Mô tả chi tiết mục tiêu của bạn..."
                            rows={2}
                        />
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-2">
                            <Label>Loại mục tiêu</Label>
                            <Select value={type} onValueChange={(v: any) => setType(v)}>
                                <SelectTrigger>
                                    <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                    {GOAL_TYPES.map((t) => (
                                        <SelectItem key={t.value} value={t.value}>
                                            {t.label}
                                        </SelectItem>
                                    ))}
                                </SelectContent>
                            </Select>
                        </div>
                        <div className="space-y-2">
                            <Label>Hạn chót</Label>
                            <Popover>
                                <PopoverTrigger asChild>
                                    <Button
                                        variant={"outline"}
                                        className={cn(
                                            "w-full justify-start text-left font-normal",
                                            !deadline && "text-muted-foreground"
                                        )}
                                    >
                                        <CalendarIcon className="mr-2 h-4 w-4" />
                                        {deadline ? format(deadline, "dd/MM/yyyy") : <span>Chọn ngày</span>}
                                    </Button>
                                </PopoverTrigger>
                                <PopoverContent className="w-auto p-0">
                                    <Calendar
                                        mode="single"
                                        selected={deadline}
                                        onSelect={setDeadline}
                                        initialFocus
                                    />
                                </PopoverContent>
                            </Popover>
                        </div>
                    </div>

                    <div className="space-y-2">
                        <Label htmlFor="target">Giá trị mục tiêu (JSON)</Label>
                        <Input
                            id="target"
                            value={targetValue}
                            onChange={(e) => setTargetValue(e.target.value)}
                            placeholder='{"score": 8.0} hoặc để trống'
                        />
                        <p className="text-[10px] text-muted-foreground">Ví dụ: {"{"}"gpa": 3.6{"}"} cho GPA</p>
                    </div>

                    <DialogFooter>
                        <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
                            Hủy
                        </Button>
                        <Button type="submit" disabled={isSubmitting}>
                            {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                            {goal ? 'Cập nhật' : 'Tạo mới'}
                        </Button>
                    </DialogFooter>
                </form>
            </DialogContent>
        </Dialog>
    );
}
