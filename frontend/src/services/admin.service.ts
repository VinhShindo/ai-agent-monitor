import { api, API_BASE_URL } from '@/lib/api';

export interface SystemHealth {
  status: string;
  embedding_model?: string;
  chroma_db?: string;
  total_chunks?: number;
  error?: string;
}

export interface DetailedHealth {
  status: string;
  database: string;
  rag_service: string;
  openrouter_api: string;
  details?: {
    rag_chunks?: number;
  };
}

export interface MonitoringData {
  status: string;
  database: string;
  users_count: number;
  students_count: number;
  lecturers_count: number;
  online_users?: number;
  uptime: string;
  memory_usage: string;
  cpu_usage: string;
  disk_usage?: string;
  history?: any[];
}

export interface VectorIndexInfo {
  indexes: VectorIndex[];
  total: number;
}

export interface VectorIndex {
  id: number;
  name: string;
  type: string;
  records: number;
  lastUpdate: string;
  status: string;
}

export interface UserResponse {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role_id: number;
  is_active: boolean;
  created_at: string;
  role?: {
    id: number;
    name: string;
    description: string | null;
  };
}

export interface RoleResponse {
  id: number;
  name: string;
  description: string | null;
}

export interface UserListResponse {
  items: UserResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface SystemConfig {
  app_name: string;
  maintenance_mode: boolean;
  max_enrollments_per_term: number;
  registration_enabled: boolean;
  ai_enabled: boolean;
}

export interface AILog {
  id: number;
  user_id: number;
  session_id: number;
  agent_type: string;
  query: string;
  response: string;
  created_at: string;
}

export interface AILogsResponse {
  logs: AILog[];
  total: number;
  limit: number;
  offset: number;
}

export const adminService = {
  // Health endpoints (no auth required)
  async getBasicHealth(): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE_URL}/health`);
    return response.json();
  },

  async getRagHealth(): Promise<SystemHealth> {
    const response = await fetch(`${API_BASE_URL}/health/rag`);
    return response.json();
  },

  async getDetailedHealth(): Promise<DetailedHealth> {
    const response = await fetch(`${API_BASE_URL}/health/detailed`);
    return response.json();
  },

  // Monitoring (auth required)
  async getMonitoring(): Promise<MonitoringData> {
    return api.get<MonitoringData>('/admin/monitoring');
  },

  // Vector Index
  async getVectorIndexes(): Promise<VectorIndexInfo> {
    return api.get<VectorIndexInfo>('/admin/vector-index');
  },

  async syncVectorIndex(indexName?: string): Promise<{ message: string; status: string }> {
    return api.post('/admin/vector-index/sync', { index_name: indexName });
  },

  // Users
  async getUsers(params?: { role_id?: number; is_active?: boolean; q?: string; limit?: number; offset?: number }): Promise<UserListResponse> {
    return api.get<UserListResponse>('/admin/users', params);
  },

  async createUser(data: { email: string; full_name: string; phone?: string; password: string; role_id: number }): Promise<UserResponse> {
    return api.post<UserResponse>('/admin/users', data);
  },

  async updateUser(id: number, data: Partial<{ full_name: string; phone: string; role_id: number; is_active: boolean }>): Promise<UserResponse> {
    return api.put<UserResponse>(`/admin/users/${id}`, data);
  },

  async deleteUser(id: number): Promise<{ message: string }> {
    return api.delete(`/admin/users/${id}`);
  },

  // Roles
  async getRoles(): Promise<RoleResponse[]> {
    return api.get<RoleResponse[]>('/admin/roles');
  },

  async createRole(data: { name: string; description?: string }): Promise<RoleResponse> {
    return api.post<RoleResponse>('/admin/roles', data);
  },

  async updateRole(id: number, data: { name: string; description?: string }): Promise<RoleResponse> {
    return api.put<RoleResponse>(`/admin/roles/${id}`, data);
  },

  async deleteRole(id: number): Promise<{ message: string }> {
    return api.delete(`/admin/roles/${id}`);
  },

  // System Config
  async getSystemConfig(): Promise<SystemConfig> {
    return api.get<SystemConfig>('/admin/system-config');
  },

  async updateSystemConfig(config: Partial<SystemConfig>): Promise<SystemConfig> {
    return api.put<SystemConfig>('/admin/system-config', config);
  },

  // AI Logs
  async getAILogs(params?: { limit?: number; offset?: number }): Promise<AILogsResponse> {
    return api.get<AILogsResponse>('/admin/ai-logs', params);
  },

  // Data Import
  async importData(importType: string, file: File): Promise<{ message: string; status: string }> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('import_type', importType);

    const token = localStorage.getItem('access_token');
    const response = await fetch(`${API_BASE_URL}/admin/data-import?import_type=${importType}`, {
      method: 'POST',
      headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Import failed' }));
      throw new Error(error.detail);
    }

    return response.json();
  },

  // AI Settings
  async getAISettings(): Promise<any> {
    return api.get('/admin/ai-settings');
  },

  async updateAISettings(data: {
    active_platform?: string;
    api_keys?: string[];
    fast_model?: string;
    deep_model?: string;
    fast_fallbacks?: string[];
    deep_fallbacks?: string[];
  }): Promise<any> {
    return api.put('/admin/ai-settings', data);
  },

  async testAIKey(platform: string, apiKey: string): Promise<{ valid: boolean; message: string }> {
    return api.post('/admin/ai-settings/test-key', { platform, api_key: apiKey });
  },

  // Agent Monitoring
  async getAgentMissions(params?: { limit?: number; status?: string }): Promise<any> {
    return api.get('/admin/agent-missions', params);
  },

  async getMissionThoughts(taskId: number): Promise<any> {
    return api.get(`/admin/agent-missions/${taskId}/thoughts`);
  },
};
