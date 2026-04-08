"""
Check lecturer details
"""

from app.database import SessionLocal
from app.models.lecturer import Lecturer
from app.models.user import User, Role

db = SessionLocal()

lecturers = db.query(Lecturer).all()
print(f'Total lecturers: {len(lecturers)}\n')

for lec in lecturers:
    user = db.query(User).filter(User.id == lec.user_id).first()
    if user:
        role = db.query(Role).filter(Role.id == user.role_id).first()
        print(f'ID {lec.id}: {user.email} | Role: {role.name if role else "NO ROLE"}')
    else:
        print(f'ID {lec.id}: NO USER ACCOUNT')

db.close()
