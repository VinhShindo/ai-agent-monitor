import os
import pandas as pd
import numpy as np
import warnings
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

# --- THIẾT LẬP MÔI TRƯỜNG ---
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
warnings.filterwarnings('ignore')

class CareerService:
    def __init__(self, data_path: str, model_dir: str = 'models'):
        """
        Khởi tạo Career Service với cơ chế tự động nạp hoặc huấn luyện lại.
        """
        self.data_path = data_path
        self.model_dir = model_dir
        self.model_path = os.path.join(self.model_dir, 'career_rf_model.pkl')
        
        self.scaler = StandardScaler()
        self.model = None
        
        # 1. PHÂN LOẠI ĐẶC TRƯNG
        self.feature_map = {
            'X1_KHOA_HOC_MAY_TINH': ['FIT4011', 'FIT3001', 'FIT3002', 'FIT3003', 'FIT3004'], 
            'X2_PHAT_TRIEN_PHAN_MEM': ['FIT4015', 'FIT4016', 'FIT4007', 'FIT4003', 'FIT4014'],
            'X3_HE_THONG_NHUNG_IOT': ['FIT4013', 'FIT4002', 'FIT4006', 'FIT4012', 'FIT4018'],
            'X4_HE_THONG_THONG_TIN': ['FIT4005', 'FIT4008', 'FIT4009']
        }

        self.label_to_key = {
            'Khoa học Máy tính': 'X1_KHOA_HOC_MAY_TINH',
            'Phát triển Phần mềm': 'X2_PHAT_TRIEN_PHAN_MEM',
            'Hệ thống Nhúng & IoT': 'X3_HE_THONG_NHUNG_IOT',
            'Hệ thống Thông tin': 'X4_HE_THONG_THONG_TIN'
        }

        # 2. TRỌNG SỐ ƯU TIÊN
        self.weight_map = {
            'FIT4013': 5.0, 'FIT4002': 4.0, 'FIT4006': 4.0, # Nhóm IoT/Hệ thống
            'FIT4018': 3.0, 'FIT4011': 2.5,                 # Python & AI
            'FIT4005': 2.0, 'FIT4008': 2.0                  # Dữ liệu
        }
        
        if not os.path.exists(self.model_dir):
            os.makedirs(self.model_dir)

        # KIỂM TRA VÀ KHỞI TẠO TỰ ĐỘNG
        self._check_and_initialize()

    def _check_and_initialize(self):
        if os.path.exists(self.model_path):
            print(f"✅ Tìm thấy mô hình Career. Đang tải từ {self.model_path}...")
            self._load_existing_model()
        else:
            print(f"⚠️ Không tìm thấy mô hình Career. Bắt đầu huấn luyện từ {self.data_path}...")
            self._initialize_process()

    def _load_existing_model(self):
        """Tải mô hình và bộ chuẩn hóa đã lưu"""
        data_bundle = joblib.load(self.model_path)
        self.model = data_bundle['model']
        self.scaler = data_bundle['scaler']
        print(" [OK] Hệ thống tư vấn chuyên ngành đã sẵn sàng (Load từ file).")

    def _initialize_process(self):
        if not os.path.exists(self.data_path):
            raise FileNotFoundError(f"Không tìm thấy file: {self.data_path}")
        
        df = pd.read_csv(self.data_path)
        df.columns = df.columns.str.strip() 
        
        print(" [1/3] Đang xử lý đặc trưng chuyên sâu...")
        df_processed = self._create_features(df)
        
        print(" [2/3] Đang huấn luyện Random Forest (500 cây)...")
        self._train(df_processed)
        
        print(" [3/3] Đang lưu mô hình xuống đĩa cứng...")
        self._save_model()
        print(" [OK] Huấn luyện hoàn tất.")

    def _create_features(self, df):
        df_processed = pd.DataFrame(index=df.index)
        if 'CHUYEN_NGANH' in df.columns:
            df_processed['CHUYEN_NGANH'] = df['CHUYEN_NGANH'].str.strip()

        for feature_name, subject_list in self.feature_map.items():
            existing_cols = [col for col in subject_list if col in df.columns]
            
            def calculate_weighted_avg(row):
                valid_scores = []
                valid_weights = []
                for col in existing_cols:
                    val = pd.to_numeric(row[col], errors='coerce')
                    if not pd.isna(val) and val > 0:
                        valid_scores.append(val)
                        valid_weights.append(self.weight_map.get(col, 1.0))
                return np.average(valid_scores, weights=valid_weights) if valid_scores else 0

            df_processed[feature_name] = df.apply(calculate_weighted_avg, axis=1)
            df_processed[f'STD_{feature_name}'] = df[existing_cols].replace(0, np.nan).std(axis=1).fillna(0)
            
        return df_processed

    def _train(self, df):
        feature_cols = list(self.feature_map.keys()) + [f'STD_{k}' for k in self.feature_map.keys()]
        df_clean = df.dropna(subset=['CHUYEN_NGANH'])
        
        X = df_clean[feature_cols]
        Y = df_clean['CHUYEN_NGANH']

        X_scaled = self.scaler.fit_transform(X)
        self.model = RandomForestClassifier(
            n_estimators=500, 
            max_depth=20, 
            class_weight='balanced', 
            random_state=42
        )
        self.model.fit(X_scaled, Y)

    def _save_model(self):
        """Đóng gói mô hình và scaler"""
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler
        }, self.model_path)

    def predict_career(self, student_scores_dict: dict):
        df_input = pd.DataFrame([student_scores_dict])
        all_subs = [s for sublist in self.feature_map.values() for s in sublist]
        for s in set(all_subs):
            if s not in df_input.columns: df_input[s] = 0

        df_feat = self._create_features(df_input)
        feature_cols = list(self.feature_map.keys()) + [f'STD_{k}' for k in self.feature_map.keys()]
        X_scaled = self.scaler.transform(df_feat[feature_cols])
        
        y_proba = self.model.predict_proba(X_scaled)[0]
        classes = self.model.classes_
        
        sorted_indices = np.argsort(y_proba)[::-1]
        results = [(classes[i], y_proba[i]) for i in sorted_indices]
        
        return {
            "recommended_major": results[0][0],
            "probabilities": dict(results),
            "analysis": self._get_comprehensive_analysis(df_feat.iloc[0], results)
        }

    def _get_comprehensive_analysis(self, stats, sorted_results):
        top_major, top_prob = sorted_results[0]
        top_key = self.label_to_key.get(top_major)
        top_score = stats.get(top_key, 0) if top_key else 0
        
        analysis = f"Chuyên ngành phù hợp nhất: {top_major} (Tin cậy: {top_prob*100:.1f}%).\n"
        
        real_scores = [stats[k] for k in self.feature_map.keys() if stats[k] > 0]
        if not real_scores: return "Không đủ dữ liệu điểm để phân tích năng lực."
        
        diff = max(real_scores) - min(real_scores) if len(real_scores) > 1 else 0

        if diff < 1.0: 
            analysis += f"> Nhận xét: Bạn có năng lực rất đồng đều (Điểm quy đổi TB: {np.mean(real_scores):.2f}).\n"
            analysis += "> Các lựa chọn bổ sung có thể cân nhắc:\n"
            for major, prob in sorted_results[1:]:
                m_key = self.label_to_key.get(major)
                m_score = stats.get(m_key, 0) if m_key else 0
                if prob > 0.15 and m_score > 0:
                    analysis += f"   - {major} ({prob*100:.1f}%): {self._generate_reason(major, m_score)}\n"
        else:
            analysis += f"> Thế mạnh vượt trội: Tập trung rõ rệt ở nhóm chuyên môn với điểm quy đổi {top_score:.2f}."
            
        return analysis

    def _generate_reason(self, major, score):
        reasons = {
            "Hệ thống Nhúng & IoT": f"Điểm các môn hệ thống và vi điều khiển rất tốt ({score:.2f}).",
            "Phát triển Phần mềm": f"Năng lực lập trình và quy trình xây dựng phần mềm đạt {score:.2f}.",
            "Khoa học Máy tính": f"Tư duy thuật toán và nền tảng toán học máy tính đạt {score:.2f}.",
            "Hệ thống Thông tin": f"Kỹ năng quản trị dữ liệu và phân tích HTTT đạt {score:.2f}."
        }
        return reasons.get(major, f"Năng lực chuyên môn đạt mức {score:.2f}.")