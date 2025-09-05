export interface Document {
  id: number;
  filename: string;
  file_size: number;
  file_type: string;
  upload_time: string;
  processed_status: 'pending' | 'processing' | 'completed' | 'failed';
  total_pages?: number;
  total_chunks?: number;
}

export interface QuestionRequest {
  question: string;
  session_id?: string;
  document_ids?: number[];
}

export interface QuestionResponse {
  answer: string;
  sources: Source[];
  session_id: string;
  confidence_score: number;
  processing_time: number;
}

export interface Source {
  document_name: string;
  page_number: number;
  relevance_score: number;
  excerpt: string;
  citation: string;
}

export interface ConversationMessage {
  id: number;
  session_id: string;
  question: string;
  answer: string;
  sources: Source[];
  timestamp: string;
  confidence_score: number;
}

export interface UploadResponse {
  document_id: number;
  filename: string;
  status: string;
  message: string;
}
