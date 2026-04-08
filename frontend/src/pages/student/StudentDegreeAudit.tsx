import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  GraduationCap,
  Calendar,
  FileText,
  Sparkles,
  RefreshCw,
  Map,
  Calculator,
  Shield,
} from 'lucide-react';
import { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/contexts/AuthContext';
import { degreeAuditService, registrationPlanningService } from '@/services';
import { DegreeAuditDashboard } from '@/components/DegreeAuditDashboard';
import { RegistrationOptions } from '@/components/RegistrationPlanning';
import {
  DegreeMap,
  WhatIfSimulator,
  RiskDetectionPanel,
  type DegreeMapGroup,
  type RiskAlert,
  type RecoveryAction,
} from '@/components/agent';
import { toast } from 'sonner';

export default function StudentDegreeAudit() {
  const [selectedTermId, setSelectedTermId] = useState<number | null>(10);
  const [selectedOptionId, setSelectedOptionId] = useState<string | null>(null);

  const { user } = useAuth();
  const studentId = user?.studentId ? Number(user.studentId) : undefined;

  // Fetch data
  const { data: registrationPlan, isLoading: planLoading, refetch: refetchPlan } = useQuery({
    queryKey: ['registration-plan', studentId, selectedTermId],
    queryFn: () => {
      if (!studentId || !selectedTermId) return null;
      return registrationPlanningService.generateRegistrationOptions(studentId, selectedTermId);
    },
    enabled: !!studentId && !!selectedTermId,
  });

  const { data: requirements } = useQuery({
    queryKey: ['graduation-requirements', studentId],
    queryFn: () => degreeAuditService.getGraduationRequirements(studentId!),
    enabled: !!studentId,
  });

  const { data: transcriptMapping } = useQuery({
    queryKey: ['transcript-mapping', studentId],
    queryFn: () => degreeAuditService.mapTranscriptToRequirements(studentId!),
    enabled: !!studentId,
  });

  const { data: gapAnalysis } = useQuery({
    queryKey: ['gap-analysis', studentId],
    queryFn: () => degreeAuditService.getGapAnalysis(studentId!),
    enabled: !!studentId,
  });

  const { data: progressSummary } = useQuery({
    queryKey: ['progress-summary', studentId],
    queryFn: () => degreeAuditService.getProgressSummary(studentId!),
    enabled: !!studentId,
  });

  // Build DegreeMap data from requirements + transcript
  const degreeMapGroups = useMemo((): DegreeMapGroup[] => {
    if (!requirements || !transcriptMapping) return [];

    const reqGroups = requirements.groups
      ? Object.entries(requirements.groups).map(([key, value]: [string, any]) => ({
        group_id: key,
        group_name: value.type || key,
        credits_required: value.credits_required || 0,
        courses: value.courses || [],
      }))
      : [];

    const transcriptGroups = transcriptMapping.groups
      ? Object.entries(transcriptMapping.groups).reduce((acc: Record<string, any>, [key, value]: [string, any]) => {
        const completedCodes = new Set(
          (value.completed_courses || []).map((c: any) => c.course_code)
        );
        acc[key] = { 
          completedCodes, 
          courses: value.completed_courses || [], 
          creditsEarned: value.credits_completed || 0 
        };
        return acc;
      }, {})
      : {};

    return reqGroups.map((group) => {
      const tGroup = transcriptGroups[group.group_id] || { completedCodes: new Set(), courses: [], creditsEarned: 0 };
      return {
        groupId: group.group_id,
        groupName: group.group_name,
        creditsRequired: group.credits_required,
        creditsEarned: tGroup.creditsEarned,
        courses: group.courses.map((c: any) => {
          const completed = tGroup.completedCodes.has(c.course_code);
          const completedCourse = tGroup.courses.find((tc: any) => tc.course_code === c.course_code);
          return {
            courseId: c.course_id,
            courseCode: c.course_code,
            courseName: c.course_name,
            credits: c.credits,
            status: completed ? 'completed' as const : 'available' as const,
            grade: completedCourse?.grade_info?.grade,
            gradePoint: completedCourse?.grade_info?.score_4,
            groupName: group.group_name,
          };
        }),
      };
    });
  }, [requirements, transcriptMapping]);


  // Build risk data from gap analysis
  const riskAlerts = useMemo((): RiskAlert[] => {
    const alerts: RiskAlert[] = [];

    if (gapAnalysis) {
      gapAnalysis.issues?.forEach((issue: any, i: number) => {
        alerts.push({
          id: `gap-${i}`,
          title: issue.category || 'Vấn đề CTĐT',
          description: issue.message,
          category: 'academic',
          level: issue.severity === 'error' ? 'critical' : issue.severity === 'warning' ? 'medium' : 'low',
          suggestedActions: ['Xem phân tích chi tiết trong tab Đối soát CTĐT'],
          detectedAt: new Date().toISOString(),
        });
      });

      if (gapAnalysis.missing_courses?.length > 5) {
        alerts.push({
          id: 'many-missing',
          title: 'Nhiều môn còn thiếu',
          description: `Bạn còn ${gapAnalysis.missing_courses.length} môn cần hoàn thành để tốt nghiệp`,
          category: 'progress',
          level: 'high',
          affectedCourses: gapAnalysis.missing_courses.slice(0, 5).map((c: any) => c.course_code),
          suggestedActions: [
            'Đăng ký tối đa tín chỉ mỗi kỳ',
            'Xem xét đăng ký học kỳ hè',
            'Ưu tiên các môn tiên quyết trước',
          ],
          detectedAt: new Date().toISOString(),
        });
      }
    }

    if (progressSummary) {
      if (progressSummary.gpa < 2.0) {
        alerts.push({
          id: 'low-gpa',
          title: 'GPA dưới mức tối thiểu',
          description: `GPA hiện tại: ${progressSummary.gpa.toFixed(2)} — dưới mức 2.0 yêu cầu`,
          category: 'gpa',
          level: 'critical',
          suggestedActions: [
            'Sử dụng What-If Simulator để lên kế hoạch cải thiện GPA',
            'Liên hệ cố vấn học tập',
            'Xem xét đăng ký ít môn hơn để tập trung',
          ],
          detectedAt: new Date().toISOString(),
        });
      } else if (progressSummary.gpa < 2.5) {
        alerts.push({
          id: 'low-gpa-warning',
          title: 'GPA cần cải thiện',
          description: `GPA hiện tại: ${progressSummary.gpa.toFixed(2)} — đang ở mức thấp`,
          category: 'gpa',
          level: 'medium',
          suggestedActions: [
            'Xem xét các chiến lược nâng cao GPA',
            'Ưu tiên môn dễ đạt điểm cao',
          ],
          detectedAt: new Date().toISOString(),
        });
      }
    }

    return alerts;
  }, [gapAnalysis, progressSummary]);

  const recoveryActions = useMemo((): RecoveryAction[] => {
    const actions: RecoveryAction[] = [];
    if (riskAlerts.some(r => r.level === 'critical')) {
      actions.push({
        id: 'meet-advisor',
        title: 'Gặp cố vấn học tập',
        description: 'Đặt lịch hẹn với cố vấn để thảo luận về tình hình học tập',
        priority: 'immediate',
        estimatedImpact: 'Có thể cải thiện đáng kể với lộ trình phù hợp',
        relatedRisks: riskAlerts.filter(r => r.level === 'critical').map(r => r.id),
      });
    }
    if (gapAnalysis?.missing_courses?.length) {
      actions.push({
        id: 'plan-registration',
        title: 'Lập kế hoạch đăng ký tối ưu',
        description: 'Sử dụng AI Registration Planner để tạo phương án đăng ký phù hợp',
        priority: 'short_term',
        estimatedImpact: 'Rút ngắn thời gian tốt nghiệp',
        relatedRisks: ['many-missing'],
      });
    }
    return actions;
  }, [riskAlerts, gapAnalysis]);

  const overallRiskScore = useMemo(() => {
    if (!progressSummary) return 50;
    let score = 100;
    if (progressSummary.gpa < 2.0) score -= 40;
    else if (progressSummary.gpa < 2.5) score -= 20;
    else if (progressSummary.gpa < 3.0) score -= 10;
    if (riskAlerts.filter(r => r.level === 'critical').length > 0) score -= 25;
    if (riskAlerts.filter(r => r.level === 'high').length > 0) score -= 10;
    return Math.max(0, Math.min(100, score));
  }, [progressSummary, riskAlerts]);

  const handleGenerateOptions = () => {
    if (!selectedTermId) {
      toast.error('Vui lòng chọn học kỳ');
      return;
    }
    refetchPlan();
  };

  const handleSelectOption = (optionId: string) => {
    setSelectedOptionId(optionId);
    toast.success(`Đã chọn phương án ${optionId}`);
  };

  const handleSaveDraft = async () => {
    if (!selectedOptionId || !studentId || !selectedTermId) {
      toast.error('Vui lòng chọn một phương án trước');
      return;
    }
    try {
      const selectedOption = registrationPlan?.options.find(
        (opt) => opt.option_id === selectedOptionId
      );
      if (!selectedOption) return;
      const courseIds = selectedOption.courses.map((c) => c.course_id);
      await registrationPlanningService.saveRegistrationDraft(
        studentId,
        selectedTermId,
        courseIds,
        selectedOptionId
      );
      toast.success('Đã lưu nháp đăng ký!');
    } catch (error) {
      console.error('Failed to save draft:', error);
      toast.error('Không thể lưu nháp đăng ký');
    }
  };

  if (!studentId) {
    return (
      <AppLayout title="Đối soát CTĐT">
        <Alert variant="destructive">
          <AlertDescription>Không thể xác định thông tin sinh viên</AlertDescription>
        </Alert>
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Đối soát CTĐT">
      <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <GraduationCap className="w-8 h-8" />
            Đối soát CTĐT & Lập kế hoạch học tập
          </h1>
          <p className="text-muted-foreground mt-2">
            AI Agent phân tích tiến độ học tập và đề xuất phương án đăng ký học phần tối ưu
          </p>
        </div>
      </div>

      {/* Main Tabs — now includes Degree Map, What-If, and Risk Detection */}
      <Tabs defaultValue="degree-audit" className="space-y-6">
        <TabsList className="grid w-full grid-cols-5 lg:w-[700px]">
          <TabsTrigger value="degree-audit" className="flex items-center gap-1.5 text-xs">
            <FileText className="w-3.5 h-3.5" />
            Đối soát
          </TabsTrigger>
          <TabsTrigger value="degree-map" className="flex items-center gap-1.5 text-xs">
            <Map className="w-3.5 h-3.5" />
            Bản đồ CTĐT
          </TabsTrigger>
          <TabsTrigger value="registration" className="flex items-center gap-1.5 text-xs">
            <Calendar className="w-3.5 h-3.5" />
            Đăng ký
          </TabsTrigger>
          <TabsTrigger value="what-if" className="flex items-center gap-1.5 text-xs">
            <Calculator className="w-3.5 h-3.5" />
            What-If
          </TabsTrigger>
          <TabsTrigger value="risk" className="flex items-center gap-1.5 text-xs">
            <Shield className="w-3.5 h-3.5" />
            Rủi ro
          </TabsTrigger>
        </TabsList>

        {/* Degree Audit Tab */}
        <TabsContent value="degree-audit" className="space-y-6">
          <Card className="bg-gradient-to-br from-blue-50 to-indigo-50 border-blue-200">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-blue-600" />
                AI Degree Audit Engine
              </CardTitle>
              <CardDescription>
                Hệ thống AI tự động đối soát chương trình đào tạo, phân tích thiếu sót và đề xuất
                lộ trình học tập
              </CardDescription>
            </CardHeader>
          </Card>
          <DegreeAuditDashboard studentId={studentId} />
        </TabsContent>

        {/* Degree Map Tab */}
        <TabsContent value="degree-map" className="space-y-6">
          <Card className="bg-gradient-to-br from-indigo-50 to-violet-50 border-indigo-200">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Map className="w-5 h-5 text-indigo-600" />
                Bản đồ Chương trình Đào tạo
              </CardTitle>
              <CardDescription>
                Trực quan hóa toàn bộ CTĐT với trạng thái hoàn thành từng môn học, cho thấy tiến độ
                và các môn còn thiếu
              </CardDescription>
            </CardHeader>
          </Card>
          <DegreeMap
            groups={degreeMapGroups}
            totalCreditsRequired={progressSummary?.total_credits_required || 0}
            totalCreditsEarned={progressSummary?.total_credits_earned || 0}
            gpa={progressSummary?.gpa || 0}
          />
        </TabsContent>

        {/* Registration Planning Tab */}
        <TabsContent value="registration" className="space-y-6">
          <Card className="bg-gradient-to-br from-purple-50 to-pink-50 border-purple-200">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-purple-600" />
                AI Registration Planner
              </CardTitle>
              <CardDescription>
                AI Agent tạo 3 phương án đăng ký (A/B/C) dựa trên phân tích toàn diện về tiến độ
                học tập, điều kiện tiên quyết, và rủi ro
              </CardDescription>
            </CardHeader>
          </Card>

          {/* Term Selection */}
          <Card>
            <CardHeader>
              <CardTitle>Chọn học kỳ đăng ký</CardTitle>
              <CardDescription>
                Chọn học kỳ để AI Agent tạo phương án đăng ký phù hợp
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-3">
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                  value={selectedTermId || ''}
                  onChange={(e) => setSelectedTermId(Number(e.target.value))}
                >
                  <option value="">-- Chọn học kỳ --</option>
                  <option value="1">Học kỳ 1 - 2025/2026</option>
                  <option value="2">Học kỳ 2 - 2025/2026</option>
                  <option value="3">Học kỳ 3 (Hè) - 2025/2026</option>
                </select>
                <Button onClick={handleGenerateOptions} disabled={!selectedTermId || planLoading}>
                  {planLoading ? (
                    <>
                      <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                      Đang tạo...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4 mr-2" />
                      Tạo phương án
                    </>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Registration Options */}
          {registrationPlan && (
            <>
              <RegistrationOptions
                options={registrationPlan?.options || []}
                onSelectOption={handleSelectOption}
                selectedOptionId={selectedOptionId}
              />

              {/* Context Info */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Thông tin phân tích</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-muted-foreground">GPA hiện tại</p>
                    <p className="font-semibold">
                      {registrationPlan?.context?.current_gpa?.toFixed(2) || 'N/A'}
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Tín chỉ đã tích lũy</p>
                    <p className="font-semibold">
                      {registrationPlan?.context?.total_credits_earned || 0} TC
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Trạng thái học vụ</p>
                    <p className="font-semibold">
                      {registrationPlan?.context?.academic_standing || 'N/A'}
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Thời gian tạo</p>
                    <p className="font-semibold text-xs">
                      {registrationPlan?.generated_at
                        ? new Date(registrationPlan.generated_at).toLocaleString('vi-VN')
                        : 'N/A'
                      }
                    </p>
                  </div>
                </CardContent>
              </Card>

              {/* Action Buttons */}
              {selectedOptionId && (
                <div className="flex justify-end gap-3">
                  <Button variant="outline" onClick={() => setSelectedOptionId(null)}>
                    Hủy chọn
                  </Button>
                  <Button onClick={handleSaveDraft}>
                    <FileText className="w-4 h-4 mr-2" />
                    Lưu nháp đăng ký
                  </Button>
                </div>
              )}
            </>
          )}

          {/* No results */}
          {!planLoading && !registrationPlan && selectedTermId && (
            <Card>
              <CardContent className="pt-6 text-center text-muted-foreground">
                <Calendar className="w-12 h-12 mx-auto mb-3 opacity-50" />
                <p>Nhấn "Tạo phương án" để AI Agent phân tích và đề xuất các lựa chọn đăng ký</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* What-If Tab */}
        <TabsContent value="what-if" className="space-y-6">
          <Card className="bg-gradient-to-br from-teal-50 to-cyan-50 border-teal-200">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calculator className="w-5 h-5 text-teal-600" />
                Mô phỏng What-If GPA
              </CardTitle>
              <CardDescription>
                Thử nghiệm các kịch bản đăng ký khác nhau để xem ảnh hưởng lên GPA.
                Thêm môn dự kiến và điểm kỳ vọng để xem kết quả ngay lập tức.
              </CardDescription>
            </CardHeader>
          </Card>
          <WhatIfSimulator
            currentGPA={progressSummary?.gpa || 0}
            currentCredits={progressSummary?.total_credits_earned || 0}
          />
        </TabsContent>

        {/* Risk Detection Tab */}
        <TabsContent value="risk" className="space-y-6">
          <Card className="bg-gradient-to-br from-rose-50 to-orange-50 border-rose-200">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-rose-600" />
                Phát hiện Rủi ro & Kế hoạch Khôi phục
              </CardTitle>
              <CardDescription>
                AI Agent phân tích toàn bộ dữ liệu học tập để phát hiện rủi ro và đề xuất
                kế hoạch khắc phục tự động
              </CardDescription>
            </CardHeader>
          </Card>
          <RiskDetectionPanel
            risks={riskAlerts}
            recoveryActions={recoveryActions}
            overallRiskScore={overallRiskScore}
            onAcknowledge={(id) => {
              toast.success('Đã đánh dấu rủi ro đã xem');
            }}
            onTakeAction={(id) => {
              toast.success('Đã bắt đầu thực hiện hành động khôi phục');
            }}
          />
        </TabsContent>
      </Tabs>
      </div>
    </AppLayout>
  );
}
