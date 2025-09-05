from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import uuid
import os
from typing import List, Optional
import asyncio

from models.database import get_db, create_tables, Document, DocumentChunk, Conversation
from models.schemas import (
    QuestionRequest, QuestionResponse, UploadResponse, 
    DocumentListResponse, ChatHistoryResponse
)
from services.document_processor import DocumentProcessor
from services.vector_store import VectorStore
from agents.document_qa_agent import DocumentQAAgent

# Import environment variables
import os
from dotenv import load_dotenv

load_dotenv()

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./uploads")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "10485760"))

# Create FastAPI app
app = FastAPI(
    title="Document Q&A System",
    description="A complete document Q&A system with LangGraph workflow orchestration",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
document_processor = DocumentProcessor()
vector_store = VectorStore()

# Create database tables on startup
@app.on_event("startup")
async def startup_event():
    create_tables()
    print("Database tables created successfully")

@app.get("/")
async def root():
    return {"message": "Document Q&A System API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "vector_store_stats": vector_store.get_stats()
    }

@app.post("/upload-document", response_model=UploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and process a document"""
    try:
        # Validate file
        file_content = await file.read()
        file_size = len(file_content)
        file_type = file.filename.split('.')[-1].lower()
        
        document_processor.validate_file(file_size, file_type)
        
        # Save file
        file_path = await document_processor.save_uploaded_file(file_content, file.filename)
        
        # Create document record
        db_document = Document(
            filename=file.filename,
            file_size=file_size,
            file_type=file.filename.split('.')[-1].lower(),
            processed_status="processing"
        )
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        
        # Process document in background
        background_tasks.add_task(
            process_document_background,
            db_document.id,
            file_path,
            file.filename,
            file.filename.split('.')[-1].lower()
        )
        
        return UploadResponse(
            document_id=db_document.id,
            filename=file.filename,
            status="processing",
            message="Document uploaded successfully and processing started"
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

async def process_document_background(document_id: int, file_path: str, filename: str, file_type: str):
    """Background task to process document"""
    try:
        # Process document
        processed_data = await document_processor.process_document(file_path, file_type)
        
        # Get database session
        db = next(get_db())
        
        # Update document status
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.processed_status = "completed"
            document.total_pages = processed_data['total_pages']
            document.total_chunks = processed_data['total_chunks']
            db.commit()
            
            # Save chunks to database
            for chunk_data in processed_data['chunks']:
                db_chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_text=chunk_data['chunk_text'],
                    chunk_index=chunk_data['chunk_index'],
                    page_number=chunk_data['page_number'],
                    chunk_metadata=chunk_data['chunk_metadata']
                )
                db.add(db_chunk)
            
            db.commit()
            
            # Add to vector store
            vector_store.add_chunks(
                processed_data['chunks'],
                document_id,
                filename
            )
            
            print(f"Document {filename} processed successfully")
        
    except Exception as e:
        print(f"Error processing document {filename}: {e}")
        # Update status to failed
        db = next(get_db())
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.processed_status = "failed"
            db.commit()

@app.post("/ask-question", response_model=QuestionResponse)
async def ask_question(
    request: QuestionRequest,
    db: Session = Depends(get_db)
):
    """Ask a question about uploaded documents"""
    try:
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Create agent
        agent = DocumentQAAgent(vector_store, db)
        
        # Process question
        result = await agent.process_question(
            question=request.question,
            session_id=session_id,
            document_ids=request.document_ids
        )
        
        # Save conversation to database
        conversation = Conversation(
            session_id=session_id,
            question=request.question,
            answer=result["answer"],
            sources=result.get("formatted_sources", []),
            confidence_score=result["confidence_score"]
        )
        db.add(conversation)
        db.commit()
        
        return QuestionResponse(
            answer=result["answer"],
            sources=result.get("formatted_sources", []),
            session_id=session_id,
            confidence_score=result["confidence_score"],
            processing_time=result["processing_time"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/documents", response_model=DocumentListResponse)
async def list_documents(db: Session = Depends(get_db)):
    """List all uploaded documents"""
    try:
        documents = db.query(Document).order_by(Document.upload_time.desc()).all()
        
        return DocumentListResponse(
            documents=documents,
            total_count=len(documents)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/documents/{document_id}")
async def delete_document(document_id: int, db: Session = Depends(get_db)):
    """Delete a document and its chunks"""
    try:
        # Get document
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete from vector store
        vector_store.delete_document(document_id)
        
        # Delete from database (cascade will handle chunks)
        db.delete(document)
        db.commit()
        
        return {"message": f"Document {document.filename} deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/chat-history/{session_id}", response_model=ChatHistoryResponse)
async def get_chat_history(session_id: str, db: Session = Depends(get_db)):
    """Get conversation history for a session"""
    try:
        conversations = db.query(Conversation).filter(
            Conversation.session_id == session_id
        ).order_by(Conversation.timestamp.asc()).all()
        
        return ChatHistoryResponse(
            messages=conversations,
            session_id=session_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    """Get system statistics"""
    try:
        return {
            "vector_store": vector_store.get_stats(),
            "upload_folder": UPLOAD_FOLDER,
            "max_file_size": MAX_FILE_SIZE
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
