from app.database import SessionLocal
from app.models.academic import ClassAdmin
from app.models.student import Student

db = SessionLocal()

class_13 = db.query(ClassAdmin).filter(ClassAdmin.id == 13).first()
if class_13:
    print(f'Class ID 13: {class_13.code}')
    print(f'Advisor ID: {class_13.advisor_id}')
    students = db.query(Student).filter(Student.class_admin_id == 13).count()
    print(f'Students: {students}')
else:
    print('Class 13 not found')
    
    # List all classes
    all_classes = db.query(ClassAdmin).all()
    print(f'\nAll classes ({len(all_classes)}):')
    for c in all_classes[:10]:
        student_count = db.query(Student).filter(Student.class_admin_id == c.id).count()
        print(f'  ID {c.id}: {c.code} - {student_count} students - Advisor: {c.advisor_id}')

db.close()
