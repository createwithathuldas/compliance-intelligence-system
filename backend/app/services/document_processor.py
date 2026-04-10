"""Document processing service that orchestrates the entire pipeline."""
from .pdf_extractor import PDFExtractor
from .chunker import TextChunker
from .embeddings import get_embedding_service
from .vector_store import get_vector_store
from typing import Dict, Any, Optional, Callable
import logging
import uuid
import os
import json
from datetime import datetime
from dataclasses import asdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Orchestrate the document processing pipeline."""
    
    def __init__(
        self,
        upload_dir: str = "./uploads",
        chroma_dir: str = "./chroma_db",
        embedding_model: str = "bge-small"
    ):
        self.upload_dir = upload_dir
        self.chroma_dir = chroma_dir
        self.embedding_model = embedding_model
        
        # Initialize components
        self.pdf_extractor = PDFExtractor()
        self.chunker = TextChunker(chunk_size=512, chunk_overlap=128)
        self.embedding_service = get_embedding_service(embedding_model)
        self.vector_store = get_vector_store(chroma_dir)
        
        # Ensure directories exist
        os.makedirs(upload_dir, exist_ok=True)
        
        # In-memory store for document metadata
        self.documents: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Document processor initialized")
    
    async def process_document(
        self,
        file_path: str,
        filename: str,
        document_id: Optional[str] = None,
        progress_callback: Optional[Callable[[str, int, str], None]] = None
    ) -> Dict[str, Any]:
        """Process a PDF document through the entire pipeline."""
        
        if document_id is None:
            document_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        logger.info(f"Starting processing for document: {filename}")
        
        # Initialize document record
        self.documents[document_id] = {
            "document_id": document_id,
            "filename": filename,
            "status": "extracting",
            "progress": 0,
            "uploaded_at": datetime.now().isoformat(),
            "stats": {}
        }
        
        try:
            # Step 1: Extract text from PDF
            if progress_callback:
                progress_callback(document_id, 10, "Extracting text from PDF...")
            
            extracted_doc = self.pdf_extractor.extract(file_path, filename)
            
            self.documents[document_id]["status"] = "chunking"
            self.documents[document_id]["progress"] = 30
            
            # Step 2: Chunk the document
            if progress_callback:
                progress_callback(document_id, 30, "Chunking document...")
            
            chunks = self.chunker.chunk_document(
                pages=extracted_doc.pages,
                sections=extracted_doc.sections
            )
            
            self.documents[document_id]["status"] = "embedding"
            self.documents[document_id]["progress"] = 50
            
            # Step 3: Generate embeddings
            if progress_callback:
                progress_callback(document_id, 50, "Generating embeddings...")
            
            chunk_texts = [chunk.content for chunk in chunks]
            embeddings = self.embedding_service.generate_embeddings(
                chunk_texts,
                show_progress=True
            )
            
            self.documents[document_id]["status"] = "storing"
            self.documents[document_id]["progress"] = 80
            
            # Step 4: Store in vector database
            if progress_callback:
                progress_callback(document_id, 80, "Storing in database...")
            
            success = self.vector_store.add_chunks(document_id, chunks, embeddings)
            
            if not success:
                raise Exception("Failed to store chunks in vector database")
            
            # Step 5: Extract topics for overview
            if progress_callback:
                progress_callback(document_id, 90, "Analyzing content...")
            
            topics = self.pdf_extractor.extract_key_topics(extracted_doc.full_text)
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Update document record
            self.documents[document_id].update({
                "status": "completed",
                "progress": 100,
                "stats": {
                    "total_pages": extracted_doc.total_pages,
                    "total_words": len(extracted_doc.full_text.split()),
                    "total_chunks": len(chunks),
                    "total_sections": len(extracted_doc.sections),
                    "processing_time_seconds": processing_time
                },
                "topics": topics,
                "sections": [
                    {
                        "name": s["name"],
                        "page_start": s["page_start"],
                        "page_end": s["page_end"],
                        "word_count": s["word_count"]
                    }
                    for s in extracted_doc.sections
                ]
            })
            
            if progress_callback:
                progress_callback(document_id, 100, "Processing complete!")
            
            logger.info(f"Document {document_id} processed successfully in {processing_time:.2f}s")
            
            return {
                "document_id": document_id,
                "status": "completed",
                "stats": self.documents[document_id]["stats"]
            }
            
        except Exception as e:
            logger.error(f"Failed to process document: {e}")
            self.documents[document_id]["status"] = "failed"
            self.documents[document_id]["error"] = str(e)
            raise
    
    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get document metadata."""
        return self.documents.get(document_id)
    
    def get_document_overview(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get document overview with stats, topics, and sections."""
        doc = self.documents.get(document_id)
        if not doc:
            return None
        
        # Generate chart data
        chart_data = self._generate_chart_data(doc)
        
        return {
            "document_id": document_id,
            "filename": doc["filename"],
            "stats": doc.get("stats", {}),
            "topics": doc.get("topics", []),
            "sections": doc.get("sections", []),
            "chart_data": chart_data
        }
    
    def _generate_chart_data(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data for charts."""
        topics = doc.get("topics", [])
        sections = doc.get("sections", [])
        
        # Topic distribution chart
        topic_chart = {
            "labels": [t["topic"] for t in topics[:8]],
            "datasets": [{
                "label": "Mentions",
                "data": [t["mentions"] for t in topics[:8]],
                "backgroundColor": [
                    "#7DAACB", "#E8DBB3", "#CE2626", "#5A9BD5",
                    "#D4C99E", "#B84A4A", "#8FB8D4", "#E5D9A8"
                ]
            }]
        }
        
        # Section word count chart
        section_chart = {
            "labels": [s["name"][:20] + "..." if len(s["name"]) > 20 else s["name"] for s in sections],
            "datasets": [{
                "label": "Word Count",
                "data": [s["word_count"] for s in sections],
                "backgroundColor": "#7DAACB"
            }]
        }
        
        # Risk level distribution
        risk_counts = {"High": 0, "Medium": 0, "Low": 0}
        for topic in topics:
            risk = topic.get("risk_level", "Low")
            if risk in risk_counts:
                risk_counts[risk] += 1
        
        risk_chart = {
            "labels": list(risk_counts.keys()),
            "datasets": [{
                "label": "Topics",
                "data": list(risk_counts.values()),
                "backgroundColor": ["#CE2626", "#E8DBB3", "#7DAACB"]
            }]
        }
        
        return {
            "topic_distribution": topic_chart,
            "section_word_count": section_chart,
            "risk_distribution": risk_chart
        }
    
    def list_documents(self) -> list:
        """List all processed documents."""
        return [
            {
                "document_id": doc_id,
                "filename": doc["filename"],
                "uploaded_at": doc.get("uploaded_at"),
                "status": doc["status"],
                "stats": doc.get("stats")
            }
            for doc_id, doc in self.documents.items()
        ]
    
    def delete_document(self, document_id: str) -> bool:
        """Delete a document and its data."""
        try:
            # Remove from vector store
            self.vector_store.delete_document(document_id)
            
            # Remove from memory
            if document_id in self.documents:
                del self.documents[document_id]
            
            return True
        except Exception as e:
            logger.error(f"Failed to delete document: {e}")
            return False


# Singleton instance
_processor = None


def get_document_processor(
    upload_dir: str = "./uploads",
    chroma_dir: str = "./chroma_db"
) -> DocumentProcessor:
    """Get or create document processor singleton."""
    global _processor
    if _processor is None:
        _processor = DocumentProcessor(upload_dir, chroma_dir)
    return _processor
