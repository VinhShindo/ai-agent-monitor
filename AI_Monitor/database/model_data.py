import pandas as pd
from database.supabase_connection import get_db_connection

# Khởi tạo kết nối dùng chung trong file
supabase = get_db_connection()

# --- NHÓM 1: CÁC HÀM TRUY VẤN DỮ LIỆU THÔ (REPOSITORY) ---

def get_career_scores_raw(ma_sv: str, limit_ky=6):
    """Lấy điểm thi các môn học trong 6 học kỳ đầu"""
    res = supabase.table("diem").select("hp_ma_hp, diem_thi") \
        .eq("sv_ma_sv", ma_sv).lte("ky", limit_ky).execute()
    return {item['hp_ma_hp']: item['diem_thi'] for item in res.data} if res.data else {}

def get_student_profile_raw(ma_sv: str):
    """Lấy thông tin hồ sơ sinh viên (GPA, số tín chỉ nợ...)"""
    res = supabase.table("sinh_vien").select("*").eq("ma_sv", ma_sv).single().execute()
    return res.data

def get_recent_scores_raw(ma_sv: str, limit=5):
    """Lấy điểm các môn thi gần nhất để tính biến động phong độ (Delta GPA)"""
    res = supabase.table("diem").select("diem_thi") \
        .eq("sv_ma_sv", ma_sv).order("ky", desc=True).limit(limit).execute()
    return [d['diem_thi'] for d in res.data] if res.data else []

def get_gpa_history_raw(ma_sv: str):
    """Lấy dữ liệu điểm thi và kỳ học để tính chuỗi thời gian cho LSTM"""
    res = supabase.table("diem").select("diem_thi, ky").eq("sv_ma_sv", ma_sv).execute()
    return res.data

def get_current_term_subjects_raw(ma_sv: str, current_ky: int):
    """Lấy điểm thành phần của các môn học đang học trong kỳ hiện tại"""
    res = supabase.table("diem").select("*, hoc_phan(ten_hp)") \
        .eq("sv_ma_sv", ma_sv).eq("ky", current_ky).execute()
    return res.data


# --- NHÓM 2: CÁC HÀM BIẾN ĐỔI DỮ LIỆU CHO AI (CONVERTERS) ---

def prepare_risk_input(ma_sv: str):
    """Tổng hợp và biến đổi dữ liệu cho model XGBoost Risk"""
    profile = get_student_profile_raw(ma_sv)
    recent = get_recent_scores_raw(ma_sv)
    
    if not profile: return None

    gpa_10 = profile['gpa_tich_luy'] * 2.5
    avg_recent = sum(recent) / len(recent) if recent else gpa_10
    
    return {
        'GPA_Accum': round(gpa_10, 2),
        'Core_Fail_Rate': profile['tong_tc_no'] / (profile['tong_tc_tich_luy'] + profile['tong_tc_no']) 
                          if (profile['tong_tc_tich_luy'] + profile['tong_tc_no']) > 0 else 0,
        'Delta_GPA': round(avg_recent - gpa_10, 2),
        'Attendance_Rate': 0.95, 
        'Taught_Credits_K5': 18
    }

def prepare_gpa_lstm_input(ma_sv: str):
    """Tổng hợp và biến đổi dữ liệu chuỗi cho model LSTM GPA"""
    raw_data = get_gpa_history_raw(ma_sv)
    if not raw_data: return {}
    
    df = pd.DataFrame(raw_data)
    gpa_by_ky = df.groupby('ky')['diem_thi'].mean().to_dict()
    
    return {
        'GPA_K1': gpa_by_ky.get(1, 0),
        'GPA_K2': gpa_by_ky.get(2, 0),
        'GPA_K3': gpa_by_ky.get(3, 0),
        'GPA_K4': gpa_by_ky.get(4, 0),
        'Credit_K5': 18,
        'Core_Ratio_K5': 0.8,
        'Attendance_Avg_K1_K4': 0.9,
        'Core_Subj_Failed_Count': 0
    }

def prepare_subject_risk_input(ma_sv: str, ky=7):
    """Biến đổi dữ liệu điểm thành phần cho model Subject Risk"""
    raw_subjects = get_current_term_subjects_raw(ma_sv, ky)
    subjects_input = {}
    for d in raw_subjects:
        subjects_input[d['hoc_phan']['ten_hp']] = {
            'Attendance_Score': d['diem_cc'],
            'Midterm_Score_1': d['diem_kt1'],
            'Midterm_Score_2': d['diem_kt2'] if d['diem_kt2'] else 0.0,
            'Weight_Midterm_Total': 0.4,
            'Weight_Final_Exam': 0.6,
            'Subject_Category': 'Chuyen_Nganh' if "FIT" in (d.get('hp_ma_hp') or "") else 'Dai_Cuong'
        }
    return subjects_input