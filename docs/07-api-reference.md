# 07. API Reference

## Authentication
- POST /auth/login
- POST /auth/refresh

## Student endpoints
- POST /students/ai-advisor/chat
- POST /students/ai-advisor/chat/stream
- GET /students/grades
- GET /students/schedule

## Advisor endpoints
- GET /advisors/students
- POST /advisors/advising-sessions

## Admin endpoints
- GET /admin/users
- GET /admin/agent-monitoring

## Sample schema
```json
{
  "message": "Toi nen dang ky mon gi ky sau?",
  "session_id": 381,
  "model_preference": "fast"
}
```
