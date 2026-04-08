import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import { BookOpen, ChevronDown, ChevronUp, FileText, Link2, CheckCircle2 } from 'lucide-react';
import { useState } from 'react';

export interface Citation {
  document_id: number;
  document_title: string;
  excerpt: string;
  similarity: number;
  metadata?: {
    category?: string;
    file_type?: string;
    page_number?: number;
    [key: string]: any;
  };
}

export interface CitationsData {
  citations: Citation[];
  confidence: 'high' | 'medium' | 'low' | 'none';
}

interface CitationsDisplayProps {
  citationsData?: CitationsData;
  compact?: boolean;
}

export function CitationsDisplay({ citationsData, compact = false }: CitationsDisplayProps) {
  const [isOpen, setIsOpen] = useState(!compact);

  if (!citationsData || !citationsData.citations || citationsData.citations.length === 0) {
    return null;
  }

  const { citations, confidence } = citationsData;

  const confidenceConfig = {
    high: {
      label: 'Độ tin cậy cao',
      color: 'bg-green-500',
      icon: <CheckCircle2 className="w-3 h-3" />,
    },
    medium: {
      label: 'Độ tin cậy trung bình',
      color: 'bg-yellow-500',
      icon: <FileText className="w-3 h-3" />,
    },
    low: {
      label: 'Độ tin cậy thấp',
      color: 'bg-orange-500',
      icon: <FileText className="w-3 h-3" />,
    },
    none: {
      label: 'Không có nguồn',
      color: 'bg-gray-400',
      icon: <FileText className="w-3 h-3" />,
    },
  };

  const config = confidenceConfig[confidence];

  if (compact) {
    return (
      <Collapsible open={isOpen} onOpenChange={setIsOpen}>
        <div className="border-t pt-3 mt-3">
          <CollapsibleTrigger asChild>
            <Button variant="ghost" size="sm" className="w-full justify-between p-0 h-auto">
              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <BookOpen className="w-4 h-4" />
                <span>
                  {citations.length} nguồn tham khảo
                </span>
                <Badge variant="outline" className={`${config.color} text-white border-none`}>
                  {config.label}
                </Badge>
              </div>
              {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </Button>
          </CollapsibleTrigger>
          <CollapsibleContent className="mt-3">
            <div className="space-y-2">
              {citations.map((citation, idx) => (
                <CitationCard key={idx} citation={citation} index={idx + 1} compact />
              ))}
            </div>
          </CollapsibleContent>
        </div>
      </Collapsible>
    );
  }

  return (
    <Card className="mt-4 bg-blue-50 border-blue-200">
      <CardContent className="pt-4">
        <div className="flex items-center gap-2 mb-3">
          <BookOpen className="w-5 h-5 text-blue-600" />
          <h4 className="font-semibold text-blue-900">Nguồn tham khảo</h4>
          <Badge variant="outline" className={`${config.color} text-white border-none ml-auto`}>
            {config.icon}
            <span className="ml-1">{config.label}</span>
          </Badge>
        </div>
        <div className="space-y-3">
          {citations.map((citation, idx) => (
            <CitationCard key={idx} citation={citation} index={idx + 1} />
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

interface CitationCardProps {
  citation: Citation;
  index: number;
  compact?: boolean;
}

function CitationCard({ citation, index, compact = false }: CitationCardProps) {
  const similarityPercentage = (citation.similarity * 100).toFixed(0);
  const relevanceColor =
    citation.similarity >= 0.8
      ? 'text-green-600'
      : citation.similarity >= 0.6
      ? 'text-yellow-600'
      : 'text-orange-600';

  if (compact) {
    return (
      <div className="border rounded-lg p-3 bg-white hover:shadow-md transition-all">
        <div className="flex items-start gap-2">
          <Badge variant="outline" className="flex-shrink-0">
            [{index}]
          </Badge>
          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between gap-2">
              <p className="font-medium text-sm truncate">{citation.document_title}</p>
              <Badge variant="secondary" className="flex-shrink-0 text-xs">
                {similarityPercentage}%
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground line-clamp-2 mt-1">
              {citation.excerpt}
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="border border-blue-200 rounded-lg p-4 bg-white hover:shadow-md transition-all">
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0">
          <Badge variant="outline" className="bg-blue-100 text-blue-700 border-blue-300">
            [{index}]
          </Badge>
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-2 mb-2">
            <div className="flex items-center gap-2 flex-1 min-w-0">
              <FileText className="w-4 h-4 text-blue-600 flex-shrink-0" />
              <h5 className="font-semibold text-sm truncate">{citation.document_title}</h5>
            </div>
            <Badge variant="secondary" className={`flex-shrink-0 ${relevanceColor}`}>
              Liên quan: {similarityPercentage}%
            </Badge>
          </div>

          {citation.metadata && (
            <div className="flex items-center gap-2 mb-2">
              {citation.metadata.category && (
                <Badge variant="outline" className="text-xs">
                  {citation.metadata.category}
                </Badge>
              )}
              {citation.metadata.file_type && (
                <Badge variant="outline" className="text-xs uppercase">
                  {citation.metadata.file_type}
                </Badge>
              )}
              {citation.metadata.page_number && (
                <span className="text-xs text-muted-foreground">
                  Trang {citation.metadata.page_number}
                </span>
              )}
            </div>
          )}

          <blockquote className="text-sm text-muted-foreground italic border-l-2 border-blue-300 pl-3 py-1">
            "{citation.excerpt}"
          </blockquote>

          <Button
            variant="link"
            size="sm"
            className="mt-2 h-auto p-0 text-blue-600"
            onClick={() => {
              // TODO: Implement navigation to document detail
              console.log('View document:', citation.document_id);
            }}
          >
            <Link2 className="w-3 h-3 mr-1" />
            Xem tài liệu gốc
          </Button>
        </div>
      </div>
    </div>
  );
}

// Helper component to show confidence badge inline
export function ConfidenceBadge({ confidence }: { confidence: CitationsData['confidence'] }) {
  const configs = {
    high: { label: 'Tin cậy', color: 'bg-green-500', icon: <CheckCircle2 className="w-3 h-3" /> },
    medium: { label: 'Trung bình', color: 'bg-yellow-500', icon: <FileText className="w-3 h-3" /> },
    low: { label: 'Thấp', color: 'bg-orange-500', icon: <FileText className="w-3 h-3" /> },
    none: { label: 'Không rõ', color: 'bg-gray-400', icon: <FileText className="w-3 h-3" /> },
  };

  const config = configs[confidence];

  return (
    <Badge variant="outline" className={`${config.color} text-white border-none`}>
      {config.icon}
      <span className="ml-1">{config.label}</span>
    </Badge>
  );
}
