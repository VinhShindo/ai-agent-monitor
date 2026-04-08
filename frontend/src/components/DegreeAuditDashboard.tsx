import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  CheckCircle2,
  AlertTriangle,
  XCircle,
  GraduationCap,
  BookOpen,
  TrendingUp,
  Calendar,
  Info,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { degreeAuditService } from '@/services';
import { Skeleton } from '@/components/ui/skeleton';

interface DegreeAuditDashboardProps {
  studentId: number;
}

export function DegreeAuditDashboard({ studentId }: DegreeAuditDashboardProps) {
  // Fetch data
  const { data: requirements, isLoading: requirementsLoading, error: requirementsError } = useQuery({
    queryKey: ['graduation-requirements', studentId],
    queryFn: () => degreeAuditService.getGraduationRequirements(studentId),
    enabled: !!studentId,
  });

  const { data: transcriptMapping, isLoading: transcriptLoading, error: transcriptError } = useQuery({
    queryKey: ['transcript-mapping', studentId],
    queryFn: () => degreeAuditService.mapTranscriptToRequirements(studentId),
    enabled: !!studentId,
  });

  const { data: gapAnalysis, isLoading: gapLoading, error: gapError } = useQuery({
    queryKey: ['gap-analysis', studentId],
    queryFn: () => degreeAuditService.getGapAnalysis(studentId),
    enabled: !!studentId,
  });

  const { data: progressSummary, isLoading: progressLoading, error: progressError } = useQuery({
    queryKey: ['progress-summary', studentId],
    queryFn: () => degreeAuditService.getProgressSummary(studentId),
    enabled: !!studentId,
  });

  const isLoading = requirementsLoading || transcriptLoading || gapLoading || progressLoading;
  const hasError = requirementsError || transcriptError || gapError || progressError;

  if (!studentId) {
    return (
      <Alert variant="destructive">
        <AlertDescription>
          Không tìm thấy thông tin sinh viên. Vui lòng đăng nhập lại.
        </AlertDescription>
      </Alert>
    );
  }

  if (hasError) {
    return (
      <Alert variant="destructive">
        <AlertDescription>
          Không thể tải dữ liệu đối soát CTĐT. Vui lòng thử lại sau.
        </AlertDescription>
      </Alert>
    );
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-64 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  const completionPercentage = progressSummary?.completion_percentage || 0;
  const isEligibleForGraduation = gapAnalysis?.graduation_eligible || false;

  // Convert groups object to array for rendering
  const groupsArray = requirements?.groups 
    ? Object.entries(requirements.groups).map(([key, value]) => ({
        group_id: key,
        group_name: value.type || key,
        credits_required: value.credits_required,
        courses: value.courses,
      }))
    : [];

  // Convert transcript mapping groups to array
  const transcriptGroupsArray = transcriptMapping?.groups
    ? Object.entries(transcriptMapping.groups).map(([key, value]) => ({
        group_id: key,
        group_name: value.type || key,
        credits_required: value.credits_required,
        credits_earned: value.credits_completed || 0,
        courses_completed: value.completed_courses || [],
      }))
    : [];

  return (
    <div className="space-y-6">
      {/* Progress Overview */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Tiến độ tốt nghiệp</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{completionPercentage.toFixed(1)}%</div>
            <Progress value={completionPercentage} className="mt-2" />
            <p className="text-xs text-muted-foreground mt-2">
              {progressSummary?.total_credits_earned || 0} / {progressSummary?.total_credits_required || 0} tín chỉ
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">GPA</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{progressSummary?.gpa?.toFixed(2) || 'N/A'}</div>
            <p className="text-xs text-muted-foreground mt-2">Thang điểm 4.0</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Tín chỉ còn lại</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{gapAnalysis?.missing_credits || 0}</div>
            <p className="text-xs text-muted-foreground mt-2">cần hoàn thành</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Trạng thái</CardTitle>
          </CardHeader>
          <CardContent>
            {isEligibleForGraduation ? (
              <Badge variant="default" className="bg-green-500">
                <CheckCircle2 className="w-3 h-3 mr-1" />
                Đủ điều kiện
              </Badge>
            ) : (
              <Badge variant="secondary">
                <Info className="w-3 h-3 mr-1" />
                Chưa đủ
              </Badge>
            )}
            <p className="text-xs text-muted-foreground mt-2">
              {progressSummary?.academic_standing || 'N/A'}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Graduation Eligibility Alert */}
      {gapAnalysis && (
        <Alert variant={isEligibleForGraduation ? 'default' : 'destructive'}>
          <GraduationCap className="h-4 w-4" />
          <AlertDescription>
            {isEligibleForGraduation ? (
              <span className="font-medium">
                Chúc mừng! Bạn đã đủ điều kiện tốt nghiệp.
                {progressSummary?.estimated_graduation_term && (
                  <> Dự kiến: {progressSummary.estimated_graduation_term}</>
                )}
              </span>
            ) : (
              <span>
                Bạn còn thiếu {gapAnalysis.missing_credits} tín chỉ và{' '}
                {gapAnalysis.missing_courses.length} môn học để đủ điều kiện tốt nghiệp.
              </span>
            )}
          </AlertDescription>
        </Alert>
      )}

      {/* Tabs for detailed view */}
      <Tabs defaultValue="gap-analysis" className="space-y-4">
        <TabsList>
          <TabsTrigger value="gap-analysis">
            <AlertTriangle className="w-4 h-4 mr-2" />
            Phân tích thiếu sót
          </TabsTrigger>
          <TabsTrigger value="requirements">
            <BookOpen className="w-4 h-4 mr-2" />
            Yêu cầu CTĐT
          </TabsTrigger>
          <TabsTrigger value="transcript">
            <CheckCircle2 className="w-4 h-4 mr-2" />
            Môn đã hoàn thành
          </TabsTrigger>
        </TabsList>

        {/* Gap Analysis Tab */}
        <TabsContent value="gap-analysis" className="space-y-4">
          {/* Issues */}
          {gapAnalysis && gapAnalysis.issues.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5 text-yellow-500" />
                  Vấn đề cần lưu ý
                </CardTitle>
                <CardDescription>
                  {gapAnalysis.issues.length} vấn đề được phát hiện
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {gapAnalysis.issues.map((issue, idx) => (
                    <Alert
                      key={idx}
                      variant={issue.severity === 'error' ? 'destructive' : 'default'}
                    >
                      {issue.severity === 'error' && <XCircle className="h-4 w-4" />}
                      {issue.severity === 'warning' && <AlertTriangle className="h-4 w-4" />}
                      {issue.severity === 'info' && <Info className="h-4 w-4" />}
                      <AlertDescription>
                        <div className="font-medium">{issue.category}</div>
                        <div className="text-sm">{issue.message}</div>
                      </AlertDescription>
                    </Alert>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* Missing Courses */}
          {gapAnalysis && gapAnalysis.missing_courses.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Môn học còn thiếu</CardTitle>
                <CardDescription>
                  {gapAnalysis.missing_courses.length} môn cần đăng ký
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {gapAnalysis.missing_courses.map((course, idx) => (
                    <div
                      key={idx}
                      className="flex items-start justify-between p-3 border rounded-lg"
                    >
                      <div className="space-y-1">
                        <div className="font-medium">
                          {course.course_code} - {course.course_name}
                        </div>
                        <div className="text-sm text-muted-foreground">
                          <Badge variant="outline" className="mr-2">
                            {course.credits} TC
                          </Badge>
                          <span className="text-xs">{course.group_name}</span>
                        </div>
                        <div className="text-xs text-muted-foreground italic">
                          {course.reason}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* No gaps */}
          {gapAnalysis && gapAnalysis.missing_courses.length === 0 && (
            <Card>
              <CardContent className="pt-6 text-center">
                <CheckCircle2 className="w-12 h-12 mx-auto text-green-500 mb-3" />
                <p className="text-lg font-medium">Xuất sắc!</p>
                <p className="text-sm text-muted-foreground">
                  Bạn đã hoàn thành đủ các yêu cầu về môn học.
                </p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Requirements Tab */}
        <TabsContent value="requirements" className="space-y-4">
          {requirements && (
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Yêu cầu tốt nghiệp</CardTitle>
                  <CardDescription>
                    Tổng: {requirements.total_credits_required} tín chỉ - GPA tối thiểu:{' '}
                    {requirements.gpa_required}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {groupsArray.map((group, idx) => (
                      <div key={idx} className="border rounded-lg p-4">
                        <div className="flex items-center justify-between mb-3">
                          <h4 className="font-medium">{group.group_name}</h4>
                          <Badge variant="secondary">{group.credits_required} TC</Badge>
                        </div>
                        <div className="grid gap-2">
                          {group.courses.slice(0, 5).map((course) => (
                            <div
                              key={course.course_id}
                              className="text-sm flex items-center gap-2"
                            >
                              <BookOpen className="w-4 h-4 text-muted-foreground" />
                              <span>
                                {course.course_code} - {course.course_name} ({course.credits} TC)
                              </span>
                            </div>
                          ))}
                          {group.courses.length > 5 && (
                            <p className="text-xs text-muted-foreground ml-6">
                              ... và {group.courses.length - 5} môn khác
                            </p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>

        {/* Transcript Tab */}
        <TabsContent value="transcript" className="space-y-4">
          {transcriptMapping && (
            <div className="space-y-4">
              {transcriptGroupsArray.map((group, idx) => (
                <Card key={idx}>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle className="text-base">{group.group_name}</CardTitle>
                        <CardDescription>
                          Hoàn thành {group.credits_earned} / {group.credits_required} tín chỉ
                        </CardDescription>
                      </div>
                      <Badge
                        variant={
                          group.credits_earned >= group.credits_required ? 'default' : 'secondary'
                        }
                      >
                        {((group.credits_earned / group.credits_required) * 100).toFixed(0)}%
                      </Badge>
                    </div>
                    <Progress
                      value={(group.credits_earned / group.credits_required) * 100}
                      className="mt-2"
                    />
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-2">
                      {group.courses_completed.map((course, courseIdx) => (
                        <div
                          key={courseIdx}
                          className="flex items-center justify-between p-2 rounded border"
                        >
                          <div>
                            <div className="font-medium text-sm">
                              {course.course_code} - {course.course_name}
                            </div>
                            <div className="text-xs text-muted-foreground">
                              {course.credits} tín chỉ
                            </div>
                          </div>
                          <Badge
                            variant={
                              parseFloat(course.grade) >= 5 ? 'default' : 'destructive'
                            }
                          >
                            {course.grade}
                          </Badge>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
