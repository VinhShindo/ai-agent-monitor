import { api } from '@/lib/api';

export enum TaskType {
  ADVISING = 'advising',
  ENROLLMENT = 'enrollment',
  ACADEMIC_WARNING = 'academic_warning',
  GRADE_APPEAL = 'grade_appeal',
  GRADUATION_CHECK = 'graduation_check',
  GENERAL_INQUIRY = 'general_inquiry',
  TICKET = 'ticket',
  OTHER = 'other',
}

export enum TaskStatus {
  OPEN = 'open',
  COLLECTING_CONTEXT = 'collecting_context',
  PLANNING = 'planning',
  ACTING = 'acting',
  WAITING_APPROVAL = 'waiting_approval',
  FOLLOW_UP = 'follow_up',
  DONE = 'done',
  FAILED = 'failed',
  CANCELLED = 'cancelled',
}

export enum TaskPriority {
  LOW = 'low',
  NORMAL = 'normal',
  HIGH = 'high',
  URGENT = 'urgent',
}

export interface TaskContext {
  student_id?: number;
  student_code?: string;
  term_id?: number;
  course_ids?: number[];
  cohort_id?: number;
  major_id?: number;
  curriculum_data?: any;
  transcript_data?: any;
  enrollment_data?: any;
  preferences?: any;
  [key: string]: any;
}

export interface TaskPlan {
  goal?: string;
  steps?: Array<{
    step_number: number;
    description: string;
    status: 'pending' | 'in_progress' | 'completed' | 'failed';
    result?: string;
  }>;
  playbook_used?: string;
  execution_log?: string[];
  [key: string]: any;
}

export interface Task {
  id: number;
  title: string;
  description: string | null;
  task_type: TaskType;
  status: TaskStatus;
  priority: TaskPriority;
  owner_id: number;
  assignee_id: number | null;
  target_user_id: number | null;
  student_id: number | null;
  cohort_id: number | null;
  course_id: number | null;
  context_package: any;
  plan_data: {
    goal?: string;
    steps: Array<{
      step_number: number;
      description: string;
      status: string;
      tool?: string;
      params?: any;
      result?: string;
    }>;
    total_steps?: number;
  } | null;
  checklist: any;
  result: any;
  extra_data: any;
  action_history: Array<{
    timestamp: string;
    action: string;
    details?: any;
  }>;
  tools_used: any[];
  agent_notes: string | null;
  created_at: string;
  updated_at: string;
  started_at: string | null;
  completed_at: string | null;
  deadline: string | null;
  follow_up_date: string | null;
  follow_up_completed: boolean;
  success: boolean | null;
  failure_reason: string | null;
  requires_approval: boolean;
  approval_id: number | null;
  tags: any[];
}

export interface TaskStats {
  total: number;
  by_status: Record<string, number>;
  by_priority: Record<string, number>;
  by_type: Record<string, number>;
}

export interface CreateTaskRequest {
  title: string;
  description?: string;
  task_type: TaskType;
  priority?: TaskPriority;
  student_id?: number;
  conversation_session_id?: number;
  context?: TaskContext;
}

export interface TaskTransitionRequest {
  new_status: TaskStatus;
  notes?: string;
}

export interface UpdateTaskContextRequest {
  context: Partial<TaskContext>;
}

export interface UpdateTaskPlanRequest {
  plan: Partial<TaskPlan>;
}

export const taskService = {
  // Get all tasks with optional filters
  async getTasks(params?: {
    status?: TaskStatus;
    task_type?: TaskType;
    priority?: TaskPriority;
    student_id?: number;
    assigned_to_id?: number;
    limit?: number;
    offset?: number;
  }): Promise<Task[]> {
    return api.get('/api/tasks/', params);
  },

  // Get single task by ID
  async getTaskById(taskId: number): Promise<Task> {
    return api.get(`/api/tasks/${taskId}`);
  },

  // Create new task
  async createTask(data: CreateTaskRequest): Promise<Task> {
    return api.post('/api/tasks/', data);
  },

  // Transition task to new status
  async transitionTask(taskId: number, data: TaskTransitionRequest): Promise<Task> {
    return api.post(`/api/tasks/${taskId}/transition`, data);
  },

  // Update task context
  async updateTaskContext(taskId: number, data: UpdateTaskContextRequest): Promise<Task> {
    return api.patch(`/api/tasks/${taskId}/context`, data);
  },

  // Update task plan
  async updateTaskPlan(taskId: number, data: UpdateTaskPlanRequest): Promise<Task> {
    return api.patch(`/api/tasks/${taskId}/plan`, data);
  },

  // Complete task
  async completeTask(taskId: number, result?: any): Promise<Task> {
    return api.post(`/api/tasks/${taskId}/complete`, { result });
  },

  // Fail task
  async failTask(taskId: number, errorMessage: string): Promise<Task> {
    return api.post(`/api/tasks/${taskId}/fail`, { error_message: errorMessage });
  },

  // Cancel task
  async cancelTask(taskId: number, reason?: string): Promise<Task> {
    return api.post(`/api/tasks/${taskId}/cancel`, { reason });
  },

  // Get pending tasks (for queue)
  async getPendingTasks(): Promise<Task[]> {
    return api.get('/api/tasks/queue/pending');
  },

  // Get overdue tasks
  async getOverdueTasks(): Promise<Task[]> {
    return api.get('/api/tasks/queue/overdue');
  },

  // Get follow-up tasks
  async getFollowUpTasks(): Promise<Task[]> {
    return api.get('/api/tasks/queue/follow-up');
  },

  // Get task statistics
  async getTaskStats(params?: {
    student_id?: number;
    assigned_to_id?: number;
    start_date?: string;
    end_date?: string;
  }): Promise<TaskStats> {
    return api.get('/api/tasks/stats/overview', params);
  },

  // Get my tasks (current user)
  async getMyTasks(params?: {
    status?: TaskStatus;
    limit?: number;
  }): Promise<Task[]> {
    return api.get('/api/tasks/my-tasks', params);
  },

  // Trigger AI Agent to execute a task immediately
  async runTask(taskId: number): Promise<{ success: boolean; task_id?: number; status?: string; result?: string; error?: string }> {
    return api.post(`/api/tasks/${taskId}/run`);
  },

  // Approve a task plan (WAITING_APPROVAL → ACTING)
  async approveTask(taskId: number): Promise<{ message: string; task: any }> {
    return api.post(`/api/tasks/${taskId}/approve`);
  },

  // Reject a task plan (WAITING_APPROVAL → CANCELLED)
  async rejectTask(taskId: number, reason?: string): Promise<{ message: string; task: any }> {
    return api.post(`/api/tasks/${taskId}/reject`, { reason });
  },
};
