# Compliance Intelligence System

An AI-driven compliance document analysis system that processes PDF documents, extracts insights, and enables interactive Q&A using local AI models (no API keys required).

## Features

- **PDF Upload & Processing**: Drag-and-drop PDF upload with real-time processing status
- **Document Overview**: Visual dashboard with charts, statistics, and key topic analysis
- **Interactive Chat**: Ask questions about your document and get accurate, sourced answers
- **100% Local**: Runs entirely on your machine - no data leaves your computer
- **No API Keys**: Uses open-source models via Ollama

## Architecture

```
Frontend (React + TypeScript + Tailwind CSS)
    │
    ▼
Backend (FastAPI + Python)
    │
    ├── PDF Extraction (pdfplumber)
    ├── Text Chunking
    ├── Embeddings (sentence-transformers)
    ├── Vector Store (ChromaDB)
    └── Local LLM (Ollama)
```

## Prerequisites

### 1. Python 3.9+
```bash
python --version
```

### 2. Node.js 18+
```bash
node --version
```

### 3. Ollama (Local LLM)

Install Ollama from [https://ollama.com](https://ollama.com)

Then pull a lightweight model:
```bash
# Option 1: Fastest (recommended for most users)
ollama pull llama3.2:3b

# Option 2: Better quality
ollama pull phi4:4b

# Option 3: Minimal resources
ollama pull gemma3:1b
```

## Installation

### Backend Setup

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Frontend Setup

```bash
# In the project root (not backend)
npm install
```

## Running the Application

### Option 1: Using the startup script

```bash
cd backend
python start_backend.py
```

### Option 2: Manual startup

**Terminal 1 - Backend:**
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
npm run dev
```

### Option 3: Production build

```bash
# Build frontend
npm run build

# Serve with backend (frontend will be served from backend)
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Usage

1. **Open the application**: Navigate to `http://localhost:5173` (frontend) or `http://localhost:8000` (backend docs)

2. **Upload a PDF**: Drag and drop or click to select a PDF file

3. **Wait for processing**: The system will:
   - Extract text from the PDF
   - Chunk the document
   - Generate embeddings
   - Store in vector database

4. **View Overview**: See document statistics, key topics, and risk analysis

5. **Chat with Document**: Ask questions like:
   - "What are the data retention requirements?"
   - "Summarize the privacy policy section"
   - "What are the compliance obligations?"

## API Endpoints

### Documents
- `POST /api/documents/upload` - Upload a PDF
- `GET /api/documents/{id}/status` - Get processing status
- `GET /api/documents/{id}/overview` - Get document overview
- `GET /api/documents` - List all documents
- `DELETE /api/documents/{id}` - Delete a document

### Chat
- `POST /api/chat/ask` - Ask a question
- `GET /api/chat/history/{id}` - Get chat history
- `DELETE /api/chat/history/{id}` - Clear chat history

## Configuration

### Environment Variables

Create a `.env` file in the `backend` directory:

```env
# Embedding Model
EMBEDDING_MODEL=bge-small  # Options: bge-small, minilm, bge-base

# LLM Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b

# Storage
UPLOAD_DIR=./uploads
CHROMA_DIR=./chroma_db
```

### Hardware Requirements

| Configuration | RAM | CPU | Notes |
|--------------|-----|-----|-------|
| Minimum | 8GB | 4 cores | Use 1B-3B models |
| Recommended | 16GB | 8 cores | Use 3B-7B models |

## Troubleshooting

### Ollama Connection Issues

1. Check if Ollama is running:
   ```bash
   curl http://localhost:11434/api/tags
   ```

2. If not running, start it:
   ```bash
   ollama serve
   ```

3. Pull a model:
   ```bash
   ollama pull llama3.2:3b
   ```

### Port Already in Use

Change the port:
```bash
# Backend
uvicorn app.main:app --port 8001

# Frontend
npm run dev -- --port 5174
```

### Out of Memory

Use a smaller model:
```bash
ollama pull gemma3:1b  # Only 1B parameters
```

Or reduce chunk size in `app/services/chunker.py`:
```python
chunk_size=256  # Instead of 512
```

## Project Structure

```
compliance-intelligence/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── models/
│   │   │   └── schemas.py       # Pydantic models
│   │   ├── routes/
│   │   │   ├── documents.py     # Document API routes
│   │   │   └── chat.py          # Chat API routes
│   │   └── services/
│   │       ├── pdf_extractor.py # PDF text extraction
│   │       ├── chunker.py       # Text chunking
│   │       ├── embeddings.py    # Embedding generation
│   │       ├── vector_store.py  # ChromaDB operations
│   │       ├── llm_service.py   # Ollama integration
│   │       └── document_processor.py
│   ├── requirements.txt
│   └── start_backend.py
├── src/
│   ├── components/
│   │   ├── FileUpload.tsx       # File upload component
│   │   ├── Dashboard.tsx        # Overview dashboard
│   │   └── ChatInterface.tsx    # Chat UI
│   ├── App.tsx
│   └── App.css
├── package.json
└── README.md
```

## Technology Stack

### Backend
- **FastAPI**: Modern Python web framework
- **pdfplumber**: PDF text extraction
- **sentence-transformers**: Local embedding generation
- **ChromaDB**: Vector database for semantic search
- **Ollama**: Local LLM inference

### Frontend
- **React 18**: UI library
- **TypeScript**: Type safety
- **Tailwind CSS**: Utility-first styling
- **shadcn/ui**: UI components
- **Lucide React**: Icons

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

- [Ollama](https://ollama.com) for local LLM inference
- [Sentence Transformers](https://www.sbert.net) for embeddings
- [ChromaDB](https://www.trychroma.com) for vector storage
