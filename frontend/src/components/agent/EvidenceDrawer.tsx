import { cn } from '@/lib/utils';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';
import {
    Database, FileText, Scale, Calculator, Brain, History,
    AlertTriangle, Info, ExternalLink, Copy, CheckCircle2
} from 'lucide-react';
import { useState } from 'react';
import { toast } from 'sonner';

export type EvidenceType = 'data' | 'rule' | 'document' | 'calculation' | 'inference' | 'history';

export interface Evidence {
    id?: number;
    type: EvidenceType;
    source: string;
    sourceDetail?: string;
    content: any;
    summary: string;
    relevance?: string;
    confidence: number;
    warnings?: string[];
}

interface EvidenceDrawerProps {
    isOpen: boolean;
    onClose: () => void;
    evidence: Evidence[];
    recommendation?: string;
    explanation?: string;
    overallConfidence?: number;
    title?: string;
}

const evidenceTypeConfig: Record<EvidenceType, { icon: typeof Database; color: string; bgColor: string; label: string }> = {
    data: {
        icon: Database,
        color: 'text-blue-600',
        bgColor: 'bg-blue-50',
        label: 'Dữ liệu',
    },
    rule: {
        icon: Scale,
        color: 'text-purple-600',
        bgColor: 'bg-purple-50',
        label: 'Quy tắc/Quy chế',
    },
    document: {
        icon: FileText,
        color: 'text-emerald-600',
        bgColor: 'bg-emerald-50',
        label: 'Tài liệu',
    },
    calculation: {
        icon: Calculator,
        color: 'text-orange-600',
        bgColor: 'bg-orange-50',
        label: 'Kết quả tính toán',
    },
    inference: {
        icon: Brain,
        color: 'text-pink-600',
        bgColor: 'bg-pink-50',
        label: 'Suy luận AI',
    },
    history: {
        icon: History,
        color: 'text-slate-600',
        bgColor: 'bg-slate-50',
        label: 'Lịch sử',
    },
};

function ConfidenceIndicator({ confidence }: { confidence: number }) {
    const percentage = Math.round(confidence * 100);
    let color = 'bg-emerald-500';
    let label = 'Rất cao';

    if (percentage < 50) {
        color = 'bg-red-500';
        label = 'Thấp';
    } else if (percentage < 70) {
        color = 'bg-amber-500';
        label = 'Trung bình';
    } else if (percentage < 85) {
        color = 'bg-blue-500';
        label = 'Cao';
    }

    return (
        <div className="flex items-center gap-2">
            <div className="w-20 h-2 bg-slate-200 rounded-full overflow-hidden">
                <div className={cn('h-full rounded-full transition-all', color)} style={{ width: `${percentage}%` }} />
            </div>
            <span className="text-xs font-medium text-slate-600">{percentage}%</span>
            <Badge variant="outline" className="text-[10px]">{label}</Badge>
        </div>
    );
}

function EvidenceCard({ evidence, index }: { evidence: Evidence; index: number }) {
    const config = evidenceTypeConfig[evidence.type];
    const Icon = config.icon;
    const [copied, setCopied] = useState(false);

    const handleCopy = () => {
        const text = typeof evidence.content === 'string'
            ? evidence.content
            : JSON.stringify(evidence.content, null, 2);
        navigator.clipboard.writeText(text);
        setCopied(true);
        toast.success('Đã sao chép vào clipboard');
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <div className={cn('rounded-xl border p-4', config.bgColor, 'border-' + config.color.replace('text-', ''))}>
            {/* Header */}
            <div className="flex items-start justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                    <div className={cn('p-1.5 rounded-lg', config.bgColor)}>
                        <Icon className={cn('h-4 w-4', config.color)} />
                    </div>
                    <div>
                        <Badge variant="outline" className={cn('text-[10px]', config.color, config.bgColor)}>
                            {config.label}
                        </Badge>
                        <p className="text-xs text-slate-500 mt-0.5">{evidence.source}</p>
                    </div>
                </div>
                <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={handleCopy}>
                    {copied ? <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5 text-slate-400" />}
                </Button>
            </div>

            {/* Summary */}
            <p className="text-sm text-slate-700 mb-2">{evidence.summary}</p>

            {/* Content preview */}
            {evidence.content && (
                <Accordion type="single" collapsible className="w-full">
                    <AccordionItem value="content" className="border-none">
                        <AccordionTrigger className="text-xs text-slate-500 hover:no-underline py-2">
                            Xem chi tiết dữ liệu
                        </AccordionTrigger>
                        <AccordionContent>
                            <pre className="text-[11px] text-slate-600 bg-white p-3 rounded-lg border overflow-auto max-h-48">
                                {typeof evidence.content === 'string'
                                    ? evidence.content
                                    : JSON.stringify(evidence.content, null, 2)}
                            </pre>
                        </AccordionContent>
                    </AccordionItem>
                </Accordion>
            )}

            {/* Relevance */}
            {evidence.relevance && (
                <div className="flex items-start gap-2 mt-2 text-xs text-slate-600">
                    <Info className="h-3.5 w-3.5 text-blue-500 mt-0.5 shrink-0" />
                    <span>{evidence.relevance}</span>
                </div>
            )}

            {/* Confidence */}
            <div className="mt-3">
                <ConfidenceIndicator confidence={evidence.confidence} />
            </div>

            {/* Warnings */}
            {evidence.warnings && evidence.warnings.length > 0 && (
                <div className="mt-3 p-2 rounded-lg bg-amber-50 border border-amber-200">
                    {evidence.warnings.map((warning, i) => (
                        <div key={i} className="flex items-start gap-2 text-xs text-amber-700">
                            <AlertTriangle className="h-3.5 w-3.5 mt-0.5 shrink-0" />
                            <span>{warning}</span>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

export function EvidenceDrawer({
    isOpen,
    onClose,
    evidence,
    recommendation,
    explanation,
    overallConfidence,
    title = 'Chi tiết căn cứ',
}: EvidenceDrawerProps) {
    // Group evidence by type
    const groupedEvidence = evidence.reduce((acc, ev) => {
        if (!acc[ev.type]) acc[ev.type] = [];
        acc[ev.type].push(ev);
        return acc;
    }, {} as Record<EvidenceType, Evidence[]>);

    return (
        <Sheet open={isOpen} onOpenChange={onClose}>
            <SheetContent className="w-[440px] sm:w-[540px] p-0">
                <SheetHeader className="p-6 pb-4 border-b border-slate-100">
                    <SheetTitle className="flex items-center gap-2">
                        <FileText className="h-5 w-5 text-primary" />
                        {title}
                    </SheetTitle>
                    <SheetDescription>
                        Xem chi tiết các nguồn dữ liệu và quy tắc đã được sử dụng
                    </SheetDescription>
                </SheetHeader>

                <ScrollArea className="h-[calc(100vh-10rem)]">
                    <div className="p-6 space-y-6">
                        {/* Recommendation */}
                        {recommendation && (
                            <div className="p-4 rounded-xl bg-primary/5 border border-primary/20">
                                <h4 className="text-sm font-semibold text-primary mb-2 flex items-center gap-2">
                                    <Brain className="h-4 w-4" />
                                    Khuyến nghị
                                </h4>
                                <p className="text-sm text-slate-700">{recommendation}</p>
                            </div>
                        )}

                        {/* Explanation */}
                        {explanation && (
                            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                                <h4 className="text-sm font-semibold text-slate-700 mb-2 flex items-center gap-2">
                                    <Info className="h-4 w-4" />
                                    Giải thích
                                </h4>
                                <p className="text-sm text-slate-600">{explanation}</p>
                            </div>
                        )}

                        {/* Overall confidence */}
                        {overallConfidence !== undefined && (
                            <div className="flex items-center justify-between p-4 rounded-xl bg-white border border-slate-200">
                                <span className="text-sm font-medium text-slate-700">Độ tin cậy tổng thể</span>
                                <ConfidenceIndicator confidence={overallConfidence} />
                            </div>
                        )}

                        <Separator />

                        {/* Evidence by type */}
                        <div className="space-y-4">
                            <h4 className="text-sm font-semibold text-slate-800">
                                Căn cứ đã sử dụng ({evidence.length})
                            </h4>

                            {Object.entries(groupedEvidence).map(([type, items]) => {
                                const config = evidenceTypeConfig[type as EvidenceType];
                                return (
                                    <div key={type} className="space-y-3">
                                        <div className="flex items-center gap-2">
                                            <config.icon className={cn('h-4 w-4', config.color)} />
                                            <span className="text-xs font-medium text-slate-600">
                                                {config.label} ({items.length})
                                            </span>
                                        </div>
                                        <div className="space-y-3 pl-6">
                                            {items.map((ev, i) => (
                                                <EvidenceCard key={i} evidence={ev} index={i} />
                                            ))}
                                        </div>
                                    </div>
                                );
                            })}
                        </div>

                        {/* All warnings summary */}
                        {evidence.some(e => e.warnings && e.warnings.length > 0) && (
                            <>
                                <Separator />
                                <div className="p-4 rounded-xl bg-amber-50 border border-amber-200">
                                    <h4 className="text-sm font-semibold text-amber-700 mb-3 flex items-center gap-2">
                                        <AlertTriangle className="h-4 w-4" />
                                        Tổng hợp cảnh báo
                                    </h4>
                                    <ul className="space-y-2">
                                        {evidence.flatMap(e => e.warnings || []).map((warning, i) => (
                                            <li key={i} className="text-xs text-amber-700 flex items-start gap-2">
                                                <span className="shrink-0">•</span>
                                                <span>{warning}</span>
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            </>
                        )}
                    </div>
                </ScrollArea>

                {/* Footer */}
                <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-slate-100 bg-white">
                    <Button variant="outline" className="w-full" onClick={onClose}>
                        Đóng
                    </Button>
                </div>
            </SheetContent>
        </Sheet>
    );
}

// Inline evidence display (compact)
export function EvidenceInline({ evidence }: { evidence: Evidence[] }) {
    const [isOpen, setIsOpen] = useState(false);

    if (evidence.length === 0) return null;

    return (
        <>
            <Button
                variant="ghost"
                size="sm"
                className="text-xs text-slate-500 hover:text-primary"
                onClick={() => setIsOpen(true)}
            >
                <FileText className="h-3.5 w-3.5 mr-1" />
                Xem căn cứ ({evidence.length})
            </Button>
            <EvidenceDrawer isOpen={isOpen} onClose={() => setIsOpen(false)} evidence={evidence} />
        </>
    );
}

export default EvidenceDrawer;
