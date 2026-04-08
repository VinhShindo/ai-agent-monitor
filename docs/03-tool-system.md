# 03. Tool System

## Database tools
- query_student_grades
- query_student_schedule
- query_available_courses

## Calculation tools
- calculate_gpa_prediction
- analyze_grade_trend

## RAG tools
- rag_search_documents

## Input/Output example
```json
{
  "tool": "calculate_gpa_prediction",
  "input": { "student_id": 10293, "target_term": "2026-1" },
  "output": { "predicted_gpa": 2.67, "confidence": 0.81 }
}
```

## Use cases
- Dang ky mon theo nang luc
- Canh bao som nguy co hoc tap
- Truy van quy che hoc vu
