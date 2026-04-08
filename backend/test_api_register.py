import sys
import json
import logging

sys.path.append('/hdd3/speech_project/vietlv/datn/FullDATN/NCKH2026/backend')
from app.database import SessionLocal
from app.models.user import User
from app.models.academic import CourseSection
from app.services.auth import create_access_token
import requests

db = SessionLocal()
user = db.query(User).filter(User.email == 'lv.viet.vn@gmail.com').first()
token = create_access_token(data={'sub': str(user.id), 'role': user.role.name})

section = db.query(CourseSection).filter(CourseSection.code == 'INT1011-01').first()
section_id = section.id

headers = {'Authorization': f'Bearer {token}'}
res = requests.post('http://localhost:11620/api/v1/students/enrollments', json={'section_id': section_id}, headers=headers)
print("STATUS:", res.status_code)
print("RESPONSE:", res.text)
