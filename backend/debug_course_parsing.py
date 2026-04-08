"""
Debug script để kiểm tra việc parse môn học từ Excel
"""

import pandas as pd
import re
import os

def debug_file(filepath):
    """Debug một file Excel"""
    filename = os.path.basename(filepath)
    print(f"\n{'='*80}")
    print(f"FILE: {filename}")
    print(f"{'='*80}")
    
    # Đọc file
    df = pd.read_excel(filepath, header=None)
    print(f"Shape: {df.shape}")
    
    # Parse course row
    semester_row = df.iloc[2]
    course_row = df.iloc[3]
    credit_row = df.iloc[4]
    
    # Tìm các cột có môn học
    courses_found = []
    for col_idx in range(len(course_row)):
        course_val = course_row.iloc[col_idx]
        semester_val = semester_row.iloc[col_idx]
        credit_val = credit_row.iloc[col_idx]
        
        if pd.notna(course_val) and isinstance(course_val, str) and '-' in course_val:
            # Parse course code
            match = re.match(r'([A-Z]+\d+)', str(course_val))
            course_code = match.group(1) if match else None
            
            courses_found.append({
                'col': col_idx,
                'semester': semester_val if pd.notna(semester_val) else 'N/A',
                'course_code': course_code,
                'course_name': course_val,
                'credits': credit_val if pd.notna(credit_val) else 'N/A'
            })
    
    print(f"\nFound {len(courses_found)} courses:\n")
    for i, course in enumerate(courses_found, 1):
        sem = str(course['semester']) if course['semester'] != 'N/A' else 'N/A'
        code = course['course_code'] if course['course_code'] else 'NONE'
        print(f"{i:2}. Col {course['col']:3} | Sem {sem:4} | {code:10} | {course['credits']} TC")
    
    # Kiểm tra số lượng grade records
    df_data = pd.read_excel(filepath, header=5)
    student_count = 0
    for idx, row in df_data.iterrows():
        student_code = str(row.get('Mã SV', '')).strip()
        if student_code and student_code != 'nan':
            student_count += 1
    
    print(f"\nNumber of students: {student_count}")
    print(f"Expected grade records: {student_count * len(courses_found)}")
    
    return len(courses_found)

def main():
    """Main function"""
    data_folder = r'C:\Users\vieth\Desktop\NCKH2026\data'
    
    files = [
        'KHMT. K19.xlsx',
        'CNTT. K18.xlsx',
        'CNTT. K19.xlsx',
        'CNTT 17-01.xlsx'
    ]
    
    total_courses = 0
    for filename in files:
        filepath = os.path.join(data_folder, filename)
        if os.path.exists(filepath):
            count = debug_file(filepath)
            total_courses += count
    
    print(f"\n{'='*80}")
    print(f"TOTAL COURSES ACROSS FILES: {total_courses}")
    print(f"{'='*80}")

if __name__ == '__main__':
    main()
