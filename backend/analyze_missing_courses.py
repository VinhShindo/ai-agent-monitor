"""
Analyze courses that failed to parse
"""

import pandas as pd
import re
import os

def analyze_file(filepath):
    """Analyze one file"""
    filename = os.path.basename(filepath)
    
    df = pd.read_excel(filepath, header=None)
    course_row = df.iloc[3]
    
    total_courses = 0
    parsed_courses = 0
    failed_courses = []
    
    for col_idx in range(len(course_row)):
        course_val = course_row.iloc[col_idx]
        
        if pd.notna(course_val) and isinstance(course_val, str) and '-' in course_val:
            total_courses += 1
            
            # Try to parse course code
            match = re.match(r'([A-Z]+\d+)', str(course_val))
            if match:
                parsed_courses += 1
            else:
                failed_courses.append((col_idx, course_val))
    
    if failed_courses:
        print(f"\n{filename}:")
        print(f"  Total: {total_courses}, Parsed: {parsed_courses}, Failed: {len(failed_courses)}")
        print(f"  Failed courses:")
        for col, name in failed_courses[:10]:  # Show first 10
            print(f"    Col {col}: {name}")
    
    return total_courses, parsed_courses, len(failed_courses)

def main():
    """Main"""
    data_folder = r'C:\Users\vieth\Desktop\NCKH2026\data'
    files = [f for f in os.listdir(data_folder) if f.endswith('.xlsx')]
    
    total_all = 0
    parsed_all = 0
    failed_all = 0
    
    for filename in sorted(files):
        filepath = os.path.join(data_folder, filename)
        total, parsed, failed = analyze_file(filepath)
        total_all += total
        parsed_all += parsed
        failed_all += failed
    
    print(f"\n{'='*80}")
    print(f"SUMMARY:")
    print(f"  Total courses found: {total_all}")
    print(f"  Successfully parsed: {parsed_all}")
    print(f"  Failed to parse: {failed_all}")
    print(f"  Success rate: {parsed_all/total_all*100:.1f}%")
    print(f"{'='*80}")

if __name__ == '__main__':
    main()
