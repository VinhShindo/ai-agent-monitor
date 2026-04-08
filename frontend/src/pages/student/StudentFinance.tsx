import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { CreditCard, Clock, CheckCircle2, AlertTriangle, Download, Printer, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { useState, useEffect } from 'react';
import { studentService, FinanceSummary, Transaction } from '@/services';

export default function StudentFinance() {
  const [loading, setLoading] = useState(true);
  const [finance, setFinance] = useState<FinanceSummary | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [financeData, transactionsData] = await Promise.all([
          studentService.getFinance(),
          studentService.getFinanceHistory(),
        ]);
        setFinance(financeData);
        setTransactions(transactionsData);
      } catch (error) {
        console.error('Error fetching finance data:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <AppLayout title="Học phí">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  const totalAmount = finance?.tuition_fee || 0;
  const paidAmount = finance?.paid_amount || 0;
  const debtAmount = finance?.debt_amount || 0;
  const paidPercentage = totalAmount > 0 ? Math.round((paidAmount / totalAmount) * 100) : 0;

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('vi-VN');
  };

  return (
    <AppLayout title="Học phí" subtitle="Quản lý học phí và thanh toán">
      <div className="space-y-6">
        {/* Summary cards */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-primary/10 p-3">
                  <CreditCard className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{(totalAmount / 1000000).toFixed(1)}M</p>
                  <p className="text-xs text-muted-foreground">Tổng học phí</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-green-100 p-3">
                  <CheckCircle2 className="h-5 w-5 text-green-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-green-600">{(paidAmount / 1000000).toFixed(1)}M</p>
                  <p className="text-xs text-muted-foreground">Đã thanh toán</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-destructive/10 p-3">
                  <AlertTriangle className="h-5 w-5 text-destructive" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-destructive">{(debtAmount / 1000000).toFixed(1)}M</p>
                  <p className="text-xs text-muted-foreground">Còn nợ</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-yellow-100 p-3">
                  <Clock className="h-5 w-5 text-yellow-600" />
                </div>
                <div>
                  <p className="text-lg font-bold">{finance?.payment_deadline ? formatDate(finance.payment_deadline) : 'N/A'}</p>
                  <p className="text-xs text-muted-foreground">Hạn thanh toán</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Payment progress */}
          <Card className="lg:col-span-2">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>{finance?.term || 'Học kỳ hiện tại'}</CardTitle>
              <Badge className={finance?.status === 'paid' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}>
                {finance?.status === 'paid' ? 'Đã thanh toán' : 'Chưa hoàn tất'}
              </Badge>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Progress bar */}
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Tiến độ thanh toán</span>
                  <span className="font-medium">{paidPercentage}%</span>
                </div>
                <Progress value={paidPercentage} className="h-3" />
                <div className="flex justify-between text-sm text-muted-foreground">
                  <span>Đã thanh toán: {paidAmount.toLocaleString()}đ</span>
                  <span>Còn lại: {debtAmount.toLocaleString()}đ</span>
                </div>
              </div>

              {/* Fee summary */}
              <div className="space-y-3">
                <h4 className="font-semibold">Chi tiết học phí</h4>
                <div className="flex justify-between text-sm py-2 border-b">
                  <span>Học phí</span>
                  <span className="font-medium">{(finance?.tuition_fee || 0).toLocaleString()}đ</span>
                </div>
                {(finance?.discount || 0) > 0 && (
                  <div className="flex justify-between text-sm py-2 border-b text-green-600">
                    <span>Giảm giá/Miễn giảm</span>
                    <span className="font-medium">-{(finance?.discount || 0).toLocaleString()}đ</span>
                  </div>
                )}
                <div className="flex justify-between font-semibold pt-2 text-lg">
                  <span>Tổng cộng</span>
                  <span className="text-primary">{totalAmount.toLocaleString()}đ</span>
                </div>
              </div>

              <div className="flex gap-3">
                <Button className="flex-1" onClick={() => toast.info('Tính năng thanh toán đang được phát triển')}>
                  <CreditCard className="mr-2 h-4 w-4" />
                  Thanh toán ngay
                </Button>
                <Button variant="outline" onClick={() => toast.info('Tính năng in hóa đơn đang được phát triển')}>
                  <Printer className="mr-2 h-4 w-4" />
                  In hóa đơn
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Payment methods */}
          <Card>
            <CardHeader>
              <CardTitle>Phương thức thanh toán</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <Button variant="outline" className="w-full justify-start h-auto p-4" onClick={() => toast.info('Mở cổng thanh toán VNPay...')}>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                    <span className="text-red-600 font-bold text-sm">VN</span>
                  </div>
                  <div className="text-left">
                    <p className="font-medium">VNPay</p>
                    <p className="text-xs text-muted-foreground">ATM / Visa / QR</p>
                  </div>
                </div>
              </Button>
              <Button variant="outline" className="w-full justify-start h-auto p-4" onClick={() => toast.info('Mở MoMo...')}>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-pink-100 rounded-lg flex items-center justify-center">
                    <span className="text-pink-600 font-bold text-sm">M</span>
                  </div>
                  <div className="text-left">
                    <p className="font-medium">MoMo</p>
                    <p className="text-xs text-muted-foreground">Ví điện tử</p>
                  </div>
                </div>
              </Button>
              <Button variant="outline" className="w-full justify-start h-auto p-4" onClick={() => toast.info('Hiển thị thông tin chuyển khoản...')}>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                    <span className="text-blue-600 font-bold text-sm">CK</span>
                  </div>
                  <div className="text-left">
                    <p className="font-medium">Chuyển khoản</p>
                    <p className="text-xs text-muted-foreground">Ngân hàng</p>
                  </div>
                </div>
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* Payment history */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Lịch sử thanh toán</CardTitle>
            <Button variant="outline" size="sm" onClick={() => toast.info('Tính năng xuất Excel đang được phát triển')}>
              <Download className="mr-2 h-4 w-4" />
              Xuất Excel
            </Button>
          </CardHeader>
          <CardContent>
            {transactions.length === 0 ? (
              <p className="text-center text-muted-foreground py-8">Chưa có lịch sử giao dịch</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Mã giao dịch</TableHead>
                    <TableHead>Ngày</TableHead>
                    <TableHead>Phương thức</TableHead>
                    <TableHead className="text-right">Số tiền</TableHead>
                    <TableHead>Loại</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {transactions.map((tx) => (
                    <TableRow key={tx.id}>
                      <TableCell className="font-mono">{tx.reference_code || `TX${tx.id}`}</TableCell>
                      <TableCell>{formatDate(tx.transaction_date)}</TableCell>
                      <TableCell>{tx.payment_method || 'N/A'}</TableCell>
                      <TableCell className="text-right font-medium">{tx.amount.toLocaleString()}đ</TableCell>
                      <TableCell>
                        <Badge className={tx.transaction_type === 'payment' ? 'bg-green-100 text-green-700' : 'bg-blue-100 text-blue-700'}>
                          {tx.transaction_type === 'payment' ? 'Thanh toán' : tx.transaction_type}
                        </Badge>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
