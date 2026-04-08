import { useEffect, useState } from 'react';
import { Button } from '@/components/ui/button';
import { api } from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import { Navigate, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  ExternalLink,
  Loader2,
  RefreshCw,
} from 'lucide-react';

interface OpenMAICStatusResponse {
  service: string;
  base_url: string;
  health_url: string;
  online: boolean;
  status_code: number | null;
  message: string;
  checked_at: string;
}

const FALLBACK_OPENMAIC_URL = 'http://localhost:11177';

const withLightTheme = (rawUrl: string) => {
  try {
    const url = new URL(rawUrl);
    url.searchParams.set('theme', 'light');
    return url.toString();
  } catch {
    return `${rawUrl}${rawUrl.includes('?') ? '&' : '?'}theme=light`;
  }
};

export default function OpenMAICPage() {
  const { isAuthenticated, loading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [status, setStatus] = useState<OpenMAICStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  const fetchStatus = async (isInitial = false) => {
    if (isInitial) {
      setLoading(true);
    } else {
      setRefreshing(true);
    }

    setError('');

    try {
      const data = await api.get<OpenMAICStatusResponse>('/integrations/openmaic/status');
      setStatus(data);
    } catch (err: any) {
      setError(err?.message || 'Không thể lấy trạng thái EduConnectX');
      setStatus((prev) =>
        prev || {
          service: 'EduConnectX',
          base_url: FALLBACK_OPENMAIC_URL,
          health_url: `${FALLBACK_OPENMAIC_URL}/`,
          online: false,
          status_code: null,
          message: 'EduConnectX chưa sẵn sàng',
          checked_at: new Date().toISOString(),
        }
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchStatus(true);
  }, []);

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 rounded-full border-4 border-primary border-t-transparent animate-spin" />
          <p className="text-sm text-slate-500">Đang tải...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  const openMaicUrl = status?.base_url || FALLBACK_OPENMAIC_URL;
  const lightModeUrl = withLightTheme(openMaicUrl);

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-slate-100 to-white overflow-hidden">
      <header className="shrink-0 flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4 shadow-sm">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon"
            className="rounded-full border border-slate-200"
            onClick={() => navigate(-1)}
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.4em] text-sky-600">EduConnectX</p>
            <h1 className="text-2xl font-semibold text-slate-900">EduConnectX Classroom</h1>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => fetchStatus(false)}
            disabled={loading || refreshing}
          >
            {refreshing ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <RefreshCw className="mr-2 h-4 w-4" />}
            Làm mới
          </Button>
          <Button
            size="sm"
            className="bg-sky-600 hover:bg-sky-700"
            onClick={() => window.open(lightModeUrl, '_blank', 'noopener,noreferrer')}
          >
            <ExternalLink className="mr-2 h-4 w-4" />
            Mở EduConnectX
          </Button>
        </div>
      </header>

      <main className="flex-1 min-h-0 p-4 md:p-6">
        <div className="h-full overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-md">
          <iframe
            title="EduConnectX Classroom"
            src={lightModeUrl}
            className="h-full min-h-[560px] w-full border-0 bg-white"
          />
        </div>

        {error && (
          <div className="mt-3 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-800">
            {error}
          </div>
        )}
      </main>
    </div>
  );
}
