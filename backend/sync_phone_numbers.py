"""
Sync zalo_phone to phone field for display
"""

from app.database import SessionLocal
from app.models.user import User

db = SessionLocal()

users = db.query(User).all()

for user in users:
    if not user.phone:
        user.phone = user.zalo_phone or "0123456789"

db.commit()

print(f"✓ Updated phone numbers for {len(users)} users")

db.close()
