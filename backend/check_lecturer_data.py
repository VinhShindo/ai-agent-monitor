from app.database import SessionLocal
from app.models.lecturer import Lecturer
from app.models.academic import CourseSection, Course, Term, ClassAdmin
from app.models.user import User

db = SessionLocal()

# Get the default lecturer
lecturer_user = db.query(User).filter(User.email == 'gv.default@test.dnu.edu.vn').first()
if lecturer_user:
    print(f'Lecturer User ID: {lecturer_user.id}')
    print(f'Lecturer Name: {lecturer_user.full_name}')
    
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == lecturer_user.id).first()
    if lecturer:
        print(f'Lecturer ID: {lecturer.id}')
        
        # Check sections assigned to this lecturer
        sections = db.query(CourseSection).filter(CourseSection.lecturer_id == lecturer.id).all()
        print(f'\nTotal sections assigned: {len(sections)}')
        
        # Check current term sections
        current_term = db.query(Term).filter(Term.is_current == True).first()
        if current_term:
            print(f'Current term: {current_term.name}')
            current_sections = db.query(CourseSection).filter(
                CourseSection.lecturer_id == lecturer.id,
                CourseSection.term_id == current_term.id
            ).all()
            print(f'Current term sections: {len(current_sections)}')
            
            if current_sections:
                print('\nFirst 5 current sections:')
                for s in current_sections[:5]:
                    course = db.query(Course).filter(Course.id == s.course_id).first()
                    course_code = course.code if course else 'N/A'
                    print(f'  - Course: {course_code} | Code: {s.code} | Students: {s.current_students}/{s.max_students}')
        else:
            print('No current term set!')
        
        # Check classes
        classes = db.query(ClassAdmin).all()
        print(f'\nTotal classes: {len(classes)}')
        if classes:
            print('First 5 classes:')
            for c in classes[:5]:
                print(f'  - {c.code} | Advisor ID: {c.advisor_id}')
    else:
        print('No lecturer record found!')
else:
    print('Lecturer user not found!')

db.close()
