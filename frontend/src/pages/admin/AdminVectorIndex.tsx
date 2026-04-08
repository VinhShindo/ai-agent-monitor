import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Database, RefreshCw, CheckCircle, Loader2, AlertCircle, Brain, FileText, Check, X } from 'lucide-react';
import { useState, useEffect } from 'react';
import { adminService, SystemHealth } from '@/services/admin.service';
import { documentService } from '@/services/document.service';
import { toast } from 'sonner';

interface IndexSummary {
  id: number;
  name: string;
  type: string;
  records: number;
  lastUpdate: string;
  status: 'synced' | 'syncing' | 'error';
}

export default function AdminVectorIndex() {
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [ragHealth, setRagHealth] = useState<SystemHealth | null>(null);
  const [indexes, setIndexes] = useState<IndexSummary[]>([]);

  const fetchData = async () => {
    try {
      const [ragData, vectorData] = await Promise.all([
        adminService.getRagHealth().catch(() => null),
        adminService.getVectorIndexes().catch(() => ({ indexes: [], total: 0 })),
      ]);

      setRagHealth(ragData);

      // If backend returns actual indexes, use them. Otherwise generate summary from RAG health
      if (vectorData.indexes && vectorData.indexes.length > 0) {
        setIndexes(vectorData.indexes);
      } else if (ragData) {
        // Generate a summary index entry from RAG health data
        setIndexes([{
          id: 1,
          name: 'documents_index',
          type: 'Tài liệu',
          records: ragData.total_chunks || 0,
          lastUpdate: new Date().toLocaleString('vi-VN'),
          status: ragData.status === 'healthy' ? 'synced' : 'error'
        }]);
      }
    } catch (error) {
      console.error('Error fetching vector index data:', error);
      toast.error('Lỗi khi tải dữ liệu');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleSyncAll = async () => {
    setSyncing(true);
    try {
      await adminService.syncVectorIndex();
      toast.success('Đã bắt đầu sync tất cả indexes');
      // Refresh after a short delay
      setTimeout(() => fetchData(), 2000);
    } catch (error) {
      console.error('Error syncing:', error);
      toast.error('Lỗi khi sync vector index');
    } finally {
      setSyncing(false);
    }
  };

  const handleSyncIndex = async (indexName: string) => {
    try {
      await adminService.syncVectorIndex(indexName);
      toast.success(`Đã bắt đầu sync index: ${indexName}`);
      setTimeout(() => fetchData(), 2000);
    } catch (error) {
      console.error('Error syncing index:', error);
      toast.error('Lỗi khi sync index');
    }
  };

  const getStatusBadge = (status: 'synced' | 'syncing' | 'error') => {
    switch (status) {
      case 'synced':
        return <Badge className="bg-green-500"><CheckCircle className="h-3 w-3 mr-1" />Đã sync</Badge>;
      case 'syncing':
        return <Badge className="bg-blue-500"><Loader2 className="h-3 w-3 mr-1 animate-spin" />Đang sync</Badge>;
      case 'error':
        return <Badge variant="destructive"><AlertCircle className="h-3 w-3 mr-1" />Lỗi</Badge>;
    }
  };

  if (loading) {
    return (
      <AppLayout title="Vector Index" subtitle="Quản lý index cho AI search">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Vector Index" subtitle="Quản lý index cho AI search">
      <div className="space-y-6">
        {/* RAG Status Card */}
        {ragHealth && (
          <Card className={ragHealth.status === 'healthy' ? 'border-green-200 bg-green-50' : 
                          ragHealth.status === 'degraded' ? 'border-yellow-200 bg-yellow-50' :
                          'border-red-200 bg-red-50'}>
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <Brain className={`h-5 w-5 mt-0.5 ${
                  ragHealth.status === 'healthy' ? 'text-green-600' :
                  ragHealth.status === 'degraded' ? 'text-yellow-600' : 'text-red-600'
                }`} />
                <div className="flex-1">
                  <h3 className="font-semibold text-sm">RAG Service Status</h3>
                  <div className="grid grid-cols-3 gap-4 mt-2 text-sm">
                    <div>
                      <span className="text-muted-foreground">Embedding Model:</span>
                      <span className="ml-2 font-medium inline-flex items-center gap-1">
                        {ragHealth.embedding_model === 'ok' ? (
                          <><Check className="h-3.5 w-3.5 text-emerald-600" /> OK</>
                        ) : (
                          <><X className="h-3.5 w-3.5 text-red-600" /> Error</>
                        )}
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">ChromaDB:</span>
                      <span className="ml-2 font-medium inline-flex items-center gap-1">
                        {ragHealth.chroma_db === 'ok' ? (
                          <><Check className="h-3.5 w-3.5 text-emerald-600" /> OK</>
                        ) : (
                          <><X className="h-3.5 w-3.5 text-red-600" /> Error</>
                        )}
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Total Chunks:</span>
                      <span className="ml-2 font-medium">{ragHealth.total_chunks?.toLocaleString() || 0}</span>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Actions */}
        <div className="flex justify-end">
          <Button onClick={handleSyncAll} disabled={syncing}>
            <RefreshCw className={`h-4 w-4 mr-2 ${syncing ? 'animate-spin' : ''}`} />
            {syncing ? 'Đang sync...' : 'Sync tất cả'}
          </Button>
        </div>

        {/* Index Table */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Database className="h-5 w-5" />
              Danh sách Index
            </CardTitle>
          </CardHeader>
          <CardContent>
            {indexes.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground">
                <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>Chưa có dữ liệu index nào</p>
                <p className="text-sm mt-2">Upload tài liệu để bắt đầu tạo vector embeddings</p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Tên index</TableHead>
                    <TableHead>Loại</TableHead>
                    <TableHead>Số records</TableHead>
                    <TableHead>Cập nhật</TableHead>
                    <TableHead>Trạng thái</TableHead>
                    <TableHead className="text-right">Thao tác</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {indexes.map((idx) => (
                    <TableRow key={idx.id}>
                      <TableCell className="font-medium">{idx.name}</TableCell>
                      <TableCell>{idx.type}</TableCell>
                      <TableCell>{idx.records.toLocaleString()}</TableCell>
                      <TableCell>{idx.lastUpdate}</TableCell>
                      <TableCell>{getStatusBadge(idx.status)}</TableCell>
                      <TableCell className="text-right">
                        <Button 
                          variant="ghost" 
                          size="sm"
                          onClick={() => handleSyncIndex(idx.name)}
                        >
                          <RefreshCw className="h-4 w-4" />
                        </Button>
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
