from typing import List, Dict, Any, Optional
import os
import aiofiles
from pathlib import Path
from PyPDF2 import PdfReader
from docx import Document as DocxDocument
import re
from dotenv import load_dotenv

load_dotenv()

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./uploads")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB

class DocumentProcessor:
    def __init__(self):
        self.upload_folder = Path(UPLOAD_FOLDER)
        self.upload_folder.mkdir(exist_ok=True)
    
    async def save_uploaded_file(self, file_content: bytes, filename: str) -> str:
        """Save uploaded file to disk"""
        file_path = self.upload_folder / filename
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_content)
        return str(file_path)
    
    def extract_text_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract text from PDF file with page numbers"""
        try:
            reader = PdfReader(file_path)
            text_content = []
            total_pages = len(reader.pages)
            
            for page_num, page in enumerate(reader.pages, 1):
                text = page.extract_text()
                if text.strip():
                    text_content.append({
                        'page': page_num,
                        'text': text.strip()
                    })
            
            return {
                'total_pages': total_pages,
                'content': text_content,
                'file_type': 'pdf'
            }
        except Exception as e:
            raise Exception(f"Error processing PDF: {str(e)}")
    
    def extract_text_from_docx(self, file_path: str) -> Dict[str, Any]:
        """Extract text from DOCX file"""
        try:
            doc = DocxDocument(file_path)
            text_content = []
            page_count = 0
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    page_count += 1
                    text_content.append({
                        'page': page_count,
                        'text': paragraph.text.strip()
                    })
            
            return {
                'total_pages': page_count,
                'content': text_content,
                'file_type': 'docx'
            }
        except Exception as e:
            raise Exception(f"Error processing DOCX: {str(e)}")
    
    def extract_text_from_txt(self, file_path: str) -> Dict[str, Any]:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Split into paragraphs
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            text_content = []
            
            for i, paragraph in enumerate(paragraphs, 1):
                text_content.append({
                    'page': i,
                    'text': paragraph
                })
            
            return {
                'total_pages': len(paragraphs),
                'content': text_content,
                'file_type': 'txt'
            }
        except Exception as e:
            raise Exception(f"Error processing TXT: {str(e)}")
    
    def chunk_text(self, text_content: List[Dict[str, Any]], chunk_size: int = 1000, overlap: int = 200) -> List[Dict[str, Any]]:
        """Split text into overlapping chunks"""
        chunks = []
        
        for page_data in text_content:
            page_num = page_data['page']
            text = page_data['text']
            
            # Split text into sentences for better chunking
            sentences = re.split(r'[.!?]+', text)
            current_chunk = ""
            chunk_index = 0
            
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                
                # If adding this sentence would exceed chunk size
                if len(current_chunk) + len(sentence) > chunk_size and current_chunk:
                    chunks.append({
                        'chunk_text': current_chunk.strip(),
                        'page_number': page_num,
                        'chunk_index': chunk_index,
                        'chunk_metadata': {
                            'source_page': page_num,
                            'chunk_type': 'text'
                        }
                    })
                    chunk_index += 1
                    
                    # Start new chunk with overlap
                    if overlap > 0:
                        words = current_chunk.split()
                        overlap_words = words[-overlap:] if len(words) > overlap else words
                        current_chunk = ' '.join(overlap_words) + ' ' + sentence
                    else:
                        current_chunk = sentence
                else:
                    current_chunk += ' ' + sentence if current_chunk else sentence
            
            # Add remaining chunk
            if current_chunk.strip():
                chunks.append({
                    'chunk_text': current_chunk.strip(),
                    'page_number': page_num,
                    'chunk_index': chunk_index,
                    'chunk_metadata': {
                        'source_page': page_num,
                        'chunk_type': 'text'
                    }
                })
        
        return chunks
    
    async def process_document(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """Process document and return chunks"""
        if file_type.lower() == 'pdf':
            extracted_data = self.extract_text_from_pdf(file_path)
        elif file_type.lower() in ['docx', 'doc']:
            extracted_data = self.extract_text_from_docx(file_path)
        elif file_type.lower() == 'txt':
            extracted_data = self.extract_text_from_txt(file_path)
        else:
            raise Exception(f"Unsupported file type: {file_type}")
        
        chunks = self.chunk_text(extracted_data['content'])
        
        return {
            'total_pages': extracted_data['total_pages'],
            'total_chunks': len(chunks),
            'chunks': chunks,
            'file_type': extracted_data['file_type']
        }
    
    def validate_file(self, file_size: int, file_type: str) -> bool:
        """Validate uploaded file"""
        if file_size > MAX_FILE_SIZE:
            raise Exception(f"File size exceeds maximum limit of {MAX_FILE_SIZE} bytes")
        
        allowed_types = ['pdf', 'docx', 'doc', 'txt']
        if file_type.lower() not in allowed_types:
            raise Exception(f"Unsupported file type. Allowed types: {', '.join(allowed_types)}")
        
        return True
