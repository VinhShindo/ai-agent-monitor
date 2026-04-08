import os
import pandas as pd
import numpy as np

# Thiết lập Backend cho Keras 3 để tránh xung đột trước khi load các service
os.environ["KERAS_BACKEND"] = "tensorflow"

from services.gpa_service import GPAService
from services.risk_service import RiskService
from services.subject_risk_service import SubjectRiskService
from services.career_service import CareerService

# Import các hàm lấy dữ liệu từ database
from database.model_data import (
    get_career_scores_raw,
    prepare_risk_input,
    prepare_gpa_lstm_input,
    prepare_subject_risk_input
)

class AIIntegrationManager:
    def __init__(self):
        """Khởi tạo tập trung các Service AI"""
        print("\n" + "="*50)
        print(" [LOG] Đang khởi động hệ thống trí tuệ nhân tạo...")
        print("="*50)
        
        # Đường dẫn dữ liệu chuẩn hóa
        self.gpa_srv = GPAService(data_path='training_data/gpa_data/data.csv')
        self.risk_srv = RiskService(data_path='training_data/risk_data/risk_data_gpa10.csv')
        self.sub_risk_srv = SubjectRiskService(data_path='training_data/sub_risk_data/data_multi_students.csv')
        self.career_srv = CareerService(data_path='training_data/career_data/student_training_data.csv')
        
        print(" [OK] Tất cả các khối xử lý đã sẵn sàng.")

    # --- CÁC HÀM XỬ LÝ RIÊNG BIỆT ---

    def analyze_gpa(self, ma_sv: str):
        """Dự báo GPA kỳ tới"""
        gpa_in = prepare_gpa_lstm_input(ma_sv)
        if gpa_in:
            return round(float(self.gpa_srv.predict_gpa(gpa_in)), 2)
        return None

    def analyze_academic_risk(self, ma_sv: str):
        """Đánh giá rủi ro thôi học/cảnh báo học vụ"""
        risk_in = prepare_risk_input(ma_sv)
        return self.risk_srv.predict_risk(risk_in) if risk_in else None

    def analyze_subject_risks(self, ma_sv: str, semester: int = 7):
        """Phân tích rủi ro trượt môn cho các môn đang học"""
        results = []
        sub_risk_in = prepare_subject_risk_input(ma_sv, ky=semester)
        if sub_risk_in:
            for name, data in sub_risk_in.items():
                res_sub = self.sub_risk_srv.predict_subject_risk(data)
                results.append({
                    "subject_name": name,
                    "fail_prob": res_sub['fail_probability'],
                    "risk_level": res_sub['risk_level'],
                    "recommendation": res_sub['recommendation']
                })
        return results

    def analyze_career(self, ma_sv: str):
        """Tư vấn định hướng chuyên ngành"""
        career_in = get_career_scores_raw(ma_sv)
        return self.career_srv.predict_career(career_in) if career_in else None

    # --- HÀM TỔNG HỢP ---
    def run_full_ai_analysis(self, ma_sv: str):
        """Chạy toàn bộ quy trình phân tích"""
        return {
            "student_id": ma_sv,
            "gpa_forecast": self.analyze_gpa(ma_sv),
            "academic_risk": self.analyze_academic_risk(ma_sv),
            "subject_analysis": self.analyze_subject_risks(ma_sv),
            "career_advice": self.analyze_career(ma_sv)
        }

# --- KHU VỰC CHẠY THỬ (MAIN TEST) ---
if __name__ == "__main__":
    # 1. Khởi tạo manager
    manager = AIIntegrationManager()
    
    # 2. Mã sinh viên test
    TEST_SV = '1771020760'
    
    print(f"\n>>> BẮT ĐẦU TEST TỪNG MODUL CHO SV: {TEST_SV} <<<")
    
    # Test 1: Dự báo GPA
    print("\n[TEST 1] Dự báo GPA...")
    gpa_res = manager.analyze_gpa(TEST_SV)
    print(f" -> Kết quả: {gpa_res if gpa_res else 'Không có dữ liệu'}")

    # Test 2: Rủi ro học vụ
    print("\n[TEST 2] Rủi ro học vụ...")
    risk_res = manager.analyze_academic_risk(TEST_SV)
    if risk_res:
        print(f" -> Mức độ: {risk_res['risk_level']} ({risk_res['risk_probability']*100:.1f}%)")
    
    # Test 3: Tư vấn ngành
    print("\n[TEST 3] Tư vấn chuyên ngành...")
    career_res = manager.analyze_career(TEST_SV)
    if career_res:
        print(f" -> Chuyên ngành đề xuất: {career_res['recommended_major']}")
        print(f" -> Phân tích: {career_res['analysis'][:100]}...") # In 100 ký tự đầu

    # Test 4: Chạy tổng thể (Dùng cho API Dashboard)
    print("\n" + "="*50)
    print("[TEST 4] CHẠY TỔNG HỢP (FULL REPORT)")
    full_report = manager.run_full_ai_analysis(TEST_SV)
    print("Dữ liệu JSON tổng hợp sẵn sàng trả về cho Website.")
    print("="*50)