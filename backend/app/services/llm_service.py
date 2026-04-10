"""LLM service for generating answers using local Ollama models."""
import httpx
from typing import List, Dict, Any, Optional
import logging
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMService:
    """Generate answers using local Ollama LLM."""
    
    # Recommended models for different hardware constraints
    MODELS = {
        "fast": "llama3.2:3b",      # Fastest, good for simple Q&A
        "balanced": "phi4:4b",       # Good balance of speed and quality
        "quality": "mistral:7b",     # Better quality, needs more RAM
        "minimal": "gemma3:1b",      # Minimal resource usage
    }
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "gemma3:1b",
        timeout: float = 120.0
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)
        
        logger.info(f"LLM Service initialized with model: {model}")
    
    async def generate_answer(
        self,
        question: str,
        context_chunks: List[Dict[str, Any]],
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate an answer based on retrieved context."""
        
        # Build context from chunks
        context_text = self._build_context(context_chunks)
        
        # Build the prompt
        prompt = self._build_prompt(question, context_text, system_prompt)
        
        logger.info(f"Generating answer for question: {question[:50]}...")
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,  # Lower for more factual answers
                        "num_predict": 500,   # Max tokens to generate
                        "top_p": 0.9,
                    }
                }
            )
            
            response.raise_for_status()
            result = response.json()
            
            answer = result.get("response", "").strip()
            
            # Extract sources from context chunks
            sources = [
                {
                    "section": chunk["metadata"].get("section_name", "Unknown"),
                    "pages": f"{chunk['metadata'].get('page_start', '?')}-{chunk['metadata'].get('page_end', '?')}",
                    "score": round(chunk.get("score", 0), 3)
                }
                for chunk in context_chunks
            ]
            
            return {
                "answer": answer,
                "sources": sources,
                "model": self.model,
                "total_duration_ms": result.get("total_duration", 0) / 1_000_000,  # Convert to ms
            }
            
        except httpx.ConnectError:
            logger.error("Could not connect to Ollama. Is it running?")
            return {
                "answer": "Error: Could not connect to Ollama. Please ensure Ollama is running locally.",
                "sources": [],
                "model": self.model,
                "error": "connection_failed"
            }
        except Exception as e:
            logger.error(f"Failed to generate answer: {e}")
            return {
                "answer": f"Error generating answer: {str(e)}",
                "sources": [],
                "model": self.model,
                "error": str(e)
            }
    
    def _build_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved chunks."""
        context_parts = []
        
        for i, chunk in enumerate(chunks, 1):
            section = chunk["metadata"].get("section_name", "Unknown Section")
            content = chunk["content"]
            
            context_parts.append(
                f"[Excerpt {i} - Section: {section}]\n{content}\n"
            )
        
        return "\n".join(context_parts)
    
    def _build_prompt(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """Build the full prompt for the LLM."""
        
        if system_prompt is None:
            system_prompt = """You are a compliance intelligence assistant. Your task is to answer questions based ONLY on the provided document context.

Instructions:
1. Answer the question using ONLY the information in the provided context
2. If the answer is not in the context, say "I cannot find information about this in the document"
3. Be concise and factual
4. Cite specific sections when possible
5. Do not make up information or use outside knowledge"""

        prompt = f"""{system_prompt}

Document Context:
{context}

Question: {question}

Answer:"""
        
        return prompt
    
    async def check_health(self) -> Dict[str, Any]:
        """Check if Ollama is running and model is available."""
        try:
            # Check if Ollama is running
            response = await self.client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            
            models = response.json().get("models", [])
            available_models = [m["name"] for m in models]
            
            # Check if our model is available
            model_available = any(self.model in m for m in available_models)
            
            return {
                "status": "healthy" if model_available else "model_missing",
                "ollama_running": True,
                "model_available": model_available,
                "requested_model": self.model,
                "available_models": available_models
            }
            
        except httpx.ConnectError:
            return {
                "status": "unhealthy",
                "ollama_running": False,
                "error": "Cannot connect to Ollama"
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def list_available_models(self) -> List[str]:
        """List available models in Ollama."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            
            models = response.json().get("models", [])
            return [m["name"] for m in models]
            
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []


# Singleton instance
_llm_service = None


def get_llm_service(
    base_url: str = "http://localhost:11434",
    model: str = "gemma3:1b"
) -> LLMService:
    """Get or create LLM service singleton."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService(base_url, model)
    return _llm_service
