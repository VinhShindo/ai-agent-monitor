"""
Semantic Router - Intelligent agent routing using embeddings
Replaces keyword-based routing with semantic similarity matching
"""
import logging
from typing import Dict, List, Tuple, Optional
from enum import Enum
import numpy as np

logger = logging.getLogger(__name__)


class SemanticRouter:
    """
    Routes user queries to appropriate agents using semantic similarity
    More robust than keyword matching for complex/ambiguous queries
    """
    
    def __init__(self, agent_types: Enum):
        """
        Initialize router with agent types
        
        Args:
            agent_types: Enum of available agent types
        """
        self.agent_types = agent_types
        self.embeddings_cache: Dict[str, np.ndarray] = {}
        
        # Define comprehensive example queries for each agent type
        # These serve as "prototypes" for semantic matching
        self.agent_examples = {
            "rag": [
                "Tài liệu về lập trình Python ở đâu?",
                "Cho tôi xem giáo trình môn học này",
                "Đề cương môn học có gì?",
                "Upload file tài liệu lên hệ thống",
                "Quy chế học vụ năm 2025 là gì?",
                "Tìm kiếm tài liệu về thuật toán",
            ],
            "academic": [
                "Làm sao để đăng ký môn học?",
                "Môn này có tiên quyết gì không?",
                "Tín chỉ tối thiểu để tốt nghiệp là bao nhiêu?",
                "Chương trình đào tạo ngành CNTT như thế nào?",
                "Lộ trình học cho sinh viên năm 2 là gì?",
                "Môn học này thuộc học phần nào?",
            ],
            "analytics": [
                "GPA của tôi là bao nhiêu?",
                "Phân tích kết quả học tập của tôi",
                "Tôi có nguy cơ bị cảnh báo không?",
                "Điểm trung bình các môn của tôi",
                "Xếp loại học tập hiện tại",
                "So sánh điểm tôi với lớp",
            ],
            "schedule": [
                "Lịch học tuần này như thế nào?",
                "Thời khóa biểu của tôi",
                "Có bị trùng lịch không?",
                "Sắp xếp lịch học hợp lý",
                "Môn này học vào thứ mấy?",
                "Lịch thi cuối kỳ",
            ],
            "content": [
                "Thiết kế bài giảng về OOP",
                "Tạo slide cho môn Cấu trúc dữ liệu",
                "Hoạt động trên lớp để dạy thuật toán",
                "Ý tưởng cho bài thực hành",
                "Nội dung bài giảng tuần này",
            ],
            "assessment": [
                "Tạo đề thi cho môn Cơ sở dữ liệu",
                "Câu hỏi trắc nghiệm về Python",
                "Xây dựng rubric chấm điểm",
                "Đề kiểm tra giữa kỳ",
                "Câu hỏi tự luận về mạng máy tính",
            ],
            "class_insights": [
                "Phân tích hiệu quả lớp học",
                "Sinh viên nào cần hỗ trợ thêm?",
                "Đánh giá mức độ tham gia của lớp",
                "Phát hiện sinh viên có nguy cơ",
                "Tương tác trong lớp thế nào?",
            ],
            "general": [
                "Xin chào",
                "Bạn có thể giúp tôi không?",
                "Cảm ơn bạn",
                "Hẹn gặp lại",
                "Tôi cần hỗ trợ",
            ],
        }
        
        # Pre-compute embeddings for all examples (lazy load)
        self._embeddings_initialized = False
    
    def _initialize_embeddings(self):
        """Lazy initialization of embeddings (only when needed)"""
        if self._embeddings_initialized:
            return
        
        try:
            # Import here to avoid circular dependency
            from app.services.rag_service import rag_service
            
            logger.info("Initializing semantic router embeddings...")
            for agent_type, examples in self.agent_examples.items():
                # Compute average embedding for all examples of this agent
                embeddings = []
                for example in examples:
                    emb = rag_service.embedding_model.encode([example])[0]
                    embeddings.append(emb)
                
                # Store average embedding as prototype
                avg_embedding = np.mean(embeddings, axis=0)
                self.embeddings_cache[agent_type] = avg_embedding
            
            self._embeddings_initialized = True
            logger.info(f"Semantic router initialized with {len(self.embeddings_cache)} agent prototypes")
            
        except Exception as e:
            logger.error(f"Failed to initialize semantic router: {e}")
            self._embeddings_initialized = False
    
    def route(self, query: str, available_agents: List, threshold: float = 0.5) -> Tuple[Optional[Enum], float]:
        """
        Route query to most appropriate agent using semantic similarity
        
        Args:
            query: User query to route
            available_agents: List of available agent types (Enum values)
            threshold: Minimum similarity score to accept match (0-1)
            
        Returns:
            Tuple of (agent_type, confidence_score)
            Returns (None, 0.0) if no good match found
        """
        if not self._embeddings_initialized:
            self._initialize_embeddings()
        
        if not self._embeddings_initialized:
            logger.warning("Semantic router not initialized, falling back to None")
            return None, 0.0
        
        try:
            # Import here to avoid circular dependency
            from app.services.rag_service import rag_service
            
            # Encode query
            query_embedding = rag_service.embedding_model.encode([query])[0]
            
            # Compute cosine similarity with each agent prototype
            similarities = {}
            for agent_type, agent_embedding in self.embeddings_cache.items():
                # Check if this agent is available
                agent_enum_value = None
                for agent in available_agents:
                    if agent.value == agent_type:
                        agent_enum_value = agent
                        break
                
                if agent_enum_value is None:
                    continue  # Skip unavailable agents
                
                # Cosine similarity
                similarity = np.dot(query_embedding, agent_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(agent_embedding)
                )
                similarities[agent_enum_value] = similarity
            
            if not similarities:
                return None, 0.0
            
            # Get best match
            best_agent = max(similarities, key=similarities.get)
            best_score = similarities[best_agent]
            
            # Check threshold
            if best_score < threshold:
                logger.info(f"Best semantic match '{best_agent.value}' below threshold ({best_score:.3f} < {threshold})")
                return None, best_score
            
            logger.info(f"Semantic router: '{query[:50]}...' → {best_agent.value} (score: {best_score:.3f})")
            return best_agent, best_score
            
        except Exception as e:
            logger.error(f"Semantic routing failed: {e}")
            return None, 0.0
    
    def add_training_example(self, agent_type: str, example: str):
        """
        Add a new training example for an agent type
        This allows the router to learn from corrections
        
        Args:
            agent_type: Agent type as string (e.g., "rag", "academic")
            example: Example query that should route to this agent
        """
        if agent_type not in self.agent_examples:
            logger.warning(f"Unknown agent type: {agent_type}")
            return
        
        self.agent_examples[agent_type].append(example)
        logger.info(f"Added training example for {agent_type}: '{example[:50]}...'")
        
        # Invalidate cache to force re-initialization
        self._embeddings_initialized = False
    
    def get_top_k_matches(self, query: str, available_agents: List, k: int = 3) -> List[Tuple[Enum, float]]:
        """
        Get top K agent matches for a query (useful for showing alternatives)
        
        Args:
            query: User query
            available_agents: List of available agent types
            k: Number of top matches to return
            
        Returns:
            List of (agent_type, score) tuples, sorted by score descending
        """
        if not self._embeddings_initialized:
            self._initialize_embeddings()
        
        if not self._embeddings_initialized:
            return []
        
        try:
            from app.services.rag_service import rag_service
            
            query_embedding = rag_service.embedding_model.encode([query])[0]
            
            similarities = []
            for agent_type, agent_embedding in self.embeddings_cache.items():
                agent_enum_value = None
                for agent in available_agents:
                    if agent.value == agent_type:
                        agent_enum_value = agent
                        break
                
                if agent_enum_value is None:
                    continue
                
                similarity = np.dot(query_embedding, agent_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(agent_embedding)
                )
                similarities.append((agent_enum_value, similarity))
            
            # Sort by score descending and return top k
            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:k]
            
        except Exception as e:
            logger.error(f"Failed to get top K matches: {e}")
            return []


# Global instance
semantic_router = None

def get_semantic_router(agent_types: Enum = None):
    """Get or create global semantic router instance"""
    global semantic_router
    if semantic_router is None and agent_types is not None:
        semantic_router = SemanticRouter(agent_types)
    return semantic_router
