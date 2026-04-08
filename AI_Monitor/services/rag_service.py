import faiss
import pickle
import os
from sentence_transformers import SentenceTransformer

class RAGAdvisorService:
    def __init__(self, model_name='all-MiniLM-L6-v2', db_path="database/rag"):
        # Load model embedding trực tiếp
        self.model = SentenceTransformer(model_name)
        self.index_path = os.path.join(db_path, "docs.index")
        self.doc_path = os.path.join(db_path, "docs.pkl")
        self.index = None
        self.documents = []
        
        # Tự động nạp DB nếu tồn tại
        self._load_db()

    def _load_db(self):
        if os.path.exists(self.index_path) and os.path.exists(self.doc_path):
            self.index = faiss.read_index(self.index_path)
            with open(self.doc_path, "rb") as f:
                self.documents = pickle.load(f)
            print("--- [RAG Service] Đã nạp dữ liệu quy chế thành công ---")
        else:
            print("--- [RAG Service] Cảnh báo: Không tìm thấy file dữ liệu tại database/rag/ ---")

    def get_relevant_context(self, query: str, k=3) -> str:
        """Tìm kiếm và trả về chuỗi văn bản liên quan"""
        if self.index is None:
            return "Dữ liệu quy chế hiện chưa khả dụng."
            
        # 1. Chuyển query thành vector
        query_vec = self.model.encode([query]).astype('float32')
        
        # 2. Search trong FAISS
        distances, indices = self.index.search(query_vec, k)
        
        # 3. Lấy text tương ứng
        relevant_chunks = [self.documents[i] for i in indices[0] if i != -1]
        
        return "\n---\n".join(relevant_chunks)