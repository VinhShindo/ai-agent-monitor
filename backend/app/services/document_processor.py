"""
Document processing service for RAG
Extract text from PDF, DOCX, PPTX, TXT files
"""
import logging
import re
from pathlib import Path
from typing import List, Optional, Tuple

import PyPDF2
import docx
from pptx import Presentation

logger = logging.getLogger(__name__)

# Supported file extensions
SUPPORTED_EXTENSIONS = {
    '.pdf': 'PDF Document',
    '.docx': 'Word Document (DOCX)',
    '.pptx': 'PowerPoint Presentation (PPTX)',
    '.txt': 'Plain Text',
    '.md': 'Markdown',
}


class DocumentProcessor:
    """Process documents and extract text for RAG indexing"""
    
    @staticmethod
    def get_supported_extensions() -> List[str]:
        """Get list of supported file extensions"""
        return list(SUPPORTED_EXTENSIONS.keys())
    
    @staticmethod
    def is_supported(file_path: str) -> bool:
        """Check if file type is supported"""
        extension = Path(file_path).suffix.lower()
        return extension in SUPPORTED_EXTENSIONS
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from document based on file type
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Extracted text content
            
        Raises:
            ValueError: If file type is not supported
            FileNotFoundError: If file does not exist
            Exception: If extraction fails
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        extension = path.suffix.lower()
        
        if extension == '.pdf':
            return self._extract_from_pdf(file_path)
        elif extension == '.docx':
            return self._extract_from_docx(file_path)
        elif extension in ['.pptx', '.ppt']:
            return self._extract_from_pptx(file_path)
        elif extension in ['.txt', '.md']:
            return self._extract_from_txt(file_path)
        else:
            supported = ', '.join(SUPPORTED_EXTENSIONS.keys())
            raise ValueError(f"Unsupported file type: {extension}. Supported: {supported}")
    
    def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        try:
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text_parts = []
                for page_num, page in enumerate(reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                    except Exception as page_err:
                        logger.warning(f"Error extracting page {page_num}: {page_err}")
                        continue
                return "\n".join(text_parts).strip()
        except Exception as e:
            logger.error(f"Error extracting PDF {file_path}: {e}")
            raise Exception(f"Error extracting PDF: {str(e)}")
    
    def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX (Word 2007+)"""
        try:
            doc = docx.Document(file_path)
            text_parts = []
            
            # Extract from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        text_parts.append(" | ".join(row_text))
            
            return "\n".join(text_parts).strip()
        except Exception as e:
            logger.error(f"Error extracting DOCX {file_path}: {e}")
            raise Exception(f"Error extracting DOCX: {str(e)}")
    
    def _extract_from_pptx(self, file_path: str) -> str:
        """Extract text from PPTX"""
        try:
            prs = Presentation(file_path)
            text_parts = []
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_texts = [f"--- Slide {slide_num} ---"]
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_texts.append(shape.text.strip())
                if len(slide_texts) > 1:  # Has content besides slide header
                    text_parts.append("\n".join(slide_texts))
            return "\n\n".join(text_parts).strip()
        except Exception as e:
            logger.error(f"Error extracting PPTX {file_path}: {e}")
            raise Exception(f"Error extracting PPTX: {str(e)}")
    
    def _extract_from_txt(self, file_path: str) -> str:
        """Extract text from TXT/Markdown with encoding detection"""
        encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252', 'iso-8859-1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as file:
                    return file.read().strip()
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.error(f"Error reading TXT {file_path}: {e}")
                raise Exception(f"Error extracting TXT: {str(e)}")
        
        # Last resort: read as binary and decode with error handling
        try:
            with open(file_path, 'rb') as file:
                content = file.read()
                return content.decode('utf-8', errors='replace').strip()
        except Exception as e:
            logger.error(f"Error reading TXT with fallback {file_path}: {e}")
            raise Exception(f"Error extracting TXT: {str(e)}")
    
    def chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        overlap: int = 200,
        respect_sentences: bool = True
    ) -> List[str]:
        """Split text into chunks for embedding
        
        Args:
            text: Text to split
            chunk_size: Maximum size of each chunk in characters
            overlap: Number of overlapping characters between chunks
            respect_sentences: Try to break at sentence boundaries
            
        Returns:
            List of text chunks
        """
        if not text or not text.strip():
            return []
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        text_length = len(text)
        
        if text_length <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < text_length:
            end = min(start + chunk_size, text_length)
            chunk = text[start:end]
            
            # Try to break at sentence boundary if not at end of text
            if respect_sentences and end < text_length:
                # Find the best break point (sentence end)
                break_chars = ['. ', '! ', '? ', '\n', '; ']
                best_break = -1
                
                for break_char in break_chars:
                    last_pos = chunk.rfind(break_char)
                    if last_pos > chunk_size // 3:  # Only break if past 1/3 of chunk
                        best_break = max(best_break, last_pos + len(break_char))
                
                if best_break > 0:
                    chunk = chunk[:best_break]
                    end = start + best_break
            
            chunk = chunk.strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - overlap if end < text_length else text_length
            
            # Prevent infinite loop
            if start >= text_length or (end >= text_length and start == end - overlap):
                break
        
        # Remove any empty or too-short chunks, and deduplicate
        seen = set()
        result = []
        for chunk in chunks:
            if chunk and len(chunk) >= 50 and chunk not in seen:
                seen.add(chunk)
                result.append(chunk)
        
        logger.debug(f"Split text ({text_length} chars) into {len(result)} chunks")
        return result
    
    def get_file_info(self, file_path: str) -> Optional[dict]:
        """Get file information"""
        try:
            path = Path(file_path)
            return {
                "name": path.name,
                "extension": path.suffix.lower(),
                "size_bytes": path.stat().st_size,
                "is_supported": self.is_supported(file_path)
            }
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            return None

document_processor = DocumentProcessor()
