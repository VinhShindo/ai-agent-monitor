from supabase import create_client, Client
import os

SUPABASE_URL = "https://fbscrpcnmjvmegogmmbr.supabase.co" 
SUPABASE_SERVICE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZic2NycGNubWp2bWVnb2dtbWJyIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2MjUzNDUyNywiZXhwIjoyMDc4MTEwNTI3fQ.IBWHGauR8Yc4XWvMtdaih8sbKZ4OCyfYpMNb3aMo6bI"

def get_db_connection() -> Client:
    """Khởi tạo và trả về đối tượng Supabase Client."""
    try:
        if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
             # Đây là kiểm tra cơ bản. Bạn sẽ cần điền key thực tế.
             raise ValueError("Supabase URL hoặc Key chưa được cung cấp.")
             
        # Sử dụng Service Key cho Backend để có quyền truy cập đầy đủ
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        return supabase
    except Exception as e:
        print(f"Lỗi khi kết nối đến Supabase: {e}")
        raise RuntimeError("Không thể kết nối đến cơ sở dữ liệu.") from e