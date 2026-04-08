from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    file_path = Column(String(500))
    file_type = Column(String(50))  # pdf, docx, xlsx, pptx
    file_size = Column(Integer)  # bytes
    category = Column(String(100))  # syllabus, textbook, regulation, form
    course_id = Column(Integer, ForeignKey("courses.id"))
    major_id = Column(Integer, ForeignKey("majors.id"))
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    is_public = Column(Boolean, default=True)
    vector_indexed = Column(Boolean, default=False)
    index_status = Column(String(20), default='pending')  # pending, processing, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    course = relationship("Course")
    major = relationship("Major")
    uploader = relationship("User")
    tags = relationship("DocumentTag", back_populates="document")

class DocumentTag(Base):
    __tablename__ = "document_tags"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    tag = Column(String(100), nullable=False)
    
    document = relationship("Document", back_populates="tags")
