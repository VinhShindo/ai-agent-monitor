import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Separator } from '@/components/ui/separator';
import {
  CheckCircle2,
  AlertTriangle,
  Star,
  Clock,
  BookOpen,
  TrendingUp,
  Calendar,
  ThumbsUp,
  ThumbsDown,
  Target,
  Zap,
  PartyPopper,
} from 'lucide-react';
import { RegistrationOption } from '@/services';
import { cn } from '@/lib/utils';

interface RegistrationPlanningCardProps {
  option: RegistrationOption;
  isRecommended?: boolean;
  onSelect?: () => void;
  isSelected?: boolean;
}

export function RegistrationPlanningCard({
  option,
  isRecommended = false,
  onSelect,
  isSelected = false,
}: RegistrationPlanningCardProps) {
  // Map option_id to colors and icons
  const optionStyles = {
    A: {
      color: 'blue',
      bgClass: 'bg-blue-50 border-blue-200',
      badgeClass: 'bg-blue-500',
      icon: Target,
    },
    B: {
      color: 'green',
      bgClass: 'bg-green-50 border-green-200',
      badgeClass: 'bg-green-500',
      icon: Zap,
    },
    C: {
      color: 'purple',
      bgClass: 'bg-purple-50 border-purple-200',
      badgeClass: 'bg-purple-500',
      icon: PartyPopper,
    },
  };

  const style = optionStyles[option.option_id as keyof typeof optionStyles] || optionStyles.A;
  const OptionIcon = style.icon;

  return (
    <Card
      className={cn(
        'relative transition-all hover:shadow-lg',
        isSelected && 'ring-2 ring-primary',
        isRecommended && 'border-primary'
      )}
    >
      {isRecommended && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2">
          <Badge className="bg-yellow-500 text-white">
            <Star className="w-3 h-3 mr-1" />
            Được khuyến nghị
          </Badge>
        </div>
      )}

      <CardHeader className={cn('pb-3', style.bgClass)}>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-white/70 border flex items-center justify-center">
              <OptionIcon className="h-5 w-5" />
            </div>
            <div>
              <CardTitle className="flex items-center gap-2">
                Phương án {option.option_id}
                <Badge variant="secondary" className={style.badgeClass + ' text-white'}>
                  {option.total_credits} TC
                </Badge>
              </CardTitle>
              <CardDescription className="mt-1">{option.option_name}</CardDescription>
            </div>
          </div>
          <Badge variant="outline" className="ml-auto">
            Score: {option.recommendation_score}/100
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="space-y-4 pt-4">
        {/* Courses List */}
        <div>
          <h4 className="text-sm font-semibold mb-3 flex items-center gap-2">
            <BookOpen className="w-4 h-4" />
            Các môn học ({option.courses.length} môn)
          </h4>
          <div className="space-y-2">
            {option.courses.map((course, idx) => (
              <div key={idx} className="flex items-start gap-2 p-2 rounded border bg-white">
                <CheckCircle2 className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-sm truncate">
                    {course.course_code} - {course.course_name}
                  </div>
                  <div className="text-xs text-muted-foreground flex items-center gap-3">
                    <span>{course.credits} tín chỉ</span>
                    {course.instructor && (
                      <span className="truncate">GV: {course.instructor}</span>
                    )}
                    {course.schedule && course.schedule.length > 0 && (
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {course.schedule.length} buổi/tuần
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <Separator />

        {/* Workload & Quality */}
        <div className="grid grid-cols-2 gap-3">
          <div className="flex items-center gap-2 text-sm">
            <TrendingUp className="w-4 h-4 text-blue-500" />
            <div>
              <p className="text-xs text-muted-foreground">Tải học</p>
              <p className="font-medium">{option.estimated_workload}</p>
            </div>
          </div>
          {option.schedule_quality_score !== undefined && (
            <div className="flex items-center gap-2 text-sm">
              <Calendar className="w-4 h-4 text-purple-500" />
              <div>
                <p className="text-xs text-muted-foreground">Lịch học</p>
                <p className="font-medium">{option.schedule_quality_score}/10</p>
              </div>
            </div>
          )}
        </div>

        <Separator />

        {/* Pros */}
        {option.pros.length > 0 && (
          <div>
            <h4 className="text-sm font-semibold mb-2 flex items-center gap-2 text-green-700">
              <ThumbsUp className="w-4 h-4" />
              Ưu điểm
            </h4>
            <ul className="space-y-1.5">
              {option.pros.map((pro, idx) => (
                <li key={idx} className="text-sm flex items-start gap-2">
                  <CheckCircle2 className="w-3.5 h-3.5 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>{pro}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Cons */}
        {option.cons.length > 0 && (
          <div>
            <h4 className="text-sm font-semibold mb-2 flex items-center gap-2 text-orange-700">
              <ThumbsDown className="w-4 h-4" />
              Nhược điểm
            </h4>
            <ul className="space-y-1.5">
              {option.cons.map((con, idx) => (
                <li key={idx} className="text-sm flex items-start gap-2">
                  <span className="text-orange-500 mt-0.5 flex-shrink-0">•</span>
                  <span>{con}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Risks */}
        {option.risks.length > 0 && (
          <Alert variant="destructive" className="bg-red-50 border-red-200">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>
              <div className="font-semibold mb-1">Rủi ro cần lưu ý:</div>
              <ul className="space-y-1">
                {option.risks.map((risk, idx) => (
                  <li key={idx} className="text-sm">
                    • {risk}
                  </li>
                ))}
              </ul>
            </AlertDescription>
          </Alert>
        )}

        {/* Action Button */}
        {onSelect && (
          <Button
            onClick={onSelect}
            className="w-full"
            variant={isSelected ? 'default' : 'outline'}
          >
            {isSelected ? (
              <>
                <CheckCircle2 className="w-4 h-4 mr-2" />
                Đã chọn
              </>
            ) : (
              'Chọn phương án này'
            )}
          </Button>
        )}
      </CardContent>
    </Card>
  );
}

// Component to display all registration options
interface RegistrationOptionsProps {
  options: RegistrationOption[];
  onSelectOption?: (optionId: string) => void;
  selectedOptionId?: string;
}

export function RegistrationOptions({
  options,
  onSelectOption,
  selectedOptionId,
}: RegistrationOptionsProps) {
  if (!options || options.length === 0) {
    return (
      <Card>
        <CardContent className="pt-6 text-center text-muted-foreground">
          <Calendar className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p>Không có phương án đăng ký nào được tạo.</p>
        </CardContent>
      </Card>
    );
  }

  // Find recommended option (highest score)
  const recommendedOption = options.reduce((prev, current) =>
    current.recommendation_score > prev.recommendation_score ? current : prev
  );

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Phương án đăng ký học phần</h2>
          <p className="text-muted-foreground">
            AI Agent đã phân tích và đề xuất {options.length} phương án phù hợp
          </p>
        </div>
      </div>

      <Alert>
        <Star className="h-4 w-4 text-yellow-500" />
        <AlertDescription>
          Phương án <strong>{recommendedOption.option_id}</strong> được AI khuyến nghị với điểm số{' '}
          <strong>{recommendedOption.recommendation_score}/100</strong> dựa trên phân tích tổng hợp
          về tiến độ học tập và rủi ro.
        </AlertDescription>
      </Alert>

      <div className="grid gap-6 md:grid-cols-1 lg:grid-cols-3">
        {options.map((option) => (
          <RegistrationPlanningCard
            key={option.option_id}
            option={option}
            isRecommended={option.option_id === recommendedOption.option_id}
            onSelect={() => onSelectOption?.(option.option_id)}
            isSelected={selectedOptionId === option.option_id}
          />
        ))}
      </div>
    </div>
  );
}
