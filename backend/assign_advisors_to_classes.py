"""
Assign advisors to class admins randomly for testing
"""

from app.database import SessionLocal
from app.models.academic import ClassAdmin
from app.models.lecturer import Lecturer
from app.models.user import User, Role
import random

db = SessionLocal()

# Get all advisors
advisor_role = db.query(Role).filter(Role.name == 'advisor').first()
if not advisor_role:
    print("No advisor role found!")
    db.close()
    exit(1)

advisor_users = db.query(User).filter(User.role_id == advisor_role.id).all()
advisor_ids = []
for user in advisor_users:
    # Advisors are also in Lecturer table
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == user.id).first()
    if lecturer:
        advisor_ids.append(lecturer.id)

if not advisor_ids:
    print("No advisors found!")
    db.close()
    exit(1)

print(f"Found {len(advisor_ids)} advisors: {advisor_ids}")

# Get all class admins without advisor
class_admins = db.query(ClassAdmin).filter(ClassAdmin.advisor_id == None).all()
print(f"Found {len(class_admins)} class admins without advisor")

# Assign random advisor to each class admin
assigned = 0
for class_admin in class_admins:
    class_admin.advisor_id = random.choice(advisor_ids)
    assigned += 1

db.commit()
print(f"\n✓ Assigned advisors to {assigned} class admins")

# Verify
class_admins_with_advisor = db.query(ClassAdmin).filter(ClassAdmin.advisor_id != None).count()
total_class_admins = db.query(ClassAdmin).count()
print(f"✓ Class admins with advisor: {class_admins_with_advisor}/{total_class_admins}")

db.close()
