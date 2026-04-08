import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  BookOpen,
  Bot,
  Brain,
  Search,
  ChevronRight,
  Copy,
  Check,
  Printer,
  FileDown,
  Users,
  GraduationCap,
  UserCheck,
  Shield,
  Database,
  Network,
  Clock,
  Sparkles,
  ArrowLeft,
} from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import mermaid from 'mermaid';
import { toast } from 'sonner';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';

interface SectionMeta {
  id: string;
  title: string;
  summary: string;
  priority: 'Cao' | 'Trung bình' | 'Thấp';
  keywords: string[];
}

interface MermaidDiagramProps {
  title: string;
  chart: string;
}

let mermaidInitialized = false;

function MermaidDiagram({ title, chart }: MermaidDiagramProps) {
  const [svg, setSvg] = useState<string>('');

  useEffect(() => {
    let mounted = true;

    const renderChart = async () => {
      try {
        if (!mermaidInitialized) {
          mermaid.initialize({
            startOnLoad: false,
            theme: 'default',
            securityLevel: 'loose',
            fontFamily: 'Inter, system-ui, sans-serif',
          });
          mermaidInitialized = true;
        }

        const id = `mermaid-${Math.random().toString(36).slice(2)}`;
        const result = await mermaid.render(id, chart);
        if (mounted) setSvg(result.svg);
      } catch (error) {
        console.error('Mermaid render failed', error);
        if (mounted) {
          setSvg('');
        }
      }
    };

    renderChart();
    return () => {
      mounted = false;
    };
  }, [chart]);

  return (
    <Card className="border-blue-200/60 bg-gradient-to-br from-white to-blue-50/60">
      <CardHeader className="pb-2">
        <CardTitle className="text-base text-slate-800">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {svg ? (
          <div className="overflow-x-auto rounded-lg bg-white p-3" dangerouslySetInnerHTML={{ __html: svg }} />
        ) : (
          <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
            Không thể render biểu đồ Mermaid.
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function CodeBlock({ code, language = 'bash' }: { code: string; language?: string }) {
  const [copied, setCopied] = useState(false);

  const copyCode = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
      toast.success('Đã copy code');
    } catch {
      toast.error('Không thể copy code');
    }
  };

  return (
    <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-950 text-slate-100">
      <div className="flex items-center justify-between border-b border-slate-700 px-3 py-2 text-xs text-slate-300">
        <span>{language}</span>
        <Button type="button" variant="ghost" size="sm" className="h-7 text-slate-100 hover:bg-slate-800" onClick={copyCode}>
          {copied ? <Check className="mr-1 h-3.5 w-3.5" /> : <Copy className="mr-1 h-3.5 w-3.5" />}
          {copied ? 'Copied' : 'Copy'}
        </Button>
      </div>
      <pre className="max-h-[420px] overflow-auto p-4 text-xs leading-relaxed md:text-sm">
        <code>{code}</code>
      </pre>
    </div>
  );
}

const sections: SectionMeta[] = [
  {
    id: 'overview',
    title: '1. Overview',
    summary: 'Giới thiệu DNU-AIMAS, vai trò người dùng, năng lực cốt lõi và kiến trúc tổng thể.',
    priority: 'Cao',
    keywords: ['overview', 'roles', 'architecture', 'multi-agent'],
  },
  {
    id: 'agent-system',
    title: '2. Agent System',
    summary: 'Cấu trúc Orchestrator và các specialized agents, ReAct loop, Planning Agent.',
    priority: 'Cao',
    keywords: ['orchestrator', 'analytics', 'academic', 'schedule', 'rag', 'react'],
  },
  {
    id: 'tool-system',
    title: '3. Tool System',
    summary: 'Danh mục công cụ dữ liệu, tính toán, RAG và ví dụ I/O.',
    priority: 'Cao',
    keywords: ['tools', 'query_student_grades', 'rag_search_documents'],
  },
  {
    id: 'rag-kb',
    title: '4. RAG & Knowledge Base',
    summary: 'Pipeline upload/chunk/embed/retrieve và cấu trúc tri thức học vụ FIT-DNU.',
    priority: 'Trung bình',
    keywords: ['rag', 'chromadb', 'embedding', 'knowledge base'],
  },
  {
    id: 'memory',
    title: '5. Memory System',
    summary: 'Hybrid memory: short-term, long-term, episodic, token budget management.',
    priority: 'Trung bình',
    keywords: ['memory', 'conversation', 'session', 'summarization'],
  },
  {
    id: 'models',
    title: '6. Model Selection',
    summary: 'So sánh Gemini 2.0 Flash và DeepSeek R1 theo tốc độ và độ sâu suy luận.',
    priority: 'Trung bình',
    keywords: ['model', 'gemini', 'deepseek', 'performance'],
  },
  {
    id: 'api-reference',
    title: '7. API Reference',
    summary: 'Endpoints chính theo vai trò với request/response mẫu.',
    priority: 'Trung bình',
    keywords: ['api', 'students', 'advisors', 'admin', 'auth'],
  },
  {
    id: 'user-guides',
    title: '8. User Guides',
    summary: 'Hướng dẫn thao tác cho Sinh viên, Giảng viên, Cố vấn, Quản trị viên.',
    priority: 'Cao',
    keywords: ['guide', 'student', 'lecturer', 'advisor', 'admin'],
  },
  {
    id: 'technical-guide',
    title: '9. Technical Guide',
    summary: 'Setup dev stack, migration, thêm agent/tool mới, testing và tối ưu hiệu năng.',
    priority: 'Thấp',
    keywords: ['developer', 'setup', 'migration', 'testing', 'performance'],
  },
  {
    id: 'faq',
    title: '10. FAQ & Troubleshooting',
    summary: 'Các câu hỏi thường gặp, lỗi phổ biến và kênh hỗ trợ.',
    priority: 'Thấp',
    keywords: ['faq', 'troubleshooting', 'support'],
  },
];

const architectureChart = `flowchart TD
  A[Client UI: Student/Advisor/Lecturer/Staff/Admin] --> B[FastAPI Gateway]
  B --> C[Multi-Agent Orchestrator]
  C --> D[Analytics Agent]
  C --> E[Academic Agent]
  C --> F[Schedule Agent]
  C --> G[RAG Agent]
  C --> H[General Agent]
  C --> I[Planning Agent]
  D --> J[(PostgreSQL)]
  E --> J
  F --> J
  G --> K[(ChromaDB + Embeddings)]
  I --> J
  C --> L[Hybrid Memory Service]
  L --> M[(Short-term + Long-term Memory)]`;

const reactChart = `flowchart LR
  T[Thought] --> A[Action]
  A --> O[Observation]
  O --> T
  O --> R{Done?}
  R -- No --> T
  R -- Yes --> F[Final Answer + Task/Plan]`;

export default function DocumentationPage() {
  const { isAuthenticated, user, loading } = useAuth();
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [version, setVersion] = useState('v1.0.0');

  const filteredSections = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return sections;
    return sections.filter((section) => {
      const haystack = `${section.title} ${section.summary} ${section.keywords.join(' ')}`.toLowerCase();
      return haystack.includes(q);
    });
  }, [search]);

  const printDoc = () => {
    window.print();
  };

  const goBack = () => {
    if (window.history.length > 1) {
      navigate(-1);
      return;
    }
    navigate(user ? `/${user.role}/dashboard` : '/login');
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <p className="text-sm text-slate-500">Đang tải tài liệu...</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-blue-50/50">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur">
        <div className="mx-auto flex w-full max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-3 md:px-6">
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" onClick={goBack}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Quay lại
            </Button>
            <div>
              <p className="text-sm font-semibold text-slate-900">Documentation</p>
              <p className="text-xs text-slate-500">EduConnect - Đại Nam University AI Multi-Agent System</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              className="h-9 rounded-md border border-slate-200 bg-white px-3 text-sm"
            >
              <option value="v1.0.0">v1.0.0</option>
              <option value="v1.1.0-beta">v1.1.0-beta</option>
            </select>
            <Button variant="outline" size="sm" onClick={printDoc}>
              <Printer className="mr-2 h-4 w-4" />
              Print / Export PDF
            </Button>
            <Button variant="default" size="sm" asChild>
              <a href="https://github.com" target="_blank" rel="noreferrer">
                <FileDown className="mr-2 h-4 w-4" />
                Edit this page
              </a>
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-[1600px] px-4 py-6 md:px-6">
        <div className="rounded-2xl border border-blue-200/70 bg-gradient-to-r from-blue-50 via-white to-emerald-50 p-6 shadow-sm">
        <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-blue-300 bg-white px-3 py-1 text-xs font-semibold text-blue-700">
          <Sparkles className="h-3.5 w-3.5" />
          Khoa Công nghệ Thông tin - Trường Đại học Đại Nam
        </div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-900 md:text-3xl">DNU-AIMAS Documentation Hub</h2>
        <p className="mt-3 max-w-4xl text-sm leading-relaxed text-slate-600 md:text-base">
          Tài liệu chính thức cho hệ thống AI Multi-Agent hỗ trợ cố vấn học tập và quản lý sinh viên.
          Nội dung ưu tiên cho vai trò Student, Advisor, Lecturer, Staff, Admin với cả phần tổng quan lẫn hướng dẫn kỹ thuật.
        </p>
        <div className="mt-5 grid gap-3 md:grid-cols-5">
          {[
            { icon: GraduationCap, label: 'Student' },
            { icon: UserCheck, label: 'Advisor' },
            { icon: Users, label: 'Lecturer' },
            { icon: Database, label: 'Staff' },
            { icon: Shield, label: 'Admin' },
          ].map((item) => (
            <div key={item.label} className="flex items-center gap-2 rounded-xl border border-white/70 bg-white/80 px-3 py-2 text-sm text-slate-700">
              <item.icon className="h-4 w-4 text-blue-600" />
              {item.label}
            </div>
          ))}
        </div>
      </div>

        <div className="mt-6 grid gap-6 xl:grid-cols-[280px,1fr]">
        <aside className="xl:sticky xl:top-4 xl:h-[calc(100vh-170px)]">
          <Card className="h-full border-slate-200">
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Mục lục</CardTitle>
              <CardDescription>Tìm nhanh theo tên hoặc từ khóa</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search docs..." className="pl-9" />
              </div>
              <div className="max-h-[60vh] space-y-1 overflow-auto pr-1">
                {filteredSections.map((section) => (
                  <a
                    key={section.id}
                    href={`#${section.id}`}
                    className="group flex items-start gap-2 rounded-md px-2 py-2 text-sm text-slate-700 hover:bg-blue-50 hover:text-blue-700"
                  >
                    <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-slate-400 group-hover:text-blue-600" />
                    <span className="leading-snug">{section.title}</span>
                  </a>
                ))}
                {filteredSections.length === 0 && (
                  <p className="rounded-md border border-dashed border-slate-200 p-3 text-xs text-slate-500">Không tìm thấy section phù hợp.</p>
                )}
              </div>
            </CardContent>
          </Card>
        </aside>

        <section className="space-y-8">
          <Card id="overview" className="scroll-mt-20 border-blue-200/60">
            <CardHeader>
              <div className="mb-2 flex items-center gap-2 text-xs text-slate-500">
                <BookOpen className="h-4 w-4" />
                Home / Documentation / Overview
              </div>
              <CardTitle>1. Overview</CardTitle>
              <CardDescription>
                DNU-AIMAS cung cấp nền tảng AI tư vấn học tập, phân tích rủi ro và tự động hóa quy trình học vụ theo từng vai trò.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm leading-relaxed text-slate-700">
              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="font-semibold text-slate-900">Core Features</p>
                  <ul className="mt-2 space-y-1.5 text-sm text-slate-600">
                    <li>Multi-Agent AI Orchestration</li>
                    <li>RAG (Retrieval-Augmented Generation)</li>
                    <li>Hybrid Memory (short + long term)</li>
                    <li>ReAct Pattern for explainable reasoning</li>
                  </ul>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="font-semibold text-slate-900">Audience</p>
                  <ul className="mt-2 space-y-1.5 text-sm text-slate-600">
                    <li>Sinh viên: tư vấn môn học, điểm, lịch học</li>
                    <li>Giảng viên: lớp học phần, điểm danh, phân tích lớp</li>
                    <li>Cố vấn: cảnh báo sớm, kế hoạch học tập</li>
                    <li>Staff/Admin: vận hành và giám sát toàn hệ thống</li>
                  </ul>
                </div>
              </div>
              <MermaidDiagram title="Kiến trúc tổng thể DNU-AIMAS" chart={architectureChart} />
            </CardContent>
          </Card>

          <Card id="agent-system" className="scroll-mt-20 border-emerald-200/60">
            <CardHeader>
              <CardTitle>2. Agent System</CardTitle>
              <CardDescription>Multi-Agent Orchestrator + Specialized Agents + ReAct + Planning Agent</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                {[
                  ['Analytics Agent', 'Phân tích điểm, dự đoán GPA, phát hiện nguy cơ'],
                  ['Academic Agent', 'Tư vấn CTĐT, đăng ký môn học, điều kiện tiên quyết'],
                  ['Schedule Agent', 'Lịch học, lịch thi, xung đột thời khóa biểu'],
                  ['RAG Agent', 'Truy xuất tri thức từ knowledge base nội bộ'],
                  ['General Agent', 'Hỏi đáp tổng quát, hỗ trợ tác vụ thường ngày'],
                  ['Planning Agent', 'Lập kế hoạch đa bước và quản lý task/action'],
                ].map(([name, desc]) => (
                  <div key={name} className="rounded-xl border border-slate-200 bg-white p-4">
                    <p className="font-semibold text-slate-900">{name}</p>
                    <p className="mt-1 text-xs text-slate-600">{desc}</p>
                  </div>
                ))}
              </div>
              <MermaidDiagram title="ReAct Loop: Thought -> Action -> Observation" chart={reactChart} />
              <CodeBlock
                language="text"
                code={`Example ReAct Trace\nThought: Sinh vien co nguy co canh bao hoc tap\nAction: query_student_grades(student_id=10293)\nObservation: GPA=1.92, failed_courses=3\nThought: De xuat ke hoach cai thien GPA trong 8 tuan\nFinal Answer: Danh sach hanh dong + task uu tien cao`} 
              />
            </CardContent>
          </Card>

          <Card id="tool-system" className="scroll-mt-20 border-violet-200/60">
            <CardHeader>
              <CardTitle>3. Tool System</CardTitle>
              <CardDescription>8+ công cụ cho dữ liệu, tính toán và tri thức</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <Tabs defaultValue="database">
                <TabsList className="grid w-full grid-cols-3">
                  <TabsTrigger value="database">Database Tools</TabsTrigger>
                  <TabsTrigger value="calculation">Calculation Tools</TabsTrigger>
                  <TabsTrigger value="rag">RAG Tools</TabsTrigger>
                </TabsList>

                <TabsContent value="database" className="mt-4 space-y-3">
                  <ul className="space-y-2">
                    <li><Badge variant="secondary">query_student_grades</Badge> - Lấy bảng điểm theo học kỳ / toàn khóa</li>
                    <li><Badge variant="secondary">query_student_schedule</Badge> - Lấy lịch học theo tuần</li>
                    <li><Badge variant="secondary">query_available_courses</Badge> - Danh sách môn có thể đăng ký</li>
                    <li><Badge variant="secondary">query_failed_courses</Badge> - Môn chưa đạt cần học lại</li>
                  </ul>
                </TabsContent>

                <TabsContent value="calculation" className="mt-4 space-y-3">
                  <ul className="space-y-2">
                    <li><Badge variant="secondary">calculate_gpa_prediction</Badge> - Dự báo GPA học kỳ tới</li>
                    <li><Badge variant="secondary">analyze_grade_trend</Badge> - Phân tích xu hướng tăng/giảm điểm</li>
                    <li><Badge variant="secondary">simulate_retake_impact</Badge> - Mô phỏng tác động học lại</li>
                  </ul>
                </TabsContent>

                <TabsContent value="rag" className="mt-4 space-y-3">
                  <ul className="space-y-2">
                    <li><Badge variant="secondary">rag_search_documents</Badge> - Tìm kiếm tài liệu theo semantic query</li>
                    <li><Badge variant="secondary">rag_get_citations</Badge> - Trả nguồn trích dẫn</li>
                  </ul>
                </TabsContent>
              </Tabs>

              <CodeBlock
                language="json"
                code={`{
  "tool": "query_available_courses",
  "input": {
    "student_id": 10293,
    "term": "2026-1"
  },
  "output": {
    "courses": [
      { "code": "INT3306", "name": "Machine Learning", "credits": 3 },
      { "code": "INT3201", "name": "Data Structures", "credits": 3 }
    ]
  }
}`}
              />
            </CardContent>
          </Card>

          <Card id="rag-kb" className="scroll-mt-20">
            <CardHeader>
              <CardTitle>4. RAG & Knowledge Base</CardTitle>
              <CardDescription>Vector Store với Vietnamese Embedding và ChromaDB</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-xl border p-4">
                  <p className="font-semibold text-slate-900">Knowledge Domains</p>
                  <ul className="mt-2 space-y-1.5 text-slate-600">
                    <li>Chương trình đào tạo KHMT K19</li>
                    <li>Đề cương môn học: CTDL, Học máy, CSDL...</li>
                    <li>Quy chế đào tạo tín chỉ</li>
                    <li>Hướng dẫn học vụ và quy trình nội bộ</li>
                  </ul>
                </div>
                <div className="rounded-xl border p-4">
                  <p className="font-semibold text-slate-900">Pipeline</p>
                  <p className="mt-2 text-slate-600">Document Upload -&gt; Chunking -&gt; Embedding (AITeamVN) -&gt; Vector Storage (ChromaDB) -&gt; Retrieval + Rerank</p>
                </div>
              </div>
              <CodeBlock
                language="bash"
                code={`# Build vector index
python backend/migrate_add_rag_fields.py
python backend/import_courses_from_excel.py
python backend/main.py`}
              />
            </CardContent>
          </Card>

          <Card id="memory" className="scroll-mt-20">
            <CardHeader>
              <CardTitle>5. Memory System</CardTitle>
              <CardDescription>Hybrid Memory Architecture cho hội thoại dài và tư vấn cá nhân hóa</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-xl border p-4">
                  <p className="font-semibold">Short-term Memory</p>
                  <p className="mt-1 text-slate-600">Conversation history dạng sliding window theo token budget.</p>
                </div>
                <div className="rounded-xl border p-4">
                  <p className="font-semibold">Long-term & Episodic Memory</p>
                  <p className="mt-1 text-slate-600">Lưu facts quan trọng: mục tiêu học tập, lịch sử cảnh báo, action đã duyệt.</p>
                </div>
              </div>
              <CodeBlock
                language="json"
                code={`{
  "session_id": 381,
  "memory": {
    "facts": ["Student wants to improve GPA above 2.5"],
    "episodic": ["Created registration task for term 2026-1"]
  },
  "token_budget": 12000
}`}
              />
            </CardContent>
          </Card>

          <Card id="models" className="scroll-mt-20">
            <CardHeader>
              <CardTitle>6. Model Selection</CardTitle>
              <CardDescription>Chọn mô hình theo tốc độ phản hồi và độ sâu phân tích</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <Tabs defaultValue="fast">
                <TabsList className="grid w-full grid-cols-2">
                  <TabsTrigger value="fast">Gemini 2.0 Flash</TabsTrigger>
                  <TabsTrigger value="deep">DeepSeek R1</TabsTrigger>
                </TabsList>
                <TabsContent value="fast" className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
                  <p className="font-semibold text-emerald-800">Nhanh (5-10s)</p>
                  <p className="mt-1 text-slate-700">Phù hợp FAQ, truy vấn lịch học, tra cứu điểm và phản hồi ngắn.</p>
                </TabsContent>
                <TabsContent value="deep" className="mt-4 rounded-xl border border-violet-200 bg-violet-50/50 p-4">
                  <p className="font-semibold text-violet-800">Sâu (30-60s)</p>
                  <p className="mt-1 text-slate-700">Phù hợp case phức tạp: lộ trình học, phân tích rủi ro, reasoning đa bước.</p>
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>

          <Card id="api-reference" className="scroll-mt-20">
            <CardHeader>
              <CardTitle>7. API Reference</CardTitle>
              <CardDescription>Endpoints cốt lõi theo vai trò và schema mẫu</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <CodeBlock
                language="http"
                code={`POST /students/ai-advisor/chat
Authorization: Bearer <token>
Content-Type: application/json

{
  "message": "Tôi nên đăng ký môn gì kỳ sau?",
  "session_id": 381,
  "model_preference": "fast"
}`}
              />
              <CodeBlock
                language="http"
                code={`GET /students/grades
GET /students/schedule
GET /advisors/students
POST /advisors/advising-sessions
GET /admin/users
POST /auth/login`}
              />
            </CardContent>
          </Card>

          <Card id="user-guides" className="scroll-mt-20 border-emerald-200/60">
            <CardHeader>
              <CardTitle>8. User Guides</CardTitle>
              <CardDescription>Hướng dẫn thao tác nhanh cho từng nhóm người dùng</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <Tabs defaultValue="student">
                <TabsList className="grid w-full grid-cols-4">
                  <TabsTrigger value="student">Sinh viên</TabsTrigger>
                  <TabsTrigger value="advisor">Cố vấn</TabsTrigger>
                  <TabsTrigger value="lecturer">Giảng viên</TabsTrigger>
                  <TabsTrigger value="admin">Quản trị</TabsTrigger>
                </TabsList>
                <TabsContent value="student" className="mt-4 rounded-xl border p-4">
                  <ul className="space-y-2">
                    <li>1) Mở AI Advisor và đặt câu hỏi học vụ</li>
                    <li>2) Xem điểm, thời khóa biểu, đăng ký học phần</li>
                    <li>3) Gửi ảnh hoặc paste ảnh để AI phân tích</li>
                  </ul>
                </TabsContent>
                <TabsContent value="advisor" className="mt-4 rounded-xl border p-4">
                  <ul className="space-y-2">
                    <li>1) Truy cập danh sách sinh viên theo lớp hành chính</li>
                    <li>2) Tạo phiên tư vấn và theo dõi nguy cơ</li>
                    <li>3) Dùng AI Support để lập khuyến nghị đa bước</li>
                  </ul>
                </TabsContent>
                <TabsContent value="lecturer" className="mt-4 rounded-xl border p-4">
                  <ul className="space-y-2">
                    <li>1) Quản lý lớp học phần, điểm danh, nhập điểm</li>
                    <li>2) Dùng AI trợ giảng cho phân tích lớp</li>
                    <li>3) Quản lý tương tác nhóm Zalo</li>
                  </ul>
                </TabsContent>
                <TabsContent value="admin" className="mt-4 rounded-xl border p-4">
                  <ul className="space-y-2">
                    <li>1) Quản lý người dùng, phân quyền, cấu hình hệ thống</li>
                    <li>2) Theo dõi AI logs, monitoring, agent governance</li>
                    <li>3) Quản lý model và vector index</li>
                  </ul>
                </TabsContent>
              </Tabs>

              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4">
                  <p className="font-semibold">Screenshots</p>
                  <p className="mt-1 text-xs text-slate-600">Đặt ảnh trong thư mục docs/assets/screenshots và nhúng tại đây.</p>
                </div>
                <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4">
                  <p className="font-semibold">Video Demo</p>
                  <p className="mt-1 text-xs text-slate-600">Nhúng link YouTube nội bộ hoặc MP4 từ docs/assets/videos.</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card id="technical-guide" className="scroll-mt-20">
            <CardHeader>
              <CardTitle>9. Technical Guide</CardTitle>
              <CardDescription>Dành cho developer mở rộng hệ thống</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <CodeBlock
                language="bash"
                code={`# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd frontend
npm install
npm run dev`}
              />
              <CodeBlock
                language="python"
                code={`# Add a new specialized agent
class InternshipAgent(BaseAgent):
    name = "internship"

    async def run(self, user_context, query):
        tools = [query_student_grades, rag_search_documents]
        return await self.react_loop(query, tools=tools)`}
              />
            </CardContent>
          </Card>

          <Card id="faq" className="scroll-mt-20">
            <CardHeader>
              <CardTitle>10. FAQ & Troubleshooting</CardTitle>
              <CardDescription>Câu hỏi thường gặp và hướng xử lý nhanh</CardDescription>
            </CardHeader>
            <CardContent>
              <Accordion type="single" collapsible className="w-full">
                <AccordionItem value="faq-1">
                  <AccordionTrigger>Tại sao AI phản hồi chậm?</AccordionTrigger>
                  <AccordionContent>
                    Nếu đang chọn model deep (DeepSeek R1), thời gian phản hồi có thể 30-60s. Với tác vụ đơn giản, chuyển sang fast mode.
                  </AccordionContent>
                </AccordionItem>
                <AccordionItem value="faq-2">
                  <AccordionTrigger>Không tạo được task đăng ký môn?</AccordionTrigger>
                  <AccordionContent>
                    Kiểm tra quyền tài khoản, trạng thái phiên chat và dữ liệu học kỳ hiện tại. Nếu lỗi vẫn còn, gửi session_id cho đội support.
                  </AccordionContent>
                </AccordionItem>
                <AccordionItem value="faq-3">
                  <AccordionTrigger>RAG không trả đúng tài liệu?</AccordionTrigger>
                  <AccordionContent>
                    Xác nhận tài liệu đã được upload, chunk và index vào ChromaDB. Cần rebuild index khi thay đổi lớn dữ liệu nguồn.
                  </AccordionContent>
                </AccordionItem>
                <AccordionItem value="faq-4">
                  <AccordionTrigger>Liên hệ hỗ trợ ở đâu?</AccordionTrigger>
                  <AccordionContent>
                    Email: ai-support@dainam.edu.vn | Kênh nội bộ: EDUCONNECT-OPS | Hotline kỹ thuật: 1900-xxxx.
                  </AccordionContent>
                </AccordionItem>
              </Accordion>
            </CardContent>
          </Card>

          <Card className="border-slate-200 bg-slate-50">
            <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4 text-sm text-slate-600">
              <div className="flex items-center gap-2">
                <Network className="h-4 w-4" />
                EduConnect DNU-AIMAS Documentation
              </div>
              <div className="flex items-center gap-4">
                <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> Updated: 2026-03-27</span>
                <span className="inline-flex items-center gap-1"><Bot className="h-3.5 w-3.5" /> Version: {version}</span>
              </div>
            </CardContent>
          </Card>
        </section>
        </div>
      </main>
    </div>
  );
}
