from database.supabase_connection import get_db_connection
from supabase import Client
import datetime
from dateutil import parser
import math

supabase: Client = get_db_connection()

def format_datetime_string(dt_value):
    if isinstance(dt_value, datetime.datetime):
        return dt_value.strftime("%d/%m/%Y %H:%M")
    elif isinstance(dt_value, str):
        try:
            dt_object = parser.parse(dt_value)
            return dt_object.strftime("%d/%m/%Y %H:%M")
        except Exception:
            return dt_value
    return dt_value

def custom_round_up_down(score: float | None) -> int | None:
    if score is None:
        return None
    
    integer_part = math.floor(score)
    decimal_part = score - integer_part

    if 0.4 < decimal_part < 0.6:
        return integer_part
    elif decimal_part >= 0.6:
        return math.ceil(score)
    elif 0.0 < decimal_part <= 0.4:
        return integer_part
    else:
        return int(score)

def calculate_grade_gpa(diem_cc, diem_kt1, diem_kt2, diem_thi) -> tuple[float | None, float | None, float, str | None]:
    diem_kiem_tra = [d for d in [diem_kt1, diem_kt2] if d is not None]
    
    if diem_kiem_tra:
        dtb_kt = sum(diem_kiem_tra) / len(diem_kiem_tra)
    else:
        dtb_kt = None
        
    diem_hp = None
    diem_hp_cd = None
    
    HS_CC = 0.1
    HS_KT = 0.3
    HS_THI = 0.6

    if diem_thi is not None:
        dtb_kt_calc = dtb_kt if dtb_kt is not None else 0
        diem_cc_calc = diem_cc if diem_cc is not None else 0
        
        if (diem_cc is not None or dtb_kt is not None) and diem_thi is not None:
            diem_hp = (diem_cc_calc * HS_CC) + (dtb_kt_calc * HS_KT) + (diem_thi * HS_THI)
            diem_hp_cd = custom_round_up_down(diem_hp)

    diem_gpa = 0.0
    diem_chu = None
    
    if diem_hp_cd is not None:
        if diem_hp_cd >= 5.0:
            if diem_hp_cd >= 9.0: diem_gpa, diem_chu = 4.0, "A+"
            elif diem_hp_cd >= 8.5: diem_gpa, diem_chu = 3.75, "A"
            elif diem_hp_cd >= 8.0: diem_gpa, diem_chu = 3.5, "B+"
            elif diem_hp_cd >= 7.0: diem_gpa, diem_chu = 3.0, "B"
            elif diem_hp_cd >= 6.5: diem_gpa, diem_chu = 2.5, "C+"
            elif diem_hp_cd >= 5.5: diem_gpa, diem_chu = 2.0, "C"
            elif diem_hp_cd >= 5.0: diem_gpa, diem_chu = 1.5, "D+"
            else: diem_gpa, diem_chu = 0.0, "F"
        else:
            diem_gpa, diem_chu = 0.0, "F"
    
    return diem_hp, diem_gpa, diem_chu

def get_student_full_data(ma_sv: str) -> dict | None:
    try:
        student_info = supabase.table('sinh_vien').select('*').eq('ma_sv', ma_sv).execute()
        if not student_info.data:
            return None

        grades_data = (
            supabase.table('diem')
            .select('*, hoc_phan!inner(ten_hp, so_tc)') 
            .eq('sv_ma_sv', ma_sv)
            .order('ky', desc=False)
            .execute()
        )
        
        debt_courses = supabase.table('no_hoc_phan').select('*, hoc_phan!inner(ten_hp)').eq('sv_ma_sv', ma_sv).execute()

        schedule_data = supabase.table('lich_hoc').select('*, hoc_phan!inner(ten_hp)').eq('sv_ma_sv', ma_sv).execute()
        
        exam_data = supabase.table('lich_thi').select('*, hoc_phan!inner(ten_hp)').eq('sv_ma_sv', ma_sv).execute()

        full_data = {
            "info": student_info.data[0],
            "grades_detail": grades_data.data,
            "debt_courses": debt_courses.data,
            "schedule": schedule_data.data,
            "exams": exam_data.data
        }

        return full_data

    except Exception as e:
        print(f"Lỗi truy vấn dữ liệu sinh viên {ma_sv}: {e}")
        return None

def get_dashboard_summary(ma_sv: str) -> dict | None:
    full_data = get_student_full_data(ma_sv)
    if not full_data:
        return None

    grades_by_ky = {}
    total_gpa_weighted = 0.0
    total_credits = 0
    total_gpa_10_weighted = 0.0
    ky_truoc = 1
    for grade in full_data['grades_detail']:
        ky = grade['ky']
        # print(f"Kỳ: {ky}")
        if ky not in grades_by_ky:
            grades_by_ky[ky] = {
                'nam_hoc': grade['nam_hoc'],
                'mon_hoc': [],
                'tong_tc': 0,
                'tong_diem_gpa_4': 0.0, 
                'tong_diem_gpa_10': 0.0
            }
        if ky_truoc != ky:
            # print(f"Bắt đầu tính GPA thang 4 toàn kỳ {ky_truoc}: ")
            grades_by_ky[ky_truoc]['tong_diem_gpa_4'] = grades_by_ky[ky_truoc]['tong_diem_gpa_10'] * 0.4 
            # print(f"GPA thang 4 kỳ {ky_truoc} là: {grades_by_ky[ky_truoc]['tong_diem_gpa_4']}")
            ky_truoc = ky 

        # print(f"Môn học: {grade['hoc_phan']['ten_hp']}")
        diem_hp = {
            'diem_cc': grade.get('diem_cc'), 
            'diem_kt1': grade.get('diem_kt1'), 
            'diem_kt2': grade.get('diem_kt2'), 
            'diem_thi': grade.get('diem_thi')
        }
        # print(f"Điểm: {diem_hp}")
        so_tc = grade['hoc_phan']['so_tc']

        diem_tb_mon, diem_gpa_4, diem_chu = calculate_grade_gpa(
            diem_hp['diem_cc'], diem_hp['diem_kt1'], diem_hp['diem_kt2'], diem_hp['diem_thi']
        )
        # print(f"Số tín chỉ: {so_tc}. Điểm TB môn: {diem_tb_mon}. Điểm GPA: {diem_gpa_4}. Điểm GPA chữ: {diem_chu}")
        
        if so_tc > 0 and diem_tb_mon is not None and diem_gpa_4 > 0.0:
            grades_by_ky[ky]['tong_tc'] += so_tc
            grades_by_ky[ky]['tong_diem_gpa_10'] += (diem_tb_mon * so_tc)
            
            total_credits += so_tc
            total_gpa_weighted += (diem_gpa_4 * so_tc)
            total_gpa_10_weighted += (diem_tb_mon * so_tc)

        diem_cc_display = str(diem_hp['diem_cc']) if diem_hp['diem_cc'] is not None else None
        diem_kt1_display = str(diem_hp['diem_kt1']) if diem_hp['diem_kt1'] is not None else None
        diem_kt2_display = str(diem_hp['diem_kt2']) if diem_hp['diem_kt2'] is not None else None
        diem_thi_display = str(diem_hp['diem_thi']) if diem_hp['diem_thi'] is not None else None

        diem_tb_mon_cd = custom_round_up_down(diem_tb_mon)
        diem_tb_mon_display = f"{diem_tb_mon_cd:.1f}" if diem_tb_mon_cd is not None else None
        
        grades_by_ky[ky]['mon_hoc'].append({
            'ten_hp': grade['hoc_phan']['ten_hp'],
            'ma_hp': grade['hp_ma_hp'],
            'so_tc': so_tc,
            'so_tiet_vang': grade['so_tiet_vang'],
            'diem_cc': diem_cc_display,
            'diem_kt1': diem_kt1_display,
            'diem_kt2': diem_kt2_display,
            'diem_thi': diem_thi_display,
            'diem_tb_mon': diem_tb_mon_display, 
            'diem_gpa_4': diem_gpa_4,
            'diem_chu': diem_chu,
            'trang_thai': 'Nợ' if diem_gpa_4 == 0.0 and so_tc > 0 and diem_tb_mon is not None else ('Chưa hoàn thành' if diem_tb_mon is None else 'Đạt')
        })


    gpa_history = []
    for ky, data in grades_by_ky.items():
        gpa_ky_4 = 0.0
        gpa_ky_10 = 0.0
        
        if data['tong_tc'] > 0:
            gpa_ky_4 = data['tong_diem_gpa_4'] / data['tong_tc']
            if data['tong_diem_gpa_10'] > 0:
                   gpa_ky_10 = data['tong_diem_gpa_10'] / data['tong_tc']
            else:
                   gpa_ky_10 = round(gpa_ky_4 * 2.5, 2)

        gpa_history.append({
            'ky': ky,
            'nam_hoc': data['nam_hoc'],
            'gpa_ky_4': round(gpa_ky_4, 2),
            'gpa_ky_10': round(gpa_ky_10, 2),
            'mon_hoc': data['mon_hoc']
        })
    
    if total_credits > 0:
        current_gpa_4 = total_gpa_weighted / total_credits
        current_gpa_10 = total_gpa_10_weighted / total_credits if total_gpa_10_weighted > 0 else round(current_gpa_4 * 2.5, 1)
    else:
        current_gpa_4 = 0.0
        current_gpa_10 = 0.0
    
    debt_courses = full_data['debt_courses']
    
    high_absent_courses = [
        m for data in grades_by_ky.values() for m in data['mon_hoc'] 
        if m.get('so_tiet_vang', 0) > 3
    ]

    lich_hoc_data = [{
        'ten_hp': l['hoc_phan']['ten_hp'],
        'thoi_gian': format_datetime_string(l['thoi_gian_bat_dau']),
        'gv_day': l['gv_day'],
        'phong_hoc': l.get('phong_hoc', 'N/A') 
    } for l in full_data['schedule']]

    lich_thi_data = [{
        'ten_hp': l['hoc_phan']['ten_hp'],
        'thoi_gian': format_datetime_string(l['thoi_gian_thi']),
        'so_phut': l['so_phut'],
        'hinh_thuc_thi': l.get('hinh_thuc_thi', 'N/A'),
        'phong_thi': l.get('phong_thi', 'N/A')
    } for l in full_data['exams']]

    return {
        "student_info": full_data['info'],
        "current_gpa_4": f"{current_gpa_4:.1f}",
        "current_gpa_10": f"{current_gpa_10:.1f}",
        "total_credits": total_credits,
        "debt_count": len(debt_courses),
        "debt_list": [{"ten_hp": d['hoc_phan']['ten_hp']} for d in debt_courses],
        "high_absent_courses": high_absent_courses,
        "gpa_history": gpa_history,
        "lich_hoc_data": lich_hoc_data, 
        "lich_thi_data": lich_thi_data
    }