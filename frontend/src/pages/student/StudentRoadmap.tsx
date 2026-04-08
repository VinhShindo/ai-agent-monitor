import React, { useEffect, useMemo, useState, memo, useCallback } from 'react';
import ReactFlow, {
  Node,
  Edge,
  Background,
  Controls,
  MiniMap,
  Handle,
  Position,
  NodeProps,
  Panel,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { AppLayout } from '@/components/layout/AppLayout';
import { studentService } from '@/services/student.service';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  CheckCircle2,
  Lock,
  Circle,
  X,
  AlertCircle,
} from 'lucide-react';

// ── Types ──────────────────────────────────────────────────────────────────────
interface CurriculumItem {
  semester: number;
  course_code: string;
  course_name: string;
  credits: number;
  is_required: boolean;
  status: 'completed' | 'available';
  grade?: string | null;
  prerequisites: string[];
}

type NodeStatus = 'completed' | 'available' | 'locked';

interface CourseNodeData {
  label: string;
  code: string;
  credits: number;
  is_required: boolean;
  status: NodeStatus;
  grade?: string | null;
  semester: number;
  prerequisites: string[];
}

// ── Layout constants ───────────────────────────────────────────────────────────
const COL_GAP = 270;   // horizontal spacing between semester columns
const ROW_GAP = 118;   // vertical spacing between courses within a semester
const NODE_W  = 210;   // node pixel width (matches style below)

// ── Status visual config ───────────────────────────────────────────────────────
const STATUS_STYLE: Record<NodeStatus, { border: string; bg: string; text: string; dot: string; label: string }> = {
  completed: { border: '#22c55e', bg: '#f0fdf4', text: '#166534', dot: '#86efac', label: 'Đã hoàn thành' },
  available: { border: '#3b82f6', bg: '#eff6ff', text: '#1d4ed8', dot: '#93c5fd', label: 'Có thể học'    },
  locked:    { border: '#d1d5db', bg: '#f9fafb', text: '#6b7280', dot: '#d1d5db', label: 'Chưa đủ ĐK'   },
};

// ── Custom node: Semester label (non-interactive) ──────────────────────────────
const SemLabelNode = memo(function SemLabelNode({ data }: NodeProps) {
  return (
    <div
      style={{
        width: NODE_W,
        background: '#2563eb',
        color: '#fff',
        fontSize: 11,
        fontWeight: 700,
        borderRadius: 20,
        padding: '5px 0',
        textAlign: 'center',
        boxShadow: '0 2px 8px rgba(37,99,235,0.3)',
        pointerEvents: 'none',
        userSelect: 'none',
        letterSpacing: '0.02em',
      }}
    >
      {data.label}
    </div>
  );
});

// ── Custom node: Course card ────────────────────────────────────────────────────
const CourseNode = memo(function CourseNode({ data, selected }: NodeProps<CourseNodeData>) {
  const s = STATUS_STYLE[data.status];
  return (
    <div
      style={{
        width: NODE_W,
        border: `2px solid ${selected ? '#6366f1' : s.border}`,
        background: s.bg,
        borderRadius: 10,
        boxShadow: selected
          ? '0 0 0 3px rgba(99,102,241,0.25), 0 4px 12px rgba(0,0,0,0.12)'
          : '0 1px 4px rgba(0,0,0,0.08)',
        cursor: 'pointer',
        transition: 'box-shadow 0.15s, border-color 0.15s',
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        style={{ background: s.border, width: 8, height: 8, border: 'none' }}
      />

      <div style={{ padding: '10px 12px' }}>
        {/* Code + name + icon row */}
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 6 }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <span style={{ fontSize: 10, color: '#94a3b8', fontFamily: 'monospace', display: 'block' }}>
              {data.code}
            </span>
            <span
              style={{
                fontSize: 11,
                fontWeight: 600,
                color: s.text,
                lineHeight: 1.35,
                display: '-webkit-box',
                WebkitLineClamp: 2,
                WebkitBoxOrient: 'vertical',
                overflow: 'hidden',
              }}
            >
              {data.label}
            </span>
          </div>
          {data.status === 'completed' && <CheckCircle2 size={14} color="#22c55e" style={{ flexShrink: 0, marginTop: 2 }} />}
          {data.status === 'available' && <Circle       size={14} color="#3b82f6" style={{ flexShrink: 0, marginTop: 2 }} />}
          {data.status === 'locked'    && <Lock         size={14} color="#9ca3af" style={{ flexShrink: 0, marginTop: 2 }} />}
        </div>

        {/* Credits + BB badge + grade */}
        <div style={{ display: 'flex', alignItems: 'center', marginTop: 7, gap: 6 }}>
          <span style={{ fontSize: 10, color: '#94a3b8' }}>{data.credits} TC</span>
          {data.is_required && (
            <span style={{ fontSize: 9, background: '#dbeafe', color: '#1d4ed8', borderRadius: 4, padding: '1px 5px', fontWeight: 700 }}>
              BB
            </span>
          )}
          {data.grade && (
            <span style={{ fontSize: 10, fontWeight: 700, color: '#16a34a', marginLeft: 'auto' }}>
              {data.grade}
            </span>
          )}
        </div>
      </div>

      <Handle
        type="source"
        position={Position.Right}
        style={{ background: s.border, width: 8, height: 8, border: 'none' }}
      />
    </div>
  );
});

// Node type registry — defined at module level to keep reference stable
const NODE_TYPES = { courseNode: CourseNode, semLabel: SemLabelNode };

// ── Detail side panel ──────────────────────────────────────────────────────────
function CourseDetail({ data, onClose }: { data: CourseNodeData; onClose: () => void }) {
  const s = STATUS_STYLE[data.status];
  return (
    <Card className="h-full overflow-auto shadow-lg border-0 ring-1 ring-gray-200">
      <CardHeader className="pb-3 border-b">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <p className="text-xs font-mono text-gray-400 mb-1">{data.code}</p>
            <CardTitle className="text-sm leading-snug text-gray-900">{data.label}</CardTitle>
          </div>
          <Button variant="ghost" size="icon" className="h-7 w-7 flex-shrink-0 -mt-1" onClick={onClose}>
            <X size={14} />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="space-y-4 pt-4 text-sm">
        {/* Status badge */}
        <span
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold"
          style={{ background: s.bg, color: s.text, border: `1.5px solid ${s.border}` }}
        >
          {data.status === 'completed' && <CheckCircle2 size={11} />}
          {data.status === 'available' && <Circle       size={11} />}
          {data.status === 'locked'    && <Lock         size={11} />}
          {s.label}
        </span>

        {/* Badges */}
        <div className="flex items-center gap-2 flex-wrap">
          {data.is_required && (
            <Badge variant="secondary" className="text-xs font-semibold">Bắt buộc</Badge>
          )}
          {data.grade && (
            <Badge className="bg-green-100 text-green-700 hover:bg-green-100 text-xs font-bold">
              Điểm: {data.grade}
            </Badge>
          )}
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-blue-50 rounded-xl p-3 text-center">
            <p className="text-xs text-gray-500 mb-1">Tín chỉ</p>
            <p className="text-2xl font-bold text-blue-600">{data.credits}</p>
          </div>
          <div className="bg-purple-50 rounded-xl p-3 text-center">
            <p className="text-xs text-gray-500 mb-1">Học kỳ</p>
            <p className="text-2xl font-bold text-purple-600">{data.semester}</p>
          </div>
        </div>

        {/* Prerequisites */}
        <div>
          <p className="text-xs font-semibold text-gray-600 mb-2 uppercase tracking-wide">Môn tiên quyết</p>
          {data.prerequisites.length > 0 ? (
            <ul className="space-y-1.5">
              {data.prerequisites.map((p) => (
                <li key={p} className="flex items-center gap-2 text-xs text-gray-600 bg-amber-50 rounded-lg px-3 py-2">
                  <AlertCircle size={12} className="text-amber-500 flex-shrink-0" />
                  {p}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-gray-400 italic bg-gray-50 rounded-lg px-3 py-2">
              Không có môn tiên quyết
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

// ── Stat pill ──────────────────────────────────────────────────────────────────
function StatPill({ label, value, color }: { label: string; value: string | number; color: string }) {
  return (
    <div className="bg-white border rounded-xl px-4 py-2.5 flex items-center gap-3 shadow-sm">
      <span className="text-lg font-bold" style={{ color }}>{value}</span>
      <span className="text-xs text-gray-500 leading-tight">{label}</span>
    </div>
  );
}

// ── Main page ──────────────────────────────────────────────────────────────────
export default function StudentRoadmap() {
  const [curriculum, setCurriculum] = useState<CurriculumItem[]>([]);
  const [loading, setLoading]       = useState(true);
  const [selected, setSelected]     = useState<CourseNodeData | null>(null);

  useEffect(() => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (studentService.getCurriculum as () => Promise<any>)()
      .then((data: CurriculumItem[]) => setCurriculum(data ?? []))
      .finally(() => setLoading(false));
  }, []);

  // Compute 'locked' status frontend-side (backend only returns completed/available)
  const enriched = useMemo(() => {
    const completedNames = new Set(
      curriculum.filter((c) => c.status === 'completed').map((c) => c.course_name),
    );
    return curriculum.map((c) => ({
      ...c,
      computedStatus:
        c.status === 'completed'
          ? ('completed' as NodeStatus)
          : c.prerequisites.some((p) => !completedNames.has(p))
          ? ('locked' as NodeStatus)
          : ('available' as NodeStatus),
    }));
  }, [curriculum]);

  // course_name → course_code lookup for building edges
  const nameToCode = useMemo(
    () => new Map(curriculum.map((c) => [c.course_name, c.course_code])),
    [curriculum],
  );

  // Some legacy curricula have all semester=1. Fallback to prerequisite-depth columns for readability.
  const displaySemesterByCode = useMemo(() => {
    const toSem = (value: unknown) => {
      const n = Number(value);
      return Number.isFinite(n) && n > 0 ? n : 1;
    };

    const rawSemesters = curriculum.map((c) => toSem(c.semester));
    const distinctSemesters = new Set(rawSemesters);

    // Normal case: keep semester from backend.
    if (distinctSemesters.size > 1) {
      return new Map(curriculum.map((c) => [c.course_code, toSem(c.semester)]));
    }

    // Fallback: derive layer from longest prerequisite chain.
    const prereqCodesByCourse = new Map<string, string[]>();
    for (const c of curriculum) {
      const prereqCodes = c.prerequisites
        .map((name) => nameToCode.get(name))
        .filter((code): code is string => Boolean(code));
      prereqCodesByCourse.set(c.course_code, prereqCodes);
    }

    const memoDepth = new Map<string, number>();
    const visiting = new Set<string>();

    const getDepth = (code: string): number => {
      if (memoDepth.has(code)) return memoDepth.get(code)!;
      if (visiting.has(code)) return 1;

      visiting.add(code);
      const prereqs = prereqCodesByCourse.get(code) ?? [];
      const depth = prereqs.length === 0 ? 1 : 1 + Math.max(...prereqs.map((p) => getDepth(p)));
      visiting.delete(code);
      memoDepth.set(code, depth);
      return depth;
    };

    const result = new Map<string, number>();
    for (const c of curriculum) {
      result.set(c.course_code, getDepth(c.course_code));
    }

    const distinctDepths = new Set(result.values());
    if (distinctDepths.size <= 1) {
      // Last-resort fallback for flat datasets without prerequisite chains.
      const approxColumns = Math.min(12, Math.max(4, Math.ceil(Math.sqrt(curriculum.length))));
      const sorted = [...curriculum].sort((a, b) => a.course_code.localeCompare(b.course_code));
      sorted.forEach((c, idx) => {
        result.set(c.course_code, (idx % approxColumns) + 1);
      });
    }

    return result;
  }, [curriculum, nameToCode]);

  // Build ReactFlow nodes + edges
  const { nodes, edges } = useMemo(() => {
    const bySem = new Map<number, typeof enriched>();
    for (const c of enriched) {
      const displaySem = displaySemesterByCode.get(c.course_code) ?? 1;
      if (!bySem.has(displaySem)) bySem.set(displaySem, []);
      bySem.get(displaySem)!.push(c);
    }

    const nodes: Node[] = [];
    const edges: Edge[] = [];

    const orderedSemesters = Array.from(bySem.keys()).sort((a, b) => a - b);

    orderedSemesters.forEach((sem) => {
      const courses = bySem.get(sem) ?? [];
      const x = (sem - 1) * COL_GAP;

      // Semester label node
      nodes.push({
        id: `__sem_${sem}`,
        type: 'semLabel',
        position: { x, y: -58 },
        data: { label: `Học kỳ ${sem}` },
        draggable: false,
        selectable: false,
        focusable: false,
      });

      courses
        .slice()
        .sort((a, b) => a.course_code.localeCompare(b.course_code))
        .forEach((c, idx) => {
        nodes.push({
          id: c.course_code,
          type: 'courseNode',
          position: { x, y: idx * ROW_GAP },
          data: {
            label:        c.course_name,
            code:         c.course_code,
            credits:      c.credits,
            is_required:  c.is_required,
            status:       c.computedStatus,
            grade:        c.grade,
            semester:     sem,
            prerequisites: c.prerequisites,
          } satisfies CourseNodeData,
        });

        // Draw edges from each prerequisite to this course
        for (const prereqName of c.prerequisites) {
          const srcCode = nameToCode.get(prereqName);
          if (srcCode) {
            edges.push({
              id:     `${srcCode}→${c.course_code}`,
              source: srcCode,
              target: c.course_code,
              type:   'smoothstep',
              style:  { stroke: '#94a3b8', strokeWidth: 1.5 },
            });
          }
        }
        });
    });

    return { nodes, edges };
  }, [enriched, nameToCode, displaySemesterByCode]);

  // Summary stats
  const stats = useMemo(() => {
    const completed     = enriched.filter((c) => c.computedStatus === 'completed');
    const earnedCredits = completed.reduce((s, c) => s + c.credits, 0);
    const totalCredits  = enriched.reduce((s, c) => s + c.credits, 0);
    return {
      completed:     completed.length,
      available:     enriched.filter((c) => c.computedStatus === 'available').length,
      locked:        enriched.filter((c) => c.computedStatus === 'locked').length,
      total:         enriched.length,
      earnedCredits,
      totalCredits,
    };
  }, [enriched]);

  const handleNodeClick = useCallback((_: React.MouseEvent, node: Node) => {
    if (node.type === 'courseNode') setSelected(node.data as CourseNodeData);
  }, []);

  const handlePaneClick = useCallback(() => setSelected(null), []);

  return (
    <AppLayout title="Sơ đồ môn học" subtitle="Biểu đồ tiên quyết các môn học theo học kỳ — click vào môn để xem chi tiết">
      <div className="px-6 pb-6 flex flex-col gap-4" style={{ height: 'calc(100vh - 140px)' }}>

        {/* Stats + Legend */}
        <div className="flex-shrink-0 flex flex-wrap items-center gap-3">
          <StatPill label="Đã hoàn thành"    value={`${stats.completed}/${stats.total}`} color="#22c55e" />
          <StatPill label="Tín chỉ tích lũy" value={`${stats.earnedCredits}/${stats.totalCredits}`} color="#3b82f6" />
          <StatPill label="Có thể học"       value={stats.available} color="#60a5fa" />
          <StatPill label="Chưa đủ ĐK"       value={stats.locked}    color="#9ca3af" />

          {/* Legend */}
          <div className="ml-auto flex items-center gap-4 flex-wrap">
            {(Object.entries(STATUS_STYLE) as [NodeStatus, typeof STATUS_STYLE[NodeStatus]][]).map(([key, s]) => (
              <div key={key} className="flex items-center gap-1.5">
                <div
                  style={{
                    width: 14,
                    height: 14,
                    borderRadius: 3,
                    background: s.bg,
                    border: `2px solid ${s.border}`,
                  }}
                />
                <span className="text-xs text-gray-600">{s.label}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Flow canvas + detail panel */}
        <div className="flex gap-4 flex-1 min-h-0">
          <div className="flex-1 rounded-xl border bg-slate-50 overflow-hidden">
            {loading ? (
              <div className="flex h-full items-center justify-center text-gray-400 gap-3">
                <div className="w-5 h-5 border-2 border-blue-400 border-t-transparent rounded-full animate-spin" />
                Đang tải dữ liệu...
              </div>
            ) : nodes.length === 0 ? (
              <div className="flex h-full items-center justify-center text-gray-400">
                Không có dữ liệu chương trình học
              </div>
            ) : (
              <ReactFlow
                nodes={nodes}
                edges={edges}
                nodeTypes={NODE_TYPES}
                onNodeClick={handleNodeClick}
                onPaneClick={handlePaneClick}
                fitView
                fitViewOptions={{ padding: 0.15 }}
                minZoom={0.15}
                maxZoom={1.5}
                attributionPosition="bottom-left"
              >
                <Background color="#e2e8f0" gap={24} size={1} />
                <Controls showInteractive={false} />
                <MiniMap
                  nodeColor={(n) =>
                    n.type === 'semLabel'
                      ? '#2563eb'
                      : (n.data as CourseNodeData).status === 'completed'
                      ? '#86efac'
                      : (n.data as CourseNodeData).status === 'locked'
                      ? '#d1d5db'
                      : '#93c5fd'
                  }
                  nodeStrokeWidth={0}
                  maskColor="rgba(248,250,252,0.7)"
                  style={{
                    background: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: 8,
                  }}
                />

                {/* Hint panel */}
                <Panel position="top-right">
                  <div className="bg-white/90 backdrop-blur-sm border rounded-lg px-3 py-2 text-xs text-gray-500 shadow-sm">
                    <span className="font-medium text-gray-700">Tip: </span>
                    Scroll để zoom · Kéo để di chuyển · Click môn để xem chi tiết
                  </div>
                </Panel>
              </ReactFlow>
            )}
          </div>

          {/* Detail panel */}
          {selected && (
            <div className="w-72 flex-shrink-0 overflow-auto">
              <CourseDetail data={selected} onClose={() => setSelected(null)} />
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
