# 09. Technical Guide

## Setup environment
### Backend (FastAPI)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

## Database & migration
- Su dung cac script migration trong backend/
- Dam bao backup truoc khi migrate schema

## Add new agent/tool
- Them class agent trong app/services
- Dang ky trong orchestrator
- Them tool schema va action handler

## Testing & debugging
- pytest cho backend
- npm run build cho frontend
- Theo doi logs qua PM2 va API error traces

## Performance
- Cache retrieval ket qua RAG
- Tinh gon memory context
- Chon model theo task complexity
