import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Search, Download, DollarSign, TrendingUp, AlertTriangle, CheckCircle, Loader2 } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { StatCard } from '@/components/ui/stat-card';
import { useState, useEffect } from 'react';
import { staffService, StaffFinanceSummary as FinanceSummaryData, Term } from '@/services';
import { toast } from 'sonner';

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(value);
};

export default function StaffFinanceSummary() {
  const [loading, setLoading] = useState(true);
  const [summary, setSummary] = useState<FinanceSummaryData | null>(null);
  const [terms, setTerms] = useState<Term[]>([]);
  const [selectedTermId, setSelectedTermId] = useState<string>('all');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        const termData = await staffService.getTerms();
        setTerms(termData);
      } catch (err) {
        console.error('Error fetching terms:', err);
      }
      fetchSummary();
    };
    init();
  }, []);

  useEffect(() => {
    fetchSummary();
  }, [selectedTermId]);

  const fetchSummary = async () => {
    setLoading(true);
    try {
      const termId = selectedTermId !== 'all' ? Number(selectedTermId) : undefined;
      const data = await staffService.getFinanceSummary(termId);
      setError(null);
      setSummary(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Không thể tải tổng hợp tài chính';
      console.error('Error fetching finance summary:', err);
      setError(message);
      setSummary(null);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <AppLayout title="Tổng hợp tài chính">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  if (!summary || error) {
    return (
      <AppLayout title="Tổng hợp tài chính">
        <div className="space-y-4">
          <div className="text-center text-muted-foreground py-8">{error || 'Không có dữ liệu'}</div>
          <div className="flex justify-center">
            <Button variant="outline" onClick={fetchSummary}>Thử lại</Button>
          </div>
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Tổng hợp tài chính" subtitle="Báo cáo thu học phí theo khóa học">
      <div className="space-y-6">
        <div className="grid gap-4 md:grid-cols-4">
          <StatCard
            title="Tổng thu"
            value={formatCurrency(summary.total_paid)}
            icon={DollarSign}
            iconColor="text-primary"
          />
          <StatCard
            title="Còn nợ"
            value={formatCurrency(summary.total_debt)}
            icon={AlertTriangle}
            iconColor="text-destructive"
          />
          <StatCard
            title="Tỷ lệ thu"
            value={`${summary.payment_rate.toFixed(1)}%`}
            icon={TrendingUp}
            iconColor="text-primary"
          />
          <StatCard
            title="Tổng dự kiến"
            value={formatCurrency(summary.total_expected)}
            icon={CheckCircle}
            iconColor="text-primary"
          />
        </div>

        <div className="flex flex-col sm:flex-row gap-4 justify-between">
          <div className="flex gap-4 flex-1">
            <Select value={selectedTermId} onValueChange={setSelectedTermId}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="Học kỳ" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Tất cả học kỳ</SelectItem>
                {terms.map((term) => (
                  <SelectItem key={term.id} value={String(term.id)}>{term.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input placeholder="Tìm kiếm..." className="pl-9" />
            </div>
          </div>
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Xuất báo cáo
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <DollarSign className="h-5 w-5" />
              Tổng hợp theo khóa
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Khóa</TableHead>
                  <TableHead>Số SV</TableHead>
                  <TableHead>Tổng học phí</TableHead>
                  <TableHead>Đã thu</TableHead>
                  <TableHead>Còn nợ</TableHead>
                  <TableHead>Tỷ lệ</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow>
                  <TableCell className="font-medium">Tất cả</TableCell>
                  <TableCell>--</TableCell>
                  <TableCell>{formatCurrency(summary.total_expected)}</TableCell>
                  <TableCell className="text-primary">{formatCurrency(summary.total_paid)}</TableCell>
                  <TableCell className="text-destructive">{formatCurrency(summary.total_debt)}</TableCell>
                  <TableCell>
                    <Badge variant={summary.payment_rate >= 98 ? 'default' : summary.payment_rate >= 95 ? 'outline' : 'destructive'}>
                      {summary.payment_rate.toFixed(1)}%
                    </Badge>
                  </TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
