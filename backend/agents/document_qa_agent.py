from typing import Dict, List, Any, TypedDict, Optional
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, AIMessage
from langchain_community.llms import Ollama
import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1:8b")

class DocumentQAState(TypedDict):
    question: str
    documents: List[str]
    retrieved_chunks: List[Dict[str, Any]]
    answer: str
    sources: List[Dict[str, Any]]
    conversation_history: List[Dict[str, Any]]
    session_id: str
    confidence_score: float
    processing_time: float
    document_ids: Optional[List[int]]

class DocumentQAAgent:
    def __init__(self, vector_store, db_session):
        self.vector_store = vector_store
        self.db_session = db_session
        # Try to initialize Ollama, but fall back gracefully if not available
        try:
            self.llm = Ollama(
                base_url=OLLAMA_BASE_URL,
                model=LLM_MODEL,
                temperature=0.1
            )
            # Test the connection
            self.llm.invoke("test")
            self.ollama_available = True
        except Exception as e:
            print(f"Ollama not available: {e}")
            self.ollama_available = False
            self.llm = None
    
    def analyze_question_node(self, state: DocumentQAState) -> DocumentQAState:
        """Analyze the question and determine intent"""
        question = state["question"]
        
        # Simple question analysis
        question_lower = question.lower()
        
        # Check for follow-up indicators
        follow_up_indicators = ["what about", "and", "also", "furthermore", "additionally", "moreover"]
        is_follow_up = any(indicator in question_lower for indicator in follow_up_indicators)
        
        # Check for clarification requests
        clarification_indicators = ["what do you mean", "can you clarify", "explain", "elaborate"]
        needs_clarification = any(indicator in question_lower for indicator in clarification_indicators)
        
        state["question_analysis"] = {
            "is_follow_up": is_follow_up,
            "needs_clarification": needs_clarification,
            "question_type": "follow_up" if is_follow_up else "new_question"
        }
        
        return state
    
    def retrieve_chunks_node(self, state: DocumentQAState) -> DocumentQAState:
        """Retrieve relevant document chunks"""
        question = state["question"]
        document_ids = state.get("document_ids")
        
        # Search for relevant chunks
        retrieved_chunks = self.vector_store.search(
            query=question,
            top_k=5,
            document_ids=document_ids
        )
        
        state["retrieved_chunks"] = retrieved_chunks
        
        return state
    
    def generate_answer_node(self, state: DocumentQAState) -> DocumentQAState:
        """Generate answer using LLM"""
        question = state["question"]
        retrieved_chunks = state["retrieved_chunks"]
        conversation_history = state.get("conversation_history", [])
        
        if not retrieved_chunks:
            state["answer"] = "I don't have enough information to answer your question. Please upload relevant documents or try rephrasing your question."
            state["confidence_score"] = 0.0
            state["sources"] = []
            return state
        
        # Prepare context from retrieved chunks
        context_parts = []
        sources = []
        
        for chunk in retrieved_chunks:
            context_parts.append(f"Document: {chunk['document_name']}")
            context_parts.append(f"Page: {chunk['page_number']}")
            context_parts.append(f"Content: {chunk['chunk_text']}")
            context_parts.append("---")
            
            sources.append({
                "document_name": chunk['document_name'],
                "page_number": chunk['page_number'],
                "score": chunk['score'],
                "chunk_text": chunk['chunk_text'][:200] + "..." if len(chunk['chunk_text']) > 200 else chunk['chunk_text']
            })
        
        context = "\n".join(context_parts)
        
        # Prepare conversation history
        history_text = ""
        if conversation_history:
            history_parts = []
            for msg in conversation_history[-3:]:  # Last 3 messages
                history_parts.append(f"User: {msg['question']}")
                history_parts.append(f"Assistant: {msg['answer']}")
            history_text = "\n".join(history_parts) + "\n\n"
        
        # Create prompt
        prompt = f"""You are a helpful assistant that answers questions based on provided document content. Always cite your sources using [Page X, Document Y] format.

Previous conversation:
{history_text}

Document context:
{context}

Question: {question}

Instructions:
1. Answer the question based on the provided document context
2. Always cite sources using [Page X, Document Y] format
3. If the information is not in the context, say "I don't have enough information to answer this question"
4. Be concise but thorough
5. If you're not confident, indicate this in your response

Answer:"""
        
        try:
            # Generate answer
            if self.ollama_available and self.llm:
                response = self.llm.invoke(prompt)
                answer = response.strip()
            else:
                # Fallback response when Ollama is not available
                answer = self._generate_fallback_answer(question, retrieved_chunks)
            
            # Calculate confidence score based on source scores
            if sources:
                avg_score = sum(s['score'] for s in sources) / len(sources)
                confidence_score = min(avg_score * 2, 1.0)  # Scale and cap at 1.0
            else:
                confidence_score = 0.0
            
            state["answer"] = answer
            state["sources"] = sources
            state["confidence_score"] = confidence_score
            
        except Exception as e:
            state["answer"] = f"Sorry, I encountered an error while generating the answer: {str(e)}"
            state["confidence_score"] = 0.0
            state["sources"] = []
        
        return state
    
    def track_sources_node(self, state: DocumentQAState) -> DocumentQAState:
        """Track and format sources for response"""
        sources = state.get("sources", [])
        
        # Format sources for better presentation
        formatted_sources = []
        for source in sources:
            formatted_sources.append({
                "document_name": source["document_name"],
                "page_number": source["page_number"],
                "relevance_score": round(source["score"], 3),
                "excerpt": source["chunk_text"],
                "citation": f"[Page {source['page_number']}, {source['document_name']}]"
            })
        
        state["formatted_sources"] = formatted_sources
        return state
    
    def should_continue(self, state: DocumentQAState) -> str:
        """Determine if we should continue processing or end"""
        # Always continue to the next step
        return "continue"
    
    def create_workflow(self) -> StateGraph:
        """Create the LangGraph workflow"""
        workflow = StateGraph(DocumentQAState)
        
        # Add nodes
        workflow.add_node("analyze_question", self.analyze_question_node)
        workflow.add_node("retrieve_chunks", self.retrieve_chunks_node)
        workflow.add_node("generate_answer", self.generate_answer_node)
        workflow.add_node("track_sources", self.track_sources_node)
        
        # Add edges
        workflow.add_edge("analyze_question", "retrieve_chunks")
        workflow.add_edge("retrieve_chunks", "generate_answer")
        workflow.add_edge("generate_answer", "track_sources")
        workflow.add_edge("track_sources", END)
        
        return workflow.compile()
    
    async def process_question(self, question: str, session_id: str, document_ids: Optional[List[int]] = None) -> Dict[str, Any]:
        """Process a question through the workflow"""
        import time
        start_time = time.time()
        
        # Initialize state
        state = DocumentQAState(
            question=question,
            documents=[],
            retrieved_chunks=[],
            answer="",
            sources=[],
            conversation_history=[],
            session_id=session_id,
            confidence_score=0.0,
            processing_time=0.0,
            document_ids=document_ids
        )
        
        # Load conversation history
        # This would typically come from the database
        # For now, we'll use an empty list
        
        # Run workflow
        workflow = self.create_workflow()
        final_state = workflow.invoke(state)
        
        # Calculate processing time
        processing_time = time.time() - start_time
        final_state["processing_time"] = processing_time
        
        return final_state
    
    def _generate_fallback_answer(self, question: str, retrieved_chunks: List[Dict[str, Any]]) -> str:
        """Generate a fallback answer when Ollama is not available"""
        if not retrieved_chunks:
            return "I don't have enough information to answer your question. Please upload relevant documents or try rephrasing your question."
        
        # Create a simple answer based on the most relevant chunk
        best_chunk = max(retrieved_chunks, key=lambda x: x['score'])
        
        answer = f"Based on the document '{best_chunk['document_name']}' (Page {best_chunk['page_number']}), "
        answer += f"here's what I found: {best_chunk['chunk_text'][:300]}..."
        
        if len(retrieved_chunks) > 1:
            answer += f"\n\nI found {len(retrieved_chunks)} relevant sections in your documents. "
            answer += "For more detailed answers, please ensure Ollama is running with the required model."
        
        return answer
