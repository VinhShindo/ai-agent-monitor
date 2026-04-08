import { api } from '@/lib/api';

export interface LoginResponse {
  access_token: string;
  token_type: string;
}

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role: string;
}

export const authService = {
  async login(email: string, password: string): Promise<LoginResponse> {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);
    
    const response = await api.postForm<LoginResponse>('/auth/login', formData);
    localStorage.setItem('access_token', response.access_token);
    return response;
  },

  async logout(): Promise<void> {
    try {
      await api.post('/auth/logout');
    } finally {
      localStorage.removeItem('access_token');
    }
  },

  async getProfile(): Promise<UserProfile> {
    return api.get<UserProfile>('/auth/me');
  },

  async changePassword(oldPassword: string, newPassword: string): Promise<{ message: string }> {
    return api.put('/auth/change-password', {
      old_password: oldPassword,
      new_password: newPassword,
    });
  },

  async forgotPassword(email: string): Promise<{ message: string }> {
    return api.post('/auth/forgot-password', { email });
  },

  isAuthenticated(): boolean {
    return !!localStorage.getItem('access_token');
  },

  getToken(): string | null {
    return localStorage.getItem('access_token');
  },
};
