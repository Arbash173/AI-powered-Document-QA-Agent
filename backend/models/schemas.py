from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class DocumentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class DocumentBase(BaseModel):
    filename: str
    file_size: int
    file_type: str
    upload_time: datetime

class Document(DocumentBase):
    id: int
    processed_status: DocumentStatus
    total_pages: Optional[int] = None
    total_chunks: Optional[int] = None

class DocumentChunk(BaseModel):
    id: int
    document_id: int
    chunk_text: str
    chunk_index: int
    page_number: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ConversationMessage(BaseModel):
    id: int
    session_id: str
    question: str
    answer: str
    sources: List[Dict[str, Any]]
    timestamp: datetime
    confidence_score: float

class QuestionRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    document_ids: Optional[List[int]] = None

class QuestionResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    session_id: str
    confidence_score: float
    processing_time: float

class UploadResponse(BaseModel):
    document_id: int
    filename: str
    status: DocumentStatus
    message: str

class DocumentListResponse(BaseModel):
    documents: List[Document]
    total_count: int

class ChatHistoryResponse(BaseModel):
    messages: List[ConversationMessage]
    session_id: str
