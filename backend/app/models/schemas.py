"""Pydantic models for API requests and responses."""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    STORING = "storing"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    status: ProcessingStatus
    message: str


class ProcessingProgress(BaseModel):
    document_id: str
    status: ProcessingStatus
    progress_percent: int
    current_step: str
    message: Optional[str] = None


class DocumentStats(BaseModel):
    total_pages: int
    total_words: int
    total_chunks: int
    total_sections: int
    processing_time_seconds: float


class TopicInfo(BaseModel):
    topic: str
    mentions: int
    risk_level: str
    relevant_sections: List[str]


class SectionInfo(BaseModel):
    name: str
    page_start: int
    page_end: int
    word_count: int


class DocumentOverview(BaseModel):
    document_id: str
    filename: str
    stats: DocumentStats
    topics: List[TopicInfo]
    sections: List[SectionInfo]
    chart_data: Dict[str, Any]


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime
    sources: Optional[List[Dict[str, Any]]] = None


class ChatRequest(BaseModel):
    document_id: str
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    processing_time_ms: float


class DocumentListItem(BaseModel):
    document_id: str
    filename: str
    uploaded_at: datetime
    status: ProcessingStatus
    stats: Optional[DocumentStats] = None


class DocumentListResponse(BaseModel):
    documents: List[DocumentListItem]
