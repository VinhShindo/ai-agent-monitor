from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class FinanceSummaryResponse(BaseModel):
    term: str
    tuition_fee: float
    discount: float
    paid_amount: float
    debt_amount: float
    payment_deadline: Optional[datetime]
    status: str
    
    class Config:
        from_attributes = True

class TransactionResponse(BaseModel):
    id: int
    amount: float
    transaction_type: str
    payment_method: Optional[str]
    reference_code: Optional[str]
    note: Optional[str]
    transaction_date: datetime
    
    class Config:
        from_attributes = True

class FinanceHistoryResponse(BaseModel):
    summaries: List[FinanceSummaryResponse]
    transactions: List[TransactionResponse]

class StaffFinanceSummary(BaseModel):
    term: str
    total_tuition: float
    total_paid: float
    total_debt: float
    student_count: int
    paid_count: int
    partial_count: int
    unpaid_count: int
