"""
RAG (Retrieval-Augmented Generation) Service
Uses Sentence Transformers for embeddings and Chroma vector store
"""
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Disable Chroma telemetry at process level before importing chromadb.
os.environ.setdefault("ANONYMIZED_TELEMETRY", "FALSE")
os.environ.setdefault("CHROMA_PRODUCT_TELEMETRY_IMPL", "app.services.rag_service.NoOpProductTelemetry")
os.environ.setdefault("CHROMA_TELEMETRY_IMPL", "app.services.rag_service.NoOpProductTelemetry")

import chromadb
import numpy as np
from chromadb.config import Component, Settings
from sentence_transformers import SentenceTransformer

from app.services.document_processor import document_processor

logger = logging.getLogger(__name__)

# Initialize embedding model (local, free, no API needed)
# AITeamVN/Vietnamese_Embedding: Specialized for Vietnamese semantic similarity
embedding_model = SentenceTransformer('AITeamVN/Vietnamese_Embedding')
EMBEDDING_DIM = embedding_model.get_sentence_embedding_dimension()

CHROMA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "chroma_store"


class NoOpProductTelemetry(Component):
    """Disable Chroma product telemetry events in this deployment."""

    def __init__(self, system):
        super().__init__(system)

    def capture(self, event) -> None:
        return None


class RAGService:
    """RAG service for document indexing and retrieval (Chroma persistence)"""
    
    def __init__(self):
        CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(
                anonymized_telemetry=False,
                chroma_product_telemetry_impl="app.services.rag_service.NoOpProductTelemetry",
                chroma_telemetry_impl="app.services.rag_service.NoOpProductTelemetry",
            ),
        )
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        self.embedding_model = embedding_model
    
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding using Sentence Transformers (local, free)
        
        Returns:
            List[float] on success, None on failure
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding generation")
            return None
        try:
            embedding = embedding_model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return None
    
    def index_document(
        self,
        document_id: int,
        file_path: str,
        metadata: Optional[Dict] = None
    ) -> Tuple[bool, str]:
        """
        Index a document:
        1. Extract text
        2. Split into chunks
        3. Generate embeddings
        4. Store in ChromaDB with metadata
        
        Returns:
            Tuple[bool, str]: (success, message)
        """
        metadata = metadata or {}
        try:
            text = document_processor.extract_text(file_path)

            if not text or len(text.strip()) < 10:
                # Fallback for scanned/image-based PDFs: index metadata text so doc is still searchable.
                text = self._build_fallback_text(metadata, file_path)
                if len(text.strip()) < 10:
                    msg = (
                        f"Document {document_id} has no extractable text "
                        "(likely scanned PDF/image without OCR)"
                    )
                    logger.warning(msg)
                    return False, msg
                logger.warning(
                    "Document %s has no extractable body text; using metadata fallback for indexing",
                    document_id,
                )
            
            chunks = document_processor.chunk_text(text, chunk_size=1000, overlap=200)
            
            if not chunks:
                msg = f"Document {document_id} had no valid chunks"
                logger.warning(msg)
                return False, msg
            
            ids = []
            docs = []
            embeddings = []
            metadatas = []
            skipped_chunks = 0
            
            base_metadata = self._sanitize_metadata({
                "document_id": document_id,
                "title": metadata.get("title"),
                "category": metadata.get("category"),
                "course_id": metadata.get("course_id"),
                "major_id": metadata.get("major_id"),
                "uploaded_by": metadata.get("uploaded_by"),
                "is_public": metadata.get("is_public", True),
                "tags": metadata.get("tags", []),
            })
            
            for i, chunk in enumerate(chunks):
                embedding = self.generate_embedding(chunk)
                if embedding is None:
                    skipped_chunks += 1
                    logger.warning(f"Skipped chunk {i} of document {document_id} due to embedding failure")
                    continue
                    
                chunk_id = f"{document_id}_{i}"
                ids.append(chunk_id)
                docs.append(chunk)
                embeddings.append(embedding)
                metadatas.append({
                    **base_metadata,
                    "chunk_id": i,
                })
            
            if not ids:
                msg = f"Document {document_id}: All chunks failed embedding generation"
                logger.error(msg)
                return False, msg
            
            # Remove old chunks before upsert to avoid duplicates
            try:
                self.collection.delete(where={"document_id": document_id})
            except Exception as del_err:
                logger.warning(f"Could not delete existing chunks for document {document_id}: {del_err}")
            
            self.collection.upsert(
                ids=ids,
                documents=docs,
                embeddings=embeddings,
                metadatas=metadatas
            )
            
            msg = f"Indexed document {document_id}: {len(ids)} chunks (skipped {skipped_chunks})"
            logger.info(f"✓ {msg}")
            return True, msg
            
        except Exception as e:
            msg = f"Error indexing document {document_id}: {e}"
            logger.error(msg)
            return False, msg

    def _build_fallback_text(self, metadata: Optional[Dict], file_path: str) -> str:
        """Build a synthetic text block from metadata when file text extraction fails."""
        metadata = metadata or {}
        title = str(metadata.get("title") or "").strip()
        description = str(metadata.get("description") or "").strip()
        category = str(metadata.get("category") or "").strip()

        raw_tags = metadata.get("tags") or []
        if isinstance(raw_tags, str):
            tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
        elif isinstance(raw_tags, list):
            tags = [str(t).strip() for t in raw_tags if str(t).strip()]
        else:
            tags = []

        name = Path(file_path).name

        parts = [
            f"Tai lieu: {title or name}",
            f"Ten tep: {name}",
            f"Danh muc: {category or 'khong ro'}",
        ]
        if description:
            parts.append(f"Mo ta: {description}")
        if tags:
            parts.append("The: " + ", ".join(tags))

        # Add a stable sentence to keep chunk length above threshold in processor.
        parts.append(
            "Noi dung van ban khong the trich xuat truc tiep tu tep. "
            "Tai lieu nay duoc index tu metadata de co the tim kiem co ban."
        )
        return "\n".join(parts).strip()
    
    def search_similar(
        self,
        query: str,
        top_k: int = 5,
        document_ids: Optional[List[int]] = None,
        min_similarity: float = 0.35,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for similar chunks using query embedding + metadata filters
        
        Args:
            query: Search query text
            top_k: Number of results to return
            document_ids: Optional list of document IDs to filter
            min_similarity: Minimum similarity threshold (0-1)
            filters: Optional metadata filters (category, course_id, etc.)
            
        Returns:
            List of matching document chunks with similarity scores
        """
        if not query or not query.strip():
            logger.warning("Empty query provided for search")
            return []
            
        try:
            query_embedding = self.generate_embedding(query)
            if query_embedding is None:
                logger.error("Failed to generate query embedding")
                return []
            
            where: Dict = {}
            if document_ids:
                where["document_id"] = {"$in": document_ids}
            
            if filters:
                if filters.get("category"):
                    where["category"] = filters["category"]
                if filters.get("course_id") is not None:
                    where["course_id"] = filters["course_id"]
                if filters.get("major_id") is not None:
                    where["major_id"] = filters["major_id"]
                if filters.get("uploaded_by") is not None:
                    where["uploaded_by"] = filters["uploaded_by"]
                if filters.get("is_public") is not None:
                    where["is_public"] = filters["is_public"]
            
            result = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=max(top_k * 2, top_k),
                where=where or None,
            )
            
            hits = []
            ids = result.get("ids", [[]])[0]
            docs = result.get("documents", [[]])[0]
            distances = result.get("distances", [[]])[0]
            metadatas = result.get("metadatas", [[]])[0]
            
            tag_filter = set(filters.get("tags", [])) if filters and filters.get("tags") else None
            
            for chunk_id, doc_text, distance, metadata in zip(ids, docs, distances, metadatas):
                # Cosine distance to similarity conversion
                similarity = 1 - distance if distance is not None else 0.0
                
                if similarity < min_similarity:
                    continue
                
                # Handle tags - could be stored as comma-separated string or list
                raw_tags = metadata.get("tags", "")
                if isinstance(raw_tags, list):
                    metadata_tags = set(raw_tags)
                elif isinstance(raw_tags, str) and raw_tags:
                    metadata_tags = set(t.strip() for t in raw_tags.split(",") if t.strip())
                else:
                    metadata_tags = set()
                    
                if tag_filter and not tag_filter.issubset(metadata_tags):
                    continue
                
                hits.append({
                    "chunk_uuid": chunk_id,
                    "document_id": metadata.get("document_id"),
                    "chunk_id": metadata.get("chunk_id"),
                    "text": doc_text,
                    "similarity": round(similarity, 4),
                    "metadata": metadata
                })
            
            hits.sort(key=lambda x: x["similarity"], reverse=True)
            logger.debug(f"Search query '{query[:50]}...' returned {len(hits[:top_k])} results")
            return hits[:top_k]
            
        except Exception as e:
            logger.error(f"Error searching: {e}")
            return []
    
    def search_with_citations(
        self,
        query: str,
        top_k: int = 5,
        document_ids: Optional[List[int]] = None,
        min_similarity: float = 0.35,
        filters: Optional[Dict] = None
    ) -> Dict:
        """
        Enhanced search that returns results WITH citations and confidence
        
        Args:
            query: Search query text
            top_k: Number of results to return
            document_ids: Optional list of document IDs to filter
            min_similarity: Minimum similarity threshold (0-1)
            filters: Optional metadata filters (category, course_id, etc.)
            
        Returns:
            Dict with 'results' (chunks), 'citations' (formatted sources), 'confidence'
        """
        # Use existing search_similar method
        results = self.search_similar(
            query=query,
            top_k=top_k,
            document_ids=document_ids,
            min_similarity=min_similarity,
            filters=filters
        )
        
        # Generate citations from results
        citations = self._format_citations(results)
        confidence = self._calculate_confidence(results)
        
        return {
            "results": results,
            "citations": citations,
            "has_results": len(results) > 0,
            "confidence": confidence
        }
    
    def _format_citations(self, results: List[Dict]) -> List[Dict]:
        """
        Format search results into structured citations
        
        Args:
            results: List of search results with metadata
            
        Returns:
            List of citation objects with document info
        """
        citations = []
        seen_docs = set()
        
        for result in results:
            doc_id = result.get("document_id")
            if not doc_id or doc_id in seen_docs:
                continue
            
            seen_docs.add(doc_id)
            metadata = result.get("metadata", {})
            
            citation = {
                "document_id": doc_id,
                "title": metadata.get("title", f"Tài liệu {doc_id}"),
                "category": metadata.get("category"),
                "chunk_id": result.get("chunk_id"),
                "similarity": result.get("similarity"),
                "excerpt": result.get("text", "")[:200] + "..." if len(result.get("text", "")) > 200 else result.get("text", "")
            }
            
            # Add optional fields if present
            if metadata.get("course_id"):
                citation["course_id"] = metadata["course_id"]
            if metadata.get("major_id"):
                citation["major_id"] = metadata["major_id"]
            if metadata.get("version"):
                citation["version"] = metadata["version"]
            if metadata.get("effective_date"):
                citation["effective_date"] = metadata["effective_date"]
            
            citations.append(citation)
        
        return citations
    
    def _calculate_confidence(self, results: List[Dict]) -> str:
        """
        Calculate confidence level based on search results
        
        Args:
            results: List of search results
            
        Returns:
            Confidence level: "high", "medium", "low", or "none"
        """
        if not results:
            return "none"
        
        top_similarity = results[0].get("similarity", 0)
        result_count = len(results)
        
        # Confidence thresholds
        if top_similarity >= 0.8 and result_count >= 2:
            return "high"
        elif top_similarity >= 0.6 and result_count >= 1:
            return "medium"
        elif top_similarity >= 0.4:
            return "low"
        else:
            return "none"
    
    def search_with_context(
        self,
        query: str,
        top_k: int = 5,
        **kwargs
    ) -> Tuple[str, List[Dict], str]:
        """
        Search and return formatted context with citations and confidence
        
        Args:
            query: Search query
            top_k: Number of results
            **kwargs: Additional search parameters (document_ids, filters, etc.)
            
        Returns:
            Tuple of (context_text, citations, confidence_level)
        """
        search_result = self.search_with_citations(query, top_k=top_k, **kwargs)
        
        results = search_result.get("results", [])
        citations = search_result.get("citations", [])
        confidence = search_result.get("confidence", "none")
        
        # Build context from results
        context_parts = []
        for i, result in enumerate(results, 1):
            text = result.get("text", "")
            metadata = result.get("metadata", {})
            title = metadata.get("title", "Không rõ nguồn")
            
            context_parts.append(f"[Nguồn {i}: {title}]\n{text}\n")
        
        context_text = "\n".join(context_parts) if context_parts else ""
        
        return context_text, citations, confidence
    
    def remove_document(self, document_id: int) -> bool:
        """Remove document from vector store
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.collection.delete(where={"document_id": document_id})
            logger.info(f"✓ Removed document {document_id} from Chroma index")
            return True
        except Exception as e:
            logger.error(f"Error removing document {document_id} from Chroma: {e}")
            return False
    
    def get_document_chunk_count(self, document_id: int) -> int:
        """Get number of indexed chunks for a document"""
        try:
            result = self.collection.get(where={"document_id": document_id})
            return len(result.get("ids", []))
        except Exception as e:
            logger.error(f"Error getting chunk count for document {document_id}: {e}")
            return 0
    
    def health_check(self) -> Dict:
        """Check RAG service health status"""
        try:
            # Test embedding model
            test_embedding = self.generate_embedding("test")
            embedding_ok = test_embedding is not None
            
            # Test ChromaDB
            collection_count = self.collection.count()
            chroma_ok = True
            
            return {
                "status": "healthy" if (embedding_ok and chroma_ok) else "degraded",
                "embedding_model": "ok" if embedding_ok else "error",
                "chroma_db": "ok" if chroma_ok else "error",
                "total_chunks": collection_count
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }

    def _sanitize_metadata(self, metadata: Dict) -> Dict:
        """Ensure metadata values meet Chroma requirements."""
        clean: Dict = {}
        for key, value in metadata.items():
            if value is None:
                continue
            if isinstance(value, list):
                cleaned_list = [str(v) for v in value if v is not None]
                if not cleaned_list:
                    continue
                clean[key] = ",".join(cleaned_list)
            else:
                clean[key] = value
        return clean


rag_service = RAGService()
