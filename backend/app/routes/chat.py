"""API routes for chat and Q&A."""
from fastapi import APIRouter, HTTPException
from datetime import datetime
from typing import List, Dict, Any

from ..models.schemas import ChatRequest, ChatResponse, ChatMessage
from ..services.document_processor import get_document_processor
from ..services.embeddings import get_embedding_service
from ..services.vector_store import get_vector_store
from ..services.llm_service import get_llm_service

router = APIRouter(prefix="/chat", tags=["chat"])

# Get service instances
processor = get_document_processor()
embedding_service = get_embedding_service()
vector_store = get_vector_store()
llm_service = get_llm_service()

# In-memory chat history store
chat_history: Dict[str, List[Dict[str, Any]]] = {}


@router.post("/ask", response_model=ChatResponse)
async def ask_question(request: ChatRequest):
    """Ask a question about a document."""
    
    document_id = request.document_id
    question = request.question
    
    # Validate document exists
    doc = processor.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if doc["status"] != "completed":
        raise HTTPException(status_code=400, detail="Document still processing")
    
    try:
        import time
        start_time = time.time()
        
        # Step 1: Generate embedding for the question
        query_embedding = embedding_service.generate_single_embedding(question)
        
        # Step 2: Search for relevant chunks
        relevant_chunks = vector_store.search(
            document_id=document_id,
            query_embedding=query_embedding,
            top_k=5
        )
        
        if not relevant_chunks:
            return ChatResponse(
                answer="I couldn't find any relevant information in the document to answer your question.",
                sources=[],
                processing_time_ms=0
            )
        
        # Step 3: Generate answer using LLM
        llm_result = await llm_service.generate_answer(
            question=question,
            context_chunks=relevant_chunks
        )
        
        processing_time_ms = (time.time() - start_time) * 1000
        
        # Step 4: Store in chat history
        if document_id not in chat_history:
            chat_history[document_id] = []
        
        chat_history[document_id].append({
            "role": "user",
            "content": question,
            "timestamp": datetime.now().isoformat(),
            "sources": None
        })
        
        chat_history[document_id].append({
            "role": "assistant",
            "content": llm_result["answer"],
            "timestamp": datetime.now().isoformat(),
            "sources": llm_result["sources"]
        })
        
        return ChatResponse(
            answer=llm_result["answer"],
            sources=llm_result["sources"],
            processing_time_ms=processing_time_ms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process question: {str(e)}")


@router.get("/history/{document_id}", response_model=List[ChatMessage])
async def get_chat_history(document_id: str):
    """Get chat history for a document."""
    
    # Validate document exists
    doc = processor.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    history = chat_history.get(document_id, [])
    
    return [
        ChatMessage(
            role=msg["role"],
            content=msg["content"],
            timestamp=datetime.fromisoformat(msg["timestamp"]),
            sources=msg.get("sources")
        )
        for msg in history
    ]


@router.delete("/history/{document_id}")
async def clear_chat_history(document_id: str):
    """Clear chat history for a document."""
    
    # Validate document exists
    doc = processor.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if document_id in chat_history:
        chat_history[document_id] = []
    
    return {"message": "Chat history cleared successfully"}


@router.get("/health")
async def check_llm_health():
    """Check LLM service health."""
    health = await llm_service.check_health()
    return health
