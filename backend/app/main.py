"""Main FastAPI application for Compliance Intelligence System."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import logging
import os

from .routes import documents, chat

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Starting Compliance Intelligence System...")
    
    # Initialize services
    from .services.embeddings import get_embedding_service
    from .services.vector_store import get_vector_store
    
    # Pre-load embedding model
    logger.info("Loading embedding model...")
    embedding_service = get_embedding_service()
    embedding_service.load_model()
    
    # Initialize vector store
    logger.info("Initializing vector store...")
    vector_store = get_vector_store()
    
    logger.info("System ready!")
    
    yield
    
    # Cleanup
    logger.info("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Compliance Intelligence System",
    description="AI-driven compliance document analysis with local LLM",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(documents.router, prefix="/api")
app.include_router(chat.router, prefix="/api")

# Serve static files (frontend)
static_dir = os.path.join(os.path.dirname(__file__), "..", "..", "public")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root():
    """Serve the frontend application."""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {
        "name": "Compliance Intelligence System",
        "version": "1.0.0",
        "status": "running",
        "message": "Frontend not built. API is available at /api"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "services": {
            "api": "running",
            "embeddings": "loaded"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
