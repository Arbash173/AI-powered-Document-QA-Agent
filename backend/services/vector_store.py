from typing import List, Dict, Any, Optional
import numpy as np
import faiss
import pickle
import os
from dotenv import load_dotenv

load_dotenv()

VECTOR_DB_PATH = os.getenv("VECTOR_DB_PATH", "./vectordb")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

class VectorStore:
    def __init__(self):
        # For now, we'll use a simple approach without sentence-transformers
        self.embedding_model = None
        self.index = None
        self.chunk_metadata = []
        self.index_path = os.path.join(VECTOR_DB_PATH, "faiss_index")
        self.metadata_path = os.path.join(VECTOR_DB_PATH, "metadata.pkl")
        
        # Create vector DB directory
        os.makedirs(VECTOR_DB_PATH, exist_ok=True)
        
        # Load existing index if it exists
        self._load_index()
    
    def _load_index(self):
        """Load existing FAISS index and metadata"""
        try:
            if os.path.exists(self.index_path) and os.path.exists(self.metadata_path):
                self.index = faiss.read_index(self.index_path)
                with open(self.metadata_path, 'rb') as f:
                    self.chunk_metadata = pickle.load(f)
                print(f"Loaded existing index with {len(self.chunk_metadata)} chunks")
            else:
                # Create new index with a simple dimension
                dimension = 384  # Standard dimension for simple embeddings
                self.index = faiss.IndexFlatIP(dimension)
                self.chunk_metadata = []
                print("Created new FAISS index")
        except Exception as e:
            print(f"Error loading index: {e}")
            # Create new index on error
            dimension = 384
            self.index = faiss.IndexFlatIP(dimension)
            self.chunk_metadata = []
    
    def _save_index(self):
        """Save FAISS index and metadata"""
        try:
            faiss.write_index(self.index, self.index_path)
            with open(self.metadata_path, 'wb') as f:
                pickle.dump(self.chunk_metadata, f)
        except Exception as e:
            print(f"Error saving index: {e}")
    
    def _simple_embedding(self, text: str) -> np.ndarray:
        """Simple embedding function for testing"""
        # This is a placeholder - in production you'd use sentence-transformers
        import hashlib
        hash_obj = hashlib.md5(text.encode())
        hash_bytes = hash_obj.digest()
        # Convert to 384-dimensional vector
        vector = np.frombuffer(hash_bytes, dtype=np.float32)
        # Pad or truncate to 384 dimensions
        if len(vector) < 384:
            vector = np.pad(vector, (0, 384 - len(vector)), 'constant')
        else:
            vector = vector[:384]
        # Normalize
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector
    
    def add_chunks(self, chunks: List[Dict[str, Any]], document_id: int, document_name: str):
        """Add document chunks to vector store"""
        if not chunks:
            return
        
        # Prepare texts for embedding
        texts = [chunk['chunk_text'] for chunk in chunks]
        
        # Generate embeddings
        embeddings = np.array([self._simple_embedding(text) for text in texts])
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        
        # Add to index
        self.index.add(embeddings.astype('float32'))
        
        # Store metadata
        for i, chunk in enumerate(chunks):
            metadata = {
                'document_id': document_id,
                'document_name': document_name,
                'chunk_index': chunk['chunk_index'],
                'page_number': chunk.get('page_number'),
                'chunk_text': chunk['chunk_text'],
                'chunk_metadata': chunk.get('chunk_metadata', {})
            }
            self.chunk_metadata.append(metadata)
        
        # Save index
        self._save_index()
        print(f"Added {len(chunks)} chunks from document {document_name}")
    
    def search(self, query: str, top_k: int = 5, document_ids: Optional[List[int]] = None) -> List[Dict[str, Any]]:
        """Search for similar chunks"""
        if self.index.ntotal == 0:
            return []
        
        # Generate query embedding
        query_embedding = self._simple_embedding(query)
        query_embedding = query_embedding.reshape(1, -1)
        faiss.normalize_L2(query_embedding)
        
        # Search
        scores, indices = self.index.search(query_embedding.astype('float32'), min(top_k, self.index.ntotal))
        
        # Filter by document IDs if specified
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.chunk_metadata):
                metadata = self.chunk_metadata[idx]
                
                # Skip if document_id filter is applied and doesn't match
                if document_ids and metadata['document_id'] not in document_ids:
                    continue
                
                results.append({
                    'score': float(score),
                    'document_id': metadata['document_id'],
                    'document_name': metadata['document_name'],
                    'chunk_index': metadata['chunk_index'],
                    'page_number': metadata['page_number'],
                    'chunk_text': metadata['chunk_text'],
                    'chunk_metadata': metadata['chunk_metadata']
                })
        
        return results[:top_k]
    
    def delete_document(self, document_id: int):
        """Delete all chunks for a specific document"""
        if self.index.ntotal == 0:
            return
        
        # Find chunks to keep
        keep_indices = []
        keep_metadata = []
        
        for i, metadata in enumerate(self.chunk_metadata):
            if metadata['document_id'] != document_id:
                keep_indices.append(i)
                keep_metadata.append(metadata)
        
        if len(keep_indices) == len(self.chunk_metadata):
            return  # Document not found
        
        # Rebuild index with remaining chunks
        if keep_indices:
            # Get embeddings for chunks to keep
            texts = [self.chunk_metadata[i]['chunk_text'] for i in keep_indices]
            embeddings = np.array([self._simple_embedding(text) for text in texts])
            faiss.normalize_L2(embeddings)
            
            # Create new index
            dimension = 384
            new_index = faiss.IndexFlatIP(dimension)
            new_index.add(embeddings.astype('float32'))
            
            # Replace old index
            self.index = new_index
            self.chunk_metadata = keep_metadata
        else:
            # No chunks left, create empty index
            dimension = 384
            self.index = faiss.IndexFlatIP(dimension)
            self.chunk_metadata = []
        
        # Save updated index
        self._save_index()
        print(f"Deleted document {document_id} from vector store")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics"""
        return {
            'total_chunks': self.index.ntotal if self.index else 0,
            'total_documents': len(set(m['document_id'] for m in self.chunk_metadata)),
            'index_type': 'FAISS FlatIP',
            'embedding_model': 'Simple Hash-based Embedding'
        }
