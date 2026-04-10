"""PDF text extraction service using pdfplumber and PyMuPDF."""
import pdfplumber
import fitz  # PyMuPDF
import re
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    tables: List[List[List[str]]]
    word_count: int


@dataclass
class ExtractedDocument:
    filename: str
    total_pages: int
    pages: List[ExtractedPage]
    full_text: str
    metadata: Dict[str, Any]
    sections: List[Dict[str, Any]]


class PDFExtractor:
    """Extract text and structure from PDF documents."""
    
    def __init__(self):
        self.section_patterns = [
            r'^\s*(?:Section|Chapter|Article)\s+\d+[.:]?\s+(.+)$',
            r'^\s*\d+\.\d*\s+([A-Z][^.]+)$',
            r'^\s*(?:\d+\.)+\s+([A-Z][^.]+)$',
        ]
    
    def extract(self, file_path: str, filename: str) -> ExtractedDocument:
        """Extract content from a PDF file."""
        logger.info(f"Extracting PDF: {filename}")
        
        # Use pdfplumber for text extraction
        pages = []
        full_text_parts = []
        
        with pdfplumber.open(file_path) as pdf:
            total_pages = len(pdf.pages)
            
            for i, page in enumerate(pdf.pages):
                page_num = i + 1
                
                # Extract text
                text = page.extract_text() or ""
                
                # Extract tables
                tables = page.extract_tables() or []
                
                # Clean tables - convert to strings
                cleaned_tables = []
                for table in tables:
                    cleaned_table = []
                    for row in table:
                        cleaned_row = [str(cell) if cell is not None else "" for cell in row]
                        cleaned_table.append(cleaned_row)
                    cleaned_tables.append(cleaned_table)
                
                word_count = len(text.split())
                
                extracted_page = ExtractedPage(
                    page_number=page_num,
                    text=text,
                    tables=cleaned_tables,
                    word_count=word_count
                )
                pages.append(extracted_page)
                full_text_parts.append(text)
                
                logger.debug(f"Page {page_num}: {word_count} words")
        
        full_text = "\n\n".join(full_text_parts)
        
        # Extract metadata using PyMuPDF
        metadata = self._extract_metadata(file_path)
        
        # Detect sections
        sections = self._detect_sections(pages)
        
        doc = ExtractedDocument(
            filename=filename,
            total_pages=total_pages,
            pages=pages,
            full_text=full_text,
            metadata=metadata,
            sections=sections
        )
        
        logger.info(f"Extracted {total_pages} pages, {len(full_text.split())} words")
        return doc
    
    def _extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract PDF metadata using PyMuPDF."""
        try:
            doc = fitz.open(file_path)
            metadata = {
                "title": doc.metadata.get("title", ""),
                "author": doc.metadata.get("author", ""),
                "subject": doc.metadata.get("subject", ""),
                "creator": doc.metadata.get("creator", ""),
                "producer": doc.metadata.get("producer", ""),
                "creation_date": doc.metadata.get("creationDate", ""),
                "modification_date": doc.metadata.get("modDate", ""),
            }
            doc.close()
            return metadata
        except Exception as e:
            logger.warning(f"Could not extract metadata: {e}")
            return {}
    
    def _detect_sections(self, pages: List[ExtractedPage]) -> List[Dict[str, Any]]:
        """Detect document sections based on headings."""
        sections = []
        current_section = None
        
        for page in pages:
            lines = page.text.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Check for section patterns
                for pattern in self.section_patterns:
                    match = re.match(pattern, line, re.IGNORECASE)
                    if match:
                        section_name = match.group(1).strip() if match.groups() else line
                        
                        # Save previous section
                        if current_section:
                            current_section["page_end"] = page.page_number
                            sections.append(current_section)
                        
                        # Start new section
                        current_section = {
                            "name": section_name,
                            "page_start": page.page_number,
                            "page_end": page.page_number,
                            "word_count": 0
                        }
                        break
            
            # Update word count for current section
            if current_section:
                current_section["word_count"] += page.word_count
        
        # Add final section
        if current_section:
            sections.append(current_section)
        
        # If no sections detected, create default sections
        if not sections:
            # Split into chunks of ~10 pages
            chunk_size = max(1, len(pages) // 5)
            for i in range(0, len(pages), chunk_size):
                chunk_pages = pages[i:i + chunk_size]
                sections.append({
                    "name": f"Part {i // chunk_size + 1}",
                    "page_start": chunk_pages[0].page_number,
                    "page_end": chunk_pages[-1].page_number,
                    "word_count": sum(p.word_count for p in chunk_pages)
                })
        
        return sections
    
    def extract_key_topics(self, text: str) -> List[Dict[str, Any]]:
        """Extract key topics and their frequency from text."""
        # Common compliance-related keywords
        compliance_keywords = {
            "privacy": ["privacy", "personal data", "pii", "gdpr", "confidential"],
            "security": ["security", "protection", "safeguard", "encryption", "access control"],
            "data retention": ["retention", "retain", "storage period", "delete after"],
            "consent": ["consent", "permission", "authorize", "approval"],
            "breach": ["breach", "incident", "violation", "unauthorized access"],
            "audit": ["audit", "review", "assessment", "monitoring"],
            "compliance": ["compliance", "regulatory", "regulation", "legal requirement"],
            "risk": ["risk", "threat", "vulnerability", "mitigation"],
            "reporting": ["report", "notification", "disclosure", "inform"],
            "training": ["training", "awareness", "education", "personnel"],
        }
        
        text_lower = text.lower()
        topics = []
        
        for topic, keywords in compliance_keywords.items():
            mentions = 0
            for keyword in keywords:
                mentions += len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
            
            if mentions > 0:
                # Determine risk level based on mentions
                if mentions >= 15:
                    risk_level = "High"
                elif mentions >= 8:
                    risk_level = "Medium"
                else:
                    risk_level = "Low"
                
                topics.append({
                    "topic": topic.title(),
                    "mentions": mentions,
                    "risk_level": risk_level,
                    "keywords": keywords,
                    "relevant_sections": []
                })
        
        # Sort by mentions
        topics.sort(key=lambda x: x["mentions"], reverse=True)
        return topics[:10]  # Return top 10 topics
