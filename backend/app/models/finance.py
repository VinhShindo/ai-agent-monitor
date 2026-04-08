from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class StudentFinanceSummary(Base):
    __tablename__ = "student_finance_summaries"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    term_id = Column(Integer, ForeignKey("terms.id"), nullable=False)
    
    tuition_fee = Column(Float, default=0)  # Học phí phải đóng
    discount = Column(Float, default=0)  # Miễn giảm
    paid_amount = Column(Float, default=0)  # Đã đóng
    debt_amount = Column(Float, default=0)  # Còn nợ
    payment_deadline = Column(DateTime)
    status = Column(String(20), default="pending")  # pending, partial, paid, overdue
    
    student = relationship("Student", back_populates="finance_summaries")
    term = relationship("Term", back_populates="finance_summaries")
    transactions = relationship("FinanceTransaction", back_populates="summary")

class FinanceTransaction(Base):
    __tablename__ = "finance_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    summary_id = Column(Integer, ForeignKey("student_finance_summaries.id"), nullable=False)
    amount = Column(Float, nullable=False)
    transaction_type = Column(String(20), nullable=False)  # payment, refund
    payment_method = Column(String(50))  # bank_transfer, cash, online
    reference_code = Column(String(100))
    note = Column(Text)
    transaction_date = Column(DateTime, default=datetime.utcnow)
    
    summary = relationship("StudentFinanceSummary", back_populates="transactions")
