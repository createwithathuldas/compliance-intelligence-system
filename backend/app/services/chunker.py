"""Text chunking service for splitting documents into semantic chunks."""
from typing import List, Dict, Any
from dataclasses import dataclass
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TextChunk:
    content: str
    chunk_index: int
    page_start: int
    page_end: int
    section_name: str
    word_count: int
    metadata: Dict[str, Any]


class TextChunker:
    """Split documents into semantic chunks for embedding."""
    
    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 128,
        separators: List[str] = None
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]
    
    def chunk_document(
        self,
        pages: List[Any],
        sections: List[Dict[str, Any]]
    ) -> List[TextChunk]:
        """Split document pages into semantic chunks."""
        logger.info(f"Chunking {len(pages)} pages")
        
        chunks = []
        chunk_index = 0
        
        # Process each section separately for better context
        for section in sections:
            section_name = section["name"]
            page_start = section["page_start"]
            page_end = section["page_end"]
            
            # Get text for this section
            section_text = ""
            for page in pages:
                if page_start <= page.page_number <= page_end:
                    section_text += page.text + "\n\n"
            
            # Split section into chunks
            section_chunks = self._split_text(
                text=section_text,
                section_name=section_name,
                page_start=page_start,
                page_end=page_end,
                start_index=chunk_index
            )
            
            chunks.extend(section_chunks)
            chunk_index += len(section_chunks)
        
        logger.info(f"Created {len(chunks)} chunks")
        return chunks
    
    def _split_text(
        self,
        text: str,
        section_name: str,
        page_start: int,
        page_end: int,
        start_index: int
    ) -> List[TextChunk]:
        """Split text into overlapping chunks."""
        chunks = []
        
        # Clean text
        text = self._clean_text(text)
        
        if len(text.split()) <= self.chunk_size:
            # Text is small enough, no need to split
            return [TextChunk(
                content=text,
                chunk_index=start_index,
                page_start=page_start,
                page_end=page_end,
                section_name=section_name,
                word_count=len(text.split()),
                metadata={}
            )]
        
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        current_chunk = []
        current_word_count = 0
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            paragraph_word_count = len(paragraph.split())
            
            if current_word_count + paragraph_word_count <= self.chunk_size:
                current_chunk.append(paragraph)
                current_word_count += paragraph_word_count
            else:
                # Save current chunk
                if current_chunk:
                    chunk_text = '\n\n'.join(current_chunk)
                    chunks.append(TextChunk(
                        content=chunk_text,
                        chunk_index=start_index + len(chunks),
                        page_start=page_start,
                        page_end=page_end,
                        section_name=section_name,
                        word_count=len(chunk_text.split()),
                        metadata={}
                    ))
                
                # Start new chunk with overlap
                if self.chunk_overlap > 0 and current_chunk:
                    # Keep last few paragraphs for overlap
                    overlap_words = 0
                    overlap_paragraphs = []
                    for p in reversed(current_chunk):
                        p_words = len(p.split())
                        if overlap_words + p_words <= self.chunk_overlap:
                            overlap_paragraphs.insert(0, p)
                            overlap_words += p_words
                        else:
                            break
                    current_chunk = overlap_paragraphs + [paragraph]
                    current_word_count = overlap_words + paragraph_word_count
                else:
                    current_chunk = [paragraph]
                    current_word_count = paragraph_word_count
        
        # Don't forget the last chunk
        if current_chunk:
            chunk_text = '\n\n'.join(current_chunk)
            chunks.append(TextChunk(
                content=chunk_text,
                chunk_index=start_index + len(chunks),
                page_start=page_start,
                page_end=page_end,
                section_name=section_name,
                word_count=len(chunk_text.split()),
                metadata={}
            ))
        
        return chunks
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove page numbers (common patterns)
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
        # Remove header/footer patterns
        text = re.sub(r'\n\s*Page \d+ of \d+\s*\n', '\n', text, flags=re.IGNORECASE)
        return text.strip()
    
    def chunk_by_tokens(
        self,
        text: str,
        max_tokens: int = 512
    ) -> List[str]:
        """Simple token-based chunking as fallback."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), max_tokens - self.chunk_overlap):
            chunk_words = words[i:i + max_tokens]
            chunks.append(' '.join(chunk_words))
        
        return chunks
