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

class SubjectRiskService:
    def __init__(self, data_path: str, model_dir: str = 'models'):
        self.data_path = data_path
        self.model_dir = model_dir
        self.model_path = os.path.join(self.model_dir, 'sub_risk_xgb_model.pkl')
        
        self.scaler = StandardScaler()
        self.model = None
        self.threshold = 0.4  # Ngưỡng dự báo trượt môn
        self.feature_names = None 
        self.numerical_cols = [
            'Attendance_Score', 'Midterm_Score_1', 'Midterm_Score_2', 
            'Weight_Midterm_Total', 'Weight_Final_Exam'
        ]
        
        if not os.path.exists(self.model_dir):
            os.makedirs(self.model_dir)

        # KIỂM TRA VÀ KHỞI TẠO TỰ ĐỘNG
        self._check_and_initialize()

    def _check_and_initialize(self):
        if os.path.exists(self.model_path):
            print(f"✅ Tìm thấy mô hình Sub-Risk. Đang tải từ {self.model_path}...")
            self._load_existing_model()
        else:
            print(f"⚠️ Không tìm thấy mô hình Sub-Risk. Đang huấn luyện từ {self.data_path}...")
            self._initialize_process()

    def _load_existing_model(self):
        """Tải mô hình, scaler và cấu trúc cột Encoding"""
        data_bundle = joblib.load(self.model_path)
        self.model = data_bundle['model']
        self.scaler = data_bundle['scaler']
        self.feature_names = data_bundle['feature_names']
        print(" [OK] Hệ thống dự báo trượt môn đã sẵn sàng.")

    def _initialize_process(self):
        if not os.path.exists(self.data_path):
            raise FileNotFoundError(f"Không tìm thấy dữ liệu tại {self.data_path}")
            
        print(f" [1/3] Đang nạp dữ liệu môn học...")
        df = pd.read_csv(self.data_path)
        
        print(" [2/3] Đang huấn luyện XGBoost (Subject Risk)...")
        self._train(df)
        
        print(" [3/3] Đang lưu mô hình...")
        self._save_model()
        print(" [OK] Huấn luyện hoàn tất.")

    def _train(self, df):
        # 1. Làm sạch dữ liệu
        df['Midterm_Score_2'] = df['Midterm_Score_2'].fillna(0.0)
        
        # 2. Tách Features
        drop_cols = ['StudentID', 'SubjectID', 'Subject_Credits', 'Fail_Label', 
                     'Weight_Attendance', 'Final_Exam_Score']
        X = df.drop(columns=[c for c in drop_cols if c in df.columns], errors='ignore')
        Y = df['Fail_Label']

        # 3. One-Hot Encoding
        X_encoded = pd.get_dummies(X, columns=['Subject_Category'], drop_first=True)
        self.feature_names = X_encoded.columns.tolist()

        # 4. Chuẩn hóa
        X_encoded[self.numerical_cols] = self.scaler.fit_transform(X_encoded[self.numerical_cols])

        # 5. Trọng số lớp
        ratio_neg = (Y == 0).sum()
        ratio_pos = (Y == 1).sum()
        class_weight = ratio_neg / ratio_pos if ratio_pos > 0 else 1.0

        # 6. Huấn luyện
        self.model = XGBClassifier(
            objective='binary:logistic',
            n_estimators=200,
            learning_rate=0.05,
            max_depth=4,
            scale_pos_weight=class_weight,
            random_state=42,
            eval_metric='logloss'
        )
        self.model.fit(X_encoded.values, Y)

    def _save_model(self):
        """Lưu toàn bộ package huấn luyện"""
        data_bundle = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names
        }
        joblib.dump(data_bundle, self.model_path)

    def predict_subject_risk(self, subject_data: dict):
        """Dự báo rủi ro trượt môn cho một môn học cụ thể"""
        df_new = pd.DataFrame([subject_data])
        df_new['Midterm_Score_2'] = df_new.get('Midterm_Score_2', 0.0)
        
        # Encoding & Alignment (CỰC KỲ QUAN TRỌNG: khớp cột với lúc train)
        df_encoded = pd.get_dummies(df_new, columns=['Subject_Category'], drop_first=True)
        df_encoded = df_encoded.reindex(columns=self.feature_names, fill_value=0)
        
        # Chuẩn hóa
        df_encoded[self.numerical_cols] = self.scaler.transform(df_encoded[self.numerical_cols])
        
        # Dự báo
        prob = self.model.predict_proba(df_encoded.values)[0, 1]
        is_risk = prob >= self.threshold
        
        return {
            "fail_probability": round(float(prob), 4),
            "risk_level": "CAO" if is_risk else "THẤP",
            "recommendation": self._get_recommendation(subject_data, prob)
        }

    def _get_recommendation(self, data, prob):
        if prob < self.threshold:
            return "✅ An toàn. Tiếp tục duy trì phong độ hiện tại."
        
        m1 = data.get('Midterm_Score_1', 0)
        m2 = data.get('Midterm_Score_2', 0)
        kthp_est = (m1 * 0.6 + m2 * 0.4) if m2 > 0 else m1
        
        reasons = []
        if kthp_est < 5.0: reasons.append(f"điểm thành phần thấp ({kthp_est:.1f})")
        if data.get('Attendance_Score', 10) < 7: reasons.append("chuyên cần kém")
        
        reason_str = " do " + " và ".join(reasons) if reasons else ""
        return f"🚨 CẢNH BÁO: Rủi ro trượt môn {prob*100:.1f}%{reason_str}. Cần tập trung ôn luyện thi cuối kỳ!"