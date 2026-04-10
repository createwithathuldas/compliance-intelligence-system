"""Vector store service using ChromaDB for document storage and retrieval."""
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
import numpy as np
import logging
import os
from datetime import datetime
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VectorStore:
    """Store and retrieve document embeddings using ChromaDB."""
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        self.persist_directory = persist_directory
        
        # Ensure directory exists
        os.makedirs(persist_directory, exist_ok=True)
        
        # Initialize ChromaDB client with persistence
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        logger.info(f"ChromaDB initialized at: {persist_directory}")
    
    def create_collection(self, document_id: str) -> chromadb.Collection:
        """Create or get a collection for a document."""
        collection_name = f"doc_{document_id}"
        
        try:
            # Try to get existing collection
            collection = self.client.get_collection(name=collection_name)
            logger.info(f"Using existing collection: {collection_name}")
        except Exception:
            # Create new collection
            collection = self.client.create_collection(
                name=collection_name,
                metadata={
                    "document_id": document_id,
                    "created_at": datetime.now().isoformat()
                }
            )
            logger.info(f"Created new collection: {collection_name}")
        
        return collection
    
    def add_chunks(
        self,
        document_id: str,
        chunks: List[Any],
        embeddings: np.ndarray
    ) -> bool:
        """Add document chunks with embeddings to the store."""
        try:
            collection = self.create_collection(document_id)
            
            # Prepare data for ChromaDB
            ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
            documents = [chunk.content for chunk in chunks]
            metadatas = [
                {
                    "chunk_index": chunk.chunk_index,
                    "page_start": chunk.page_start,
                    "page_end": chunk.page_end,
                    "section_name": chunk.section_name,
                    "word_count": chunk.word_count,
                }
                for chunk in chunks
            ]
            
            # Convert embeddings to list
            embeddings_list = embeddings.tolist()
            
            # Add to collection in batches
            batch_size = 100
            for i in range(0, len(chunks), batch_size):
                end_idx = min(i + batch_size, len(chunks))
                collection.add(
                    ids=ids[i:end_idx],
                    documents=documents[i:end_idx],
                    metadatas=metadatas[i:end_idx],
                    embeddings=embeddings_list[i:end_idx]
                )
                logger.debug(f"Added batch {i//batch_size + 1}")
            
            logger.info(f"Added {len(chunks)} chunks to collection {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add chunks: {e}")
            return False
    
    def search(
        self,
        document_id: str,
        query_embedding: np.ndarray,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar chunks in a document."""
        try:
            collection_name = f"doc_{document_id}"
            collection = self.client.get_collection(name=collection_name)
            
            # Query the collection
            results = collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=top_k,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            formatted_results = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    formatted_results.append({
                        "id": results["ids"][0][i],
                        "content": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "distance": results["distances"][0][i],
                        "score": 1 - results["distances"][0][i]  # Convert distance to similarity score
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def delete_document(self, document_id: str) -> bool:
        """Delete a document's collection."""
        try:
            collection_name = f"doc_{document_id}"
            self.client.delete_collection(name=collection_name)
            logger.info(f"Deleted collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete collection: {e}")
            return False
    
    def get_document_stats(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get statistics for a document collection."""
        try:
            collection_name = f"doc_{document_id}"
            collection = self.client.get_collection(name=collection_name)
            count = collection.count()
            
            return {
                "document_id": document_id,
                "chunk_count": count
            }
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return None
    
    def list_documents(self) -> List[str]:
        """List all document collections."""
        try:
            collections = self.client.list_collections()
            document_ids = []
            for collection in collections:
                name = collection.name if hasattr(collection, 'name') else str(collection)
                if name.startswith("doc_"):
                    doc_id = name.replace("doc_", "")
                    document_ids.append(doc_id)
            return document_ids
        except Exception as e:
            logger.error(f"Failed to list documents: {e}")
            return []


# Singleton instance
_vector_store = None


def get_vector_store(persist_directory: str = "./chroma_db") -> VectorStore:
    """Get or create vector store singleton."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore(persist_directory)
    return _vector_store
