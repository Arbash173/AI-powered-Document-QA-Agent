#!/bin/bash

# Document Q&A System Setup Script
# This script helps you set up the Document Q&A System with LangGraph

set -e

echo "🚀 Setting up Document Q&A System with LangGraph"
echo "================================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.9+ first."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 18+ first."
    exit 1
fi

# Check if Ollama is installed
if ! command -v ollama &> /dev/null; then
    echo "⚠️  Ollama is not installed. Installing Ollama..."
    
    # Install Ollama based on OS
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        curl -fsSL https://ollama.ai/install.sh | sh
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        curl -fsSL https://ollama.ai/install.sh | sh
    else
        echo "❌ Please install Ollama manually from https://ollama.ai/download"
        exit 1
    fi
fi

echo "✅ Prerequisites check completed"

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p backend/uploads
mkdir -p backend/vectordb
mkdir -p frontend/build

# Setup backend
echo "🐍 Setting up Python backend..."
cd backend

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
if [[ "$OSTYPE" == "darwin"* ]]; then
    source venv/bin/activate
else
    source venv/Scripts/activate
fi

# Install dependencies
pip install -r requirements.txt

# Create .env file
cat > .env << EOF
DATABASE_URL=sqlite:///./documents.db
UPLOAD_FOLDER=./uploads
MAX_FILE_SIZE=10485760
VECTOR_DB_PATH=./vectordb
OLLAMA_BASE_URL=http://localhost:11434
EMBEDDING_MODEL=all-MiniLM-L6-v2
LLM_MODEL=llama3.1:8b
EOF

cd ..

# Setup frontend
echo "⚛️  Setting up React frontend..."
cd frontend

# Install dependencies
npm install

# Create .env file
cat > .env << EOF
REACT_APP_API_URL=http://localhost:8000
EOF

cd ..

# Pull Ollama model
echo "🤖 Pulling Ollama model (this may take a while)..."
ollama pull llama3.1:8b

echo ""
echo "✅ Setup completed successfully!"
echo ""
echo "🚀 To start the application:"
echo ""
echo "1. Start Ollama:"
echo "   ollama serve"
echo ""
echo "2. In a new terminal, start the backend:"
echo "   cd backend"
echo "   source venv/bin/activate  # On Windows: venv\\Scripts\\activate"
echo "   uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "3. In another terminal, start the frontend:"
echo "   cd frontend"
echo "   npm start"
echo ""
echo "4. Open your browser and go to:"
echo "   http://localhost:3000"
echo ""
echo "📚 For Docker deployment, run:"
echo "   docker-compose up -d"
echo ""
echo "🎉 Happy document processing!"
