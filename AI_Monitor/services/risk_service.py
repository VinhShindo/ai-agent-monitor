import os
import pandas as pd
import numpy as np
import warnings
import joblib

# --- THIẾT LẬP MÔI TRƯỜNG ---
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
warnings.filterwarnings('ignore')

from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

class RiskService:
    def __init__(self, data_path: str, model_dir: str = 'models'):
        """
        Khởi tạo Risk Service với cơ chế Tự động nạp hoặc Huấn luyện lại.
        """
        self.data_path = data_path
        self.model_dir = model_dir
        self.model_path = os.path.join(self.model_dir, 'risk_xgb_model.pkl')
        
        self.scaler = StandardScaler()
        self.model = None
        self.threshold = 0.6  # Ngưỡng cảnh báo rủi ro
        self.feature_names = []  # Danh sách cột chuẩn từ file CSV
        
        if not os.path.exists(self.model_dir):
            os.makedirs(self.model_dir)

        # KIỂM TRA VÀ KHỞI TẠO
        self._check_and_initialize()

    def _check_and_initialize(self):
        if os.path.exists(self.model_path):
            print(f"✅ Tìm thấy mô hình Risk. Đang tải từ {self.model_path}...")
            self._load_existing_model()
        else:
            print(f"⚠️ Không tìm thấy mô hình Risk. Bắt đầu huấn luyện từ {self.data_path}...")
            self._initialize_process()

    def _load_existing_model(self):
        """Tải mô hình và các thông số đi kèm"""
        data_bundle = joblib.load(self.model_path)
        self.model = data_bundle['model']
        self.scaler = data_bundle['scaler']
        self.feature_names = data_bundle['feature_names']
        print(" [OK] Hệ thống dự báo rủi ro học vụ đã sẵn sàng.")

    def _initialize_process(self):
        if not os.path.exists(self.data_path):
            raise FileNotFoundError(f"Không tìm thấy file dữ liệu tại {self.data_path}")
            
        print(f" [1/3] Đang nạp dữ liệu rủi ro...")
        df = pd.read_csv(self.data_path)
        df.columns = df.columns.str.strip()
        
        print(" [2/3] Đang huấn luyện mô hình XGBoost...")
        self._train(df)
        
        print(" [3/3] Đang lưu mô hình xuống đĩa cứng...")
        self._save_model()
        print(" [OK] Huấn luyện hoàn tất.")

    def _train(self, df):
        # 1. Tách Features và Label
        if 'StudentID' in df.columns and 'Risk_Label' in df.columns:
            X = df.drop(['StudentID', 'Risk_Label'], axis=1)
            Y = df['Risk_Label']
        else:
            raise ValueError("Dữ liệu thiếu cột 'StudentID' hoặc 'Risk_Label'.")

        self.feature_names = X.columns.tolist()

        # 2. Xử lý mất cân bằng
        ratio_neg = (Y == 0).sum()
        ratio_pos = (Y == 1).sum()
        class_weight = ratio_neg / ratio_pos if ratio_pos > 0 else 1.0

        # 3. Chuẩn hóa
        X_scaled = self.scaler.fit_transform(X)

        # 4. Huấn luyện
        self.model = XGBClassifier(
            objective='binary:logistic',
            use_label_encoder=False,
            eval_metric='logloss',
            n_estimators=150,
            learning_rate=0.05,
            max_depth=4,
            scale_pos_weight=class_weight,
            random_state=42
        )
        self.model.fit(X_scaled, Y)

    def _save_model(self):
        """Đóng gói tất cả thành phần vào một file duy nhất"""
        data_bundle = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names
        }
        joblib.dump(data_bundle, self.model_path)

    def predict_risk(self, student_data: dict):
        """Dự báo rủi ro cho 1 sinh viên"""
        df_new = pd.DataFrame([student_data])
        df_new.columns = df_new.columns.str.strip()

        # Căn chỉnh cột theo thứ tự lúc train
        try:
            df_new = df_new[self.feature_names]
        except KeyError as e:
            raise ValueError(f"Dữ liệu dự báo thiếu cột: {e}. Yêu cầu: {self.feature_names}")

        # Chuẩn hóa và dự đoán
        X_new_scaled = self.scaler.transform(df_new)
        X_array = np.ascontiguousarray(X_new_scaled)
        prob = self.model.predict_proba(X_array)[0, 1]
        
        is_risk = prob >= self.threshold
        return {
            "risk_probability": round(float(prob), 4),
            "risk_level": "CAO" if is_risk else "THẤP",
            "is_alert": is_risk,
            "recommendation": self._get_recommendation(student_data, prob)
        }

    def _get_recommendation(self, data, prob):
        if prob < self.threshold:
            return "✅ Tiếp tục giám sát. Sinh viên đang duy trì phong độ tốt."
        
        reasons = []
        if data.get('GPA_Accum', 10) < 6.0: reasons.append("GPA tích lũy thấp")
        if data.get('Core_Fail_Rate', 0) > 0.15: reasons.append("tỷ lệ trượt môn chuyên ngành cao")
        if data.get('Delta_GPA', 0) < -0.5: reasons.append("điểm số sụt giảm mạnh")
            
        reason_str = " do " + " và ".join(reasons) if reasons else ""
        return f"🚀 CAN THIỆP SỚM! Cảnh báo rủi ro {prob*100:.1f}%{reason_str}. Cần lập kế hoạch học tập bù đắp ngay."