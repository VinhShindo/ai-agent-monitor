import pandas as pd
import numpy as np
import os
import joblib
from sklearn.preprocessing import MinMaxScaler
from keras.models import Model, load_model
from keras.layers import Input, LSTM, Dense, Concatenate

class GPAService:
    def __init__(self, data_path: str, model_dir: str = 'models'):
        self.sequence_length = 4
        self.data_path = data_path
        self.model_dir = model_dir
        
        # Đường dẫn các file thành phần
        self.h5_path = os.path.join(self.model_dir, 'gpa_lstm_model.keras')
        self.scaler_path = os.path.join(self.model_dir, 'gpa_scalers.pkl')
        
        self.gpa_scaler = MinMaxScaler()
        self.ctx_scaler = MinMaxScaler()
        self.model = None

        if not os.path.exists(self.model_dir):
            os.makedirs(self.model_dir)

        # KIỂM TRA VÀ KHỞI TẠO
        self._check_and_initialize()

    def _check_and_initialize(self):
        if os.path.exists(self.h5_path) and os.path.exists(self.scaler_path):
            print(f"✅ Tìm thấy mô hình GPA. Đang tải từ {self.model_dir}...")
            self._load_existing_model()
        else:
            print(f"⚠️ Không tìm thấy mô hình GPA. Bắt đầu huấn luyện từ {self.data_path}...")
            self._initialize_process()

    def _load_existing_model(self):
        """Tải model Keras và các bộ Scaler từ đĩa cứng"""
        self.model = load_model(self.h5_path)
        scalers = joblib.load(self.scaler_path)
        self.gpa_scaler = scalers['gpa_scaler']
        self.ctx_scaler = scalers['ctx_scaler']
        print(" [OK] Hệ thống dự đoán GPA đã sẵn sàng (Load từ file).")

    def _initialize_process(self):
        if not os.path.exists(self.data_path):
            raise FileNotFoundError(f"Lỗi: Không tìm thấy dữ liệu huấn luyện tại {self.data_path}")
            
        print(" [1/3] Đang đọc dữ liệu huấn luyện...")
        df = pd.read_csv(self.data_path)
        
        print(" [2/3] Đang huấn luyện mô hình (LSTM + Dense)...")
        self._train(df)
        
        print(" [3/3] Đang lưu mô hình xuống đĩa cứng...")
        self._save_model()
        print(" [OK] Huấn luyện hoàn tất và đã lưu lại.")

    def _train(self, df):
        gpa_cols = [f'GPA_K{i}' for i in range(1, 5)]
        ctx_cols = ['Credit_K5', 'Core_Ratio_K5', 'Attendance_Avg_K1_K4', 'Core_Subj_Failed_Count']
        target = 'GPA_K5_Target'

        # Fit Scalers
        self.gpa_scaler.fit(df[gpa_cols + [target]])
        self.ctx_scaler.fit(df[ctx_cols])
        
        X_gpa = self.gpa_scaler.transform(df[gpa_cols + [target]])[:, :4].reshape(-1, 4, 1)
        X_ctx = self.ctx_scaler.transform(df[ctx_cols])
        Y = self.gpa_scaler.transform(df[gpa_cols + [target]])[:, -1]

        # Khởi tạo mạng Neural
        gpa_in = Input(shape=(4, 1))
        lstm_out = LSTM(64, activation='relu')(gpa_in)
        ctx_in = Input(shape=(len(ctx_cols),))
        merged = Concatenate()([lstm_out, ctx_in])
        dense = Dense(32, activation='relu')(merged)
        out = Dense(1, activation='linear')(dense)

        self.model = Model(inputs=[gpa_in, ctx_in], outputs=out)
        self.model.compile(optimizer='adam', loss='mse')
        self.model.fit([X_gpa, X_ctx], Y, epochs=30, batch_size=32, verbose=0)

    def _save_model(self):
        """Lưu cả model Keras và các Scaler"""
        self.model.save(self.h5_path)
        joblib.dump({
            'gpa_scaler': self.gpa_scaler,
            'ctx_scaler': self.ctx_scaler
        }, self.scaler_path)

    def predict_gpa(self, student_data: dict):
        df_new = pd.DataFrame([student_data])
        
        # Tiền xử lý
        dummy_gpa = np.zeros((1, 5))
        dummy_gpa[0, :4] = df_new[[f'GPA_K{i}' for i in range(1, 5)]].values
        scaled_gpa = self.gpa_scaler.transform(dummy_gpa)[:, :4].reshape(-1, 4, 1)
        
        ctx_cols = ['Credit_K5', 'Core_Ratio_K5', 'Attendance_Avg_K1_K4', 'Core_Subj_Failed_Count']
        scaled_ctx = self.ctx_scaler.transform(df_new[ctx_cols])

        pred_scaled = self.model.predict([scaled_gpa, scaled_ctx], verbose=0)

        dummy_res = np.zeros((1, 5))
        dummy_res[0, -1] = pred_scaled.flatten()[0]
        return self.gpa_scaler.inverse_transform(dummy_res)[0, -1]