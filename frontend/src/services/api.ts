import axios from 'axios';
import { Document, QuestionRequest, QuestionResponse, UploadResponse, ConversationMessage } from '../types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const documentService = {
  async uploadDocument(file: File): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await api.post('/upload-document', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    
    return response.data;
  },

  async getDocuments(): Promise<Document[]> {
    const response = await api.get('/documents');
    return response.data.documents;
  },

  async deleteDocument(documentId: number): Promise<void> {
    await api.delete(`/documents/${documentId}`);
  },
};

export const questionService = {
  async askQuestion(request: QuestionRequest): Promise<QuestionResponse> {
    const response = await api.post('/ask-question', request);
    return response.data;
  },

  async getChatHistory(sessionId: string): Promise<ConversationMessage[]> {
    const response = await api.get(`/chat-history/${sessionId}`);
    return response.data.messages;
  },
};

export const healthService = {
  async checkHealth(): Promise<any> {
    const response = await api.get('/health');
    return response.data;
  },
};
