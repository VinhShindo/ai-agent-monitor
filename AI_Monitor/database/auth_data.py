from database.supabase_connection import get_db_connection
from supabase import Client

supabase: Client = get_db_connection()

def verify_student_login(ma_sv: str, password: str) -> dict | None:
    """
    Xác thực sinh viên bằng ma_sv và mật khẩu.
    """
    try:
        response = (
            supabase.table('sinh_vien')
            .select('ma_sv, ten, mat_khau')
            .eq('ma_sv', ma_sv)
            .execute()
        )
        if not response.data:
            return None

        student = response.data[0]
        password_db = student.get('mat_khau')

        if password_db == password:
            return {"ma_sv": student['ma_sv'], "ten": student['ten']}
        else:
            return None

    except Exception as e:
        print(f"Lỗi xác thực: {e}")
        return None 