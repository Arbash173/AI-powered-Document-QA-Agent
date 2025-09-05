# Document Q&A System with LangGraph

A complete full-stack application that allows users to upload documents and ask questions about them, with proper citations and source tracking. Built with LangGraph for workflow orchestration and using only free, local resources.

## Features

- 📄 **Multi-format Document Support**: PDF, DOCX, TXT files
- 🤖 **LangGraph Workflow**: Intelligent document processing and Q&A
- 🔍 **Vector Search**: Semantic search with FAISS
- 📝 **Source Citations**: Proper attribution with page numbers
- 💬 **Conversation Context**: Handle follow-up questions
- 🎨 **Modern UI**: React frontend with responsive design
- 🐳 **Docker Support**: Easy deployment with Docker Compose
- 🔒 **Privacy-First**: All processing happens locally

## Tech Stack

### Backend
- **FastAPI**: REST API framework
- **LangGraph**: Workflow orchestration
- **LangChain**: Document processing
- **Ollama**: Local LLM (llama3.1:8b)
- **FAISS**: Vector database
- **Sentence Transformers**: Embeddings (all-MiniLM-L6-v2)
- **SQLite**: Document metadata storage

### Frontend
- **React**: UI framework
- **TypeScript**: Type safety
- **Tailwind CSS**: Styling
- **Axios**: HTTP client

## Prerequisites

1. **Python 3.9+**
2. **Node.js 18+**
3. **Ollama** (for local LLM)

### Installing Ollama

1. **macOS**:
   ```bash
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

2. **Linux**:
   ```bash
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

3. **Windows**:
   Download from https://ollama.ai/download

4. **Pull the model**:
   ```bash
   ollama pull llama3.1:8b
   ```

## Quick Start

### 1. Clone and Setup

```bash
git clone <your-repository-url>
cd document-reader
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd ../frontend
npm install
```

### 4. Environment Configuration

Copy the example environment files and configure them:

**Backend**:
```bash
cd backend
cp .env.example .env
# Edit .env with your configuration
```

**Frontend**:
```bash
cd frontend
cp .env.example .env
# Edit .env with your configuration
```

The `.env.example` files contain the default configuration values.

### 5. Start Services

**Terminal 1 - Backend**:
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend**:
```bash
cd frontend
npm start
```

**Terminal 3 - Ollama**:
```bash
ollama serve
```

### 6. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Docker Deployment

```bash
docker-compose up -d
```

## Usage

1. **Upload Documents**: Drag and drop PDF, DOCX, or TXT files
2. **Ask Questions**: Type questions about your documents
3. **View Sources**: Click on citations to see source context
4. **Follow-up**: Ask follow-up questions with conversation context

## API Endpoints

- `POST /upload-document` - Upload documents
- `POST /ask-question` - Ask questions
- `GET /documents` - List documents
- `DELETE /documents/{id}` - Delete documents
- `GET /chat-history/{session_id}` - Get conversation history

## LangGraph Workflow

The system uses LangGraph with the following nodes:

1. **Document Upload Node**: Process and chunk documents
2. **Embedding Node**: Generate embeddings
3. **Question Analysis Node**: Analyze user intent
4. **Retrieval Node**: Find relevant chunks
5. **Answer Generation Node**: Generate answers with citations
6. **Follow-up Node**: Handle conversation context
7. **Source Tracking Node**: Maintain attribution

## Project Structure

```
document-reader/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── models/              # Data models
│   ├── services/            # Business logic
│   ├── agents/              # LangGraph agents
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── services/        # API services
│   │   └── types/           # TypeScript types
│   ├── package.json         # Node dependencies
│   └── index.html           # HTML template
├── docker-compose.yml       # Docker configuration
└── README.md               # This file
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.
