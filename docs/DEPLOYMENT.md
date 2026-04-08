# Deployment Guide - Docs

## Cach 1: Tich hop trong frontend hien tai (duoc ap dung)
- Route docs: `/docs`
- Page file: `frontend/src/pages/DocumentationPage.tsx`

### Build
```bash
cd frontend
npm install
npm run build
```

### Run
- Deploy frontend build output theo quy trinh hien tai cua du an.

## Cach 2: Tach docs site (tuong lai)
- Co the su dung Docusaurus/VitePress/MkDocs Material
- Dong bo noi dung markdown tu thu muc `docs/`

## Khuyen nghi
- Duy tri markdown trong `docs/` nhu single source of truth.
- Neu can, tao script convert markdown sang docs page dynamic.
