import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Search, ArrowUpRight, ArrowDownLeft, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { studentService, type Transaction } from '@/services';
import { toast } from 'sonner';

const typeConfig: Record<string, { label: string; icon: typeof ArrowUpRight; className: string }> = {
  payment: { label: 'Thanh toán', icon: ArrowUpRight, className: 'text-destructive' },
  refund: { label: 'Hoàn tiền', icon: ArrowDownLeft, className: 'text-green-600' },
  scholarship: { label: 'Học bổng', icon: ArrowDownLeft, className: 'text-primary' },
};

function getConfig(type: string) {
  return typeConfig[type] ?? { label: type, icon: ArrowUpRight, className: 'text-muted-foreground' };
}

export default function StudentFinanceHistory() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState('all');

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const data = await studentService.getFinanceHistory();
        setTransactions(data);
      } catch {
        toast.error('Không thể tải lịch sử giao dịch');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const filtered = transactions.filter((txn) => {
    const matchesSearch =
      (txn.note ?? '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (txn.reference_code ?? '').toLowerCase().includes(searchTerm.toLowerCase());
    const matchesType = typeFilter === 'all' || txn.transaction_type === typeFilter;
    return matchesSearch && matchesType;
  });

  const totalPaid = transactions.filter((t) => t.transaction_type === 'payment').reduce((s, t) => s + t.amount, 0);
  const totalRefund = transactions.filter((t) => t.transaction_type === 'refund').reduce((s, t) => s + t.amount, 0);
  const totalScholarship = transactions.filter((t) => t.transaction_type === 'scholarship').reduce((s, t) => s + t.amount, 0);

  return (
    <AppLayout title="Lịch sử giao dịch" subtitle="Xem lại tất cả giao dịch học phí">
      <div className="space-y-6">
        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-destructive/10 p-3">
                  <ArrowUpRight className="h-5 w-5 text-destructive" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{(totalPaid / 1_000_000).toFixed(1)}M</p>
                  <p className="text-xs text-muted-foreground">Tổng đã thanh toán</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-green-100 p-3">
                  <ArrowDownLeft className="h-5 w-5 text-green-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-green-600">{(totalRefund / 1_000_000).toFixed(1)}M</p>
                  <p className="text-xs text-muted-foreground">Đã hoàn tiền</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <ArrowDownLeft className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-primary">{(totalScholarship / 1_000_000).toFixed(1)}M</p>
                  <p className="text-xs text-muted-foreground">Học bổng nhận được</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Danh sách giao dịch</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-4 mb-6">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Tìm kiếm..."
                  className="pl-9"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
              <Select value={typeFilter} onValueChange={setTypeFilter}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="Loại giao dịch" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tất cả</SelectItem>
                  <SelectItem value="payment">Thanh toán</SelectItem>
                  <SelectItem value="refund">Hoàn tiền</SelectItem>
                  <SelectItem value="scholarship">Học bổng</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {loading ? (
              <div className="flex items-center justify-center py-10 text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Đang tải...
              </div>
            ) : filtered.length === 0 ? (
              <p className="text-center text-muted-foreground py-10">Chưa có giao dịch nào</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Ngày</TableHead>
                    <TableHead>Ghi chú</TableHead>
                    <TableHead>Phương thức</TableHead>
                    <TableHead>Mã tham chiếu</TableHead>
                    <TableHead>Loại</TableHead>
                    <TableHead className="text-right">Số tiền</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filtered.map((txn) => {
                    const config = getConfig(txn.transaction_type);
                    const Icon = config.icon;
                    return (
                      <TableRow key={txn.id}>
                        <TableCell>
                          {new Date(txn.transaction_date).toLocaleDateString('vi-VN')}
                        </TableCell>
                        <TableCell className="max-w-[300px] truncate">{txn.note || '—'}</TableCell>
                        <TableCell>{txn.payment_method || '—'}</TableCell>
                        <TableCell className="font-mono text-sm">{txn.reference_code || '—'}</TableCell>
                        <TableCell>
                          <Badge variant="outline">{config.label}</Badge>
                        </TableCell>
                        <TableCell className={`text-right font-medium ${config.className}`}>
                          <span className="flex items-center justify-end gap-1">
                            <Icon className="h-4 w-4" />
                            {txn.amount.toLocaleString()}đ
                          </span>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
