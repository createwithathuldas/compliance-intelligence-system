"""Embedding generation service using sentence-transformers."""
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any
import numpy as np
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmbeddingService:
    """Generate embeddings for text chunks using local models."""
    
    # Lightweight models good for CPU-only deployment
    MODEL_OPTIONS = {
        "bge-small": "BAAI/bge-small-en-v1.5",  # 384 dims, ~100MB
        "minilm": "sentence-transformers/all-MiniLM-L6-v2",  # 384 dims, ~80MB
        "bge-base": "BAAI/bge-base-en-v1.5",  # 768 dims, ~200MB
    }
    
    def __init__(self, model_name: str = "bge-small"):
        self.model_name = model_name
        self.model_id = self.MODEL_OPTIONS.get(model_name, self.MODEL_OPTIONS["bge-small"])
        self.model = None
        self.embedding_dim = None
        
    def load_model(self):
        """Load the embedding model."""
        if self.model is None:
            logger.info(f"Loading embedding model: {self.model_id}")
            try:
                self.model = SentenceTransformer(self.model_id)
                self.embedding_dim = self.model.get_sentence_embedding_dimension()
                logger.info(f"Model loaded. Embedding dimension: {self.embedding_dim}")
            except Exception as e:
                logger.error(f"Failed to load model: {e}")
                raise
        return self.model
    
    def generate_embeddings(
        self,
        texts: List[str],
        batch_size: int = 32,
        show_progress: bool = True
    ) -> np.ndarray:
        """Generate embeddings for a list of texts."""
        model = self.load_model()
        
        logger.info(f"Generating embeddings for {len(texts)} texts")
        
        # Clean texts
        cleaned_texts = [self._clean_text(t) for t in texts]
        
        # Generate embeddings
        embeddings = model.encode(
            cleaned_texts,
            batch_size=batch_size,
            show_progress_bar=show_progress,
            convert_to_numpy=True,
            normalize_embeddings=True  # L2 normalize for cosine similarity
        )
        
        logger.info(f"Generated embeddings shape: {embeddings.shape}")
        return embeddings
    
    def generate_single_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for a single text."""
        model = self.load_model()
        
        cleaned_text = self._clean_text(text)
        embedding = model.encode(
            cleaned_text,
            convert_to_numpy=True,
            normalize_embeddings=True
        )
        
        return embedding
    
    def _clean_text(self, text: str) -> str:
        """Clean text before embedding."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = " ".join(text.split())
        
        # Truncate very long texts (model limit is typically 512 tokens)
        words = text.split()
        if len(words) > 1000:
            text = " ".join(words[:1000])
        
        return text.strip()
    
    def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """Compute cosine similarity between two embeddings."""
        # Embeddings are already normalized, so dot product = cosine similarity
        return float(np.dot(embedding1, embedding2))
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model."""
        if self.model is None:
            self.load_model()
        
        return {
            "model_name": self.model_name,
            "model_id": self.model_id,
            "embedding_dimension": self.embedding_dim,
            "max_seq_length": self.model.get_max_seq_length() if self.model else None
        }


# Singleton instance for reuse
_embedding_service = None


def get_embedding_service(model_name: str = "bge-small") -> EmbeddingService:
    """Get or create embedding service singleton."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService(model_name)
    return _embedding_service
