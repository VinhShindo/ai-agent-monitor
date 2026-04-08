import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { LucideIcon } from 'lucide-react';

export interface StatCardProps {
  title: string;
  value: string | number;
  icon: LucideIcon;
  iconColor?: string;
  trend?: {
    value: number;
    isPositive: boolean;
  };
  description?: string;
  className?: string;
}

export function StatCard({ title, value, icon: Icon, iconColor = 'text-primary', trend, description, className }: StatCardProps) {
  return (
    <Card className={cn('hover:shadow-md transition-all duration-300 hover:-translate-y-1 overflow-hidden group', className)}>
      <CardContent className="p-6 relative">
        <div className="flex items-start justify-between relative z-10">
          <div className="space-y-2">
            <p className="text-sm font-medium text-muted-foreground">{title}</p>
            <p className="text-3xl font-bold tracking-tight">{value}</p>
            {trend && (
              <p className={cn(
                'text-sm font-medium flex items-center',
                trend.isPositive ? 'text-emerald-600' : 'text-rose-600'
              )}>
                {trend.isPositive ? '+' : ''}{trend.value}%
                <span className="ml-1 text-muted-foreground font-normal">so với kỳ trước</span>
              </p>
            )}
            {description && (
              <p className="text-sm text-muted-foreground line-clamp-1 group-hover:line-clamp-none transition-all">{description}</p>
            )}
          </div>
          <div className={cn(
            "rounded-xl p-3 shrink-0 transition-colors duration-300",
            iconColor.includes('text-') ? iconColor.replace('text-', 'bg-').concat('/10') : 'bg-primary/10'
          )}>
            <Icon className={cn('h-6 w-6', iconColor)} />
          </div>
        </div>
        {/* Subtle background decoration */}
        <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-primary/5 group-hover:scale-150 transition-transform duration-500 blur-2xl" />
      </CardContent>
    </Card>
  );
}
