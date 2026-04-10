"""API routes for document upload and management."""
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Optional
import os
import aiofiles
import uuid
from datetime import datetime

from ..models.schemas import (
    DocumentUploadResponse,
    ProcessingProgress,
    DocumentOverview,
    DocumentListResponse,
    DocumentListItem,
    ProcessingStatus
)
from ..services.document_processor import get_document_processor

router = APIRouter(prefix="/documents", tags=["documents"])

# Get processor instance
processor = get_document_processor()

# Store for progress callbacks
progress_store: dict = {}


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload and process a PDF document."""
    
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Generate document ID
    document_id = str(uuid.uuid4())
    
    # Save uploaded file
    upload_dir = "./uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, f"{document_id}.pdf")
    
    try:
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        # Initialize progress
        progress_store[document_id] = {
            "status": ProcessingStatus.PENDING,
            "progress": 0,
            "message": "Upload complete, starting processing..."
        }
        
        # Process document in background
        background_tasks.add_task(
            process_document_task,
            document_id,
            file_path,
            file.filename
        )
        
        return DocumentUploadResponse(
            document_id=document_id,
            filename=file.filename,
            status=ProcessingStatus.PENDING,
            message="Document uploaded successfully. Processing started."
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


async def process_document_task(document_id: str, file_path: str, filename: str):
    """Background task to process document."""
    
    def progress_callback(doc_id: str, progress: int, message: str):
        progress_store[doc_id] = {
            "status": get_status_from_progress(progress),
            "progress": progress,
            "message": message
        }
    
    try:
        await processor.process_document(
            file_path=file_path,
            filename=filename,
            document_id=document_id,
            progress_callback=progress_callback
        )
    except Exception as e:
        progress_store[document_id] = {
            "status": ProcessingStatus.FAILED,
            "progress": 0,
            "message": f"Processing failed: {str(e)}"
        }


def get_status_from_progress(progress: int) -> ProcessingStatus:
    """Map progress percentage to status."""
    if progress < 10:
        return ProcessingStatus.PENDING
    elif progress < 30:
        return ProcessingStatus.EXTRACTING
    elif progress < 50:
        return ProcessingStatus.CHUNKING
    elif progress < 80:
        return ProcessingStatus.EMBEDDING
    elif progress < 100:
        return ProcessingStatus.STORING
    else:
        return ProcessingStatus.COMPLETED


@router.get("/{document_id}/status", response_model=ProcessingProgress)
async def get_processing_status(document_id: str):
    """Get the processing status of a document."""
    
    progress = progress_store.get(document_id)
    
    if not progress:
        # Check if document exists in processor
        doc = processor.get_document(document_id)
        if doc:
            return ProcessingProgress(
                document_id=document_id,
                status=doc["status"],
                progress_percent=100 if doc["status"] == "completed" else 0,
                current_step=doc["status"],
                message="Document processed"
            )
        raise HTTPException(status_code=404, detail="Document not found")
    
    return ProcessingProgress(
        document_id=document_id,
        status=progress["status"],
        progress_percent=progress["progress"],
        current_step=progress["status"].value,
        message=progress["message"]
    )


@router.get("/{document_id}/overview", response_model=DocumentOverview)
async def get_document_overview(document_id: str):
    """Get overview of a processed document with stats and charts."""
    
    overview = processor.get_document_overview(document_id)
    
    if not overview:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Check if processing is complete
    doc = processor.get_document(document_id)
    if doc and doc["status"] != "completed":
        raise HTTPException(status_code=400, detail="Document still processing")
    
    return DocumentOverview(**overview)


@router.get("", response_model=DocumentListResponse)
async def list_documents():
    """List all processed documents."""
    
    documents = processor.list_documents()
    
    items = [
        DocumentListItem(
            document_id=doc["document_id"],
            filename=doc["filename"],
            uploaded_at=datetime.fromisoformat(doc["uploaded_at"]) if doc.get("uploaded_at") else datetime.now(),
            status=doc["status"],
            stats=doc.get("stats")
        )
        for doc in documents
    ]
    
    return DocumentListResponse(documents=items)


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and its data."""
    
    success = processor.delete_document(document_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete document")
    
    # Clean up progress store
    if document_id in progress_store:
        del progress_store[document_id]
    
    # Clean up uploaded file
    file_path = f"./uploads/{document_id}.pdf"
    if os.path.exists(file_path):
        os.remove(file_path)
    
    return {"message": "Document deleted successfully"}
