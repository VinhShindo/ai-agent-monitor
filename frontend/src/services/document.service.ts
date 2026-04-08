import { api } from '@/lib/api';

export interface Document {
  id: number;
  title: string;
  description?: string;
  category: string;
  course_id?: number;
  major_id?: number;
  is_public: boolean;
  file_path?: string;
  file_type?: string;
  file_size?: number;
  uploaded_by: number;
  created_at: string;
  tags: string[];
  vector_indexed?: boolean;
  index_status?: 'pending' | 'processing' | 'completed' | 'failed';
}

export interface DocumentUpload {
  title: string;
  description?: string;
  category: string;
  course_id?: number;
  major_id?: number;
  is_public: boolean;
  tags?: string[];
  file: File;
}

export const documentService = {
  // Lecturer documents
  async getLecturerDocuments(): Promise<Document[]> {
    return api.get<Document[]>('/lecturers/documents');
  },

  async uploadLecturerDocument(data: FormData): Promise<Document> {
    return api.postFormData<Document>('/lecturers/documents/upload', data);
  },

  async deleteLecturerDocument(id: number): Promise<void> {
    return api.delete(`/lecturers/documents/${id}`);
  },

  async indexLecturerDocument(id: number): Promise<{ message: string; status: string }> {
    return api.post(`/lecturers/documents/${id}/index`);
  },

  // Student documents
  async getStudentDocuments(params?: { category?: string; course_id?: number }): Promise<Document[]> {
    return api.get<Document[]>('/student/documents', params);
  },

  // Staff documents
  async getStaffDocuments(params?: { category?: string }): Promise<Document[]> {
    return api.get<Document[]>('/staff/documents', params);
  },

  async uploadStaffDocument(data: FormData): Promise<Document> {
    return api.postFormData<Document>('/staff/documents/upload', data);
  },

  async deleteStaffDocument(id: number): Promise<void> {
    return api.delete(`/staff/documents/${id}`);
  },

  // Vector index management (Admin)
  async getVectorIndexStatus(): Promise<{ indexes: any[]; total: number }> {
    return api.get('/admin/vector-index');
  },

  async syncVectorIndex(indexName?: string): Promise<{ message: string; status: string }> {
    return api.post('/admin/vector-index/sync', { index_name: indexName });
  },
};
