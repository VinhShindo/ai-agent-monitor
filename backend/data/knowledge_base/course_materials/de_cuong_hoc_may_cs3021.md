# ĐỀ CƯƠNG CHI TIẾT HỌC PHẦN
## CS3021 - HỌC MÁY (MACHINE LEARNING)

---

**Khoa:** Khoa học và Kỹ thuật Máy tính  
**Ngành:** Khoa học Máy tính  
**Mã học phần:** CS3021  
**Số tín chỉ:** 3 (2 LT + 2 TH)  
**Học kỳ:** 5 hoặc 6  
**Năm học:** 2023-2024  

---

## I. THÔNG TIN CHUNG

### 1.1. Giảng viên

**Giảng viên lý thuyết:**
- **Họ tên:** TS. Nguyễn Văn Minh
- **Email:** nv.minh@hcmut.edu.vn
- **Điện thoại:** (028) 38 647 256 - Ext. 5120
- **Phòng làm việc:** H6-308
- **Giờ nhận sinh viên:** Thứ 3, Thứ 5: 14:00-16:00

**Trợ giảng thực hành:**
- **Họ tên:** ThS. Trần Thị Lan
- **Email:** tt.lan@hcmut.edu.vn

### 1.2. Mô tả học phần

Học phần cung cấp kiến thức nền tảng và nâng cao về Học máy (Machine Learning), bao gồm:
- Các khái niệm cơ bản về học máy, phân loại bài toán ML.
- Các thuật toán học có giám sát (Supervised Learning): hồi quy, phân loại.
- Các thuật toán học không giám sát (Unsupervised Learning): clustering, dimensionality reduction.
- Kỹ thuật đánh giá mô hình, xử lý overfitting/underfitting.
- Ứng dụng thực tế của ML trong các lĩnh vực.

Sinh viên sẽ được thực hành triển khai các thuật toán ML bằng Python và các thư viện như scikit-learn, pandas, numpy.

### 1.3. Học phần tiên quyết

- **CS2001:** Cấu trúc dữ liệu và giải thuật (bắt buộc qua, điểm ≥ D)
- **CS3020:** Trí tuệ nhân tạo (bắt buộc qua, điểm ≥ D)
- **MATH1010:** Đại số tuyến tính (bắt buộc qua, điểm ≥ D)
- **MATH2030:** Xác suất thống kê (nên học trước)

### 1.4. Chuẩn đầu ra học phần (Course Learning Outcomes - CLOs)

Sau khi hoàn thành học phần, sinh viên có khả năng:

**CLO1 [Kiến thức]:** Hiểu và giải thích các khái niệm cơ bản về học máy, phân loại bài toán ML (supervised, unsupervised, reinforcement learning).

**CLO2 [Kiến thức]:** Nắm vững các thuật toán ML cơ bản (Linear Regression, Logistic Regression, Decision Tree, SVM, KNN, K-Means, PCA...).

**CLO3 [Kỹ năng]:** Triển khai các thuật toán ML từ đầu (từ scratch) và sử dụng thư viện scikit-learn.

**CLO4 [Kỹ năng]:** Tiền xử lý dữ liệu, feature engineering, xử lý missing data, outliers.

**CLO5 [Kỹ năng]:** Đánh giá mô hình ML bằng các metric (accuracy, precision, recall, F1-score, ROC-AUC), cross-validation.

**CLO6 [Kỹ năng]:** Xử lý overfitting/underfitting bằng regularization, feature selection.

**CLO7 [Ứng dụng]:** Áp dụng ML vào các bài toán thực tế: dự đoán, phân loại, clustering.

**CLO8 [Thái độ]:** Làm việc nhóm hiệu quả, trình bày và báo cáo kết quả nghiên cứu.

---

## II. NỘI DUNG HỌC PHẦN

### 2.1. Lịch trình giảng dạy (15 tuần)

#### **Tuần 1: Giới thiệu về Machine Learning**
- Khái niệm Machine Learning, AI vs ML vs DL.
- Phân loại bài toán ML: Supervised, Unsupervised, Reinforcement Learning.
- Quy trình xây dựng mô hình ML: Data Collection → Preprocessing → Training → Evaluation → Deployment.
- Ứng dụng của ML trong thực tế.

**Tài liệu:** 
- Slide Week 1
- Chapter 1: Introduction to ML (Andrew Ng)

---

#### **Tuần 2: Python cho Machine Learning**
- Ôn tập Python: NumPy, Pandas, Matplotlib.
- Làm việc với dữ liệu: đọc file CSV, Excel, JSON.
- Tiền xử lý dữ liệu cơ bản: missing data, outliers.
- Trực quan hóa dữ liệu.

**Bài tập:** Lab 1 - Exploratory Data Analysis (EDA)

---

#### **Tuần 3: Linear Regression (Hồi quy tuyến tính)**
- Lý thuyết: Cost function (MSE), Gradient Descent.
- Triển khai Linear Regression từ đầu.
- Sử dụng scikit-learn.
- Đánh giá mô hình: R², MSE, MAE.

**Bài tập:** Lab 2 - House Price Prediction

---

#### **Tuần 4: Polynomial Regression & Regularization**
- Polynomial Regression.
- Overfitting và Underfitting.
- Regularization: Ridge (L2), Lasso (L1), Elastic Net.
- Feature Scaling: Standardization, Normalization.

**Bài tập:** Lab 3 - Regularization Techniques

---

#### **Tuần 5: Logistic Regression (Hồi quy Logistic)**
- Bài toán phân loại nhị phân (Binary Classification).
- Cost function: Log Loss.
- Sigmoid function.
- Đánh giá mô hình: Confusion Matrix, Accuracy, Precision, Recall, F1-score.

**Bài tập:** Lab 4 - Spam Email Detection

---

#### **Tuần 6: Decision Tree & Random Forest**
- Decision Tree: Gini Index, Entropy, Information Gain.
- Pruning (cắt tỉa cây).
- Random Forest: Ensemble learning, Bagging.
- Feature Importance.

**Bài tập:** Lab 5 - Titanic Survival Prediction

---

#### **Tuần 7: Kiểm tra giữa kỳ (Midterm Exam)**
- Nội dung: Tuần 1-6
- Hình thức: Trắc nghiệm + Tự luận trên giấy
- Thời gian: 90 phút

---

#### **Tuần 8: Support Vector Machine (SVM)**
- Linear SVM, Non-linear SVM.
- Kernel Trick: Linear, Polynomial, RBF (Gaussian).
- Margin, Support Vectors.
- Hyperparameter tuning: C, gamma.

**Bài tập:** Lab 6 - Image Classification with SVM

---

#### **Tuần 9: K-Nearest Neighbors (KNN)**
- Thuật toán KNN.
- Khoảng cách: Euclidean, Manhattan, Cosine.
- Chọn k tối ưu.
- KNN cho classification và regression.

**Bài tập:** Lab 7 - Handwritten Digit Recognition (MNIST)

---

#### **Tuần 10: Naive Bayes**
- Xác suất Bayes.
- Gaussian Naive Bayes, Multinomial Naive Bayes, Bernoulli Naive Bayes.
- Ứng dụng: Text Classification, Sentiment Analysis.

**Bài tập:** Lab 8 - Sentiment Analysis (Movie Reviews)

---

#### **Tuần 11: Clustering - K-Means**
- Unsupervised Learning.
- Thuật toán K-Means.
- Elbow Method (chọn k).
- Silhouette Score.
- Ứng dụng: Customer Segmentation.

**Bài tập:** Lab 9 - Customer Segmentation

---

#### **Tuần 12: Hierarchical Clustering & DBSCAN**
- Hierarchical Clustering: Agglomerative, Divisive.
- Dendrogram.
- DBSCAN: Density-Based Clustering.
- So sánh K-Means vs DBSCAN.

**Bài tập:** Lab 10 - Clustering Comparison

---

#### **Tuần 13: Dimensionality Reduction - PCA**
- Principal Component Analysis (PCA).
- Eigenvalues, Eigenvectors.
- Giảm chiều dữ liệu.
- Trực quan hóa dữ liệu cao chiều.

**Bài tập:** Lab 11 - PCA on High-Dimensional Data

---

#### **Tuần 14: Ensemble Learning**
- Bagging vs Boosting.
- AdaBoost, Gradient Boosting.
- XGBoost, LightGBM (giới thiệu).
- Stacking.

**Bài tập:** Lab 12 - Kaggle Competition (Titanic)

---

#### **Tuần 15: Model Evaluation & Deployment**
- Cross-validation: K-Fold, Stratified K-Fold.
- Hyperparameter Tuning: Grid Search, Random Search.
- ROC-AUC Curve.
- Model Deployment cơ bản: Flask API.

**Bài tập:** Final Project Presentation

---

## III. ĐÁNH GIÁ HỌC PHẦN

### 3.1. Cấu trúc điểm

| Thành phần | Tỷ lệ (%) | Ghi chú |
|------------|-----------|---------|
| **Chuyên cần & Tham gia lớp** | 10% | Điểm danh, tham gia thảo luận |
| **Bài tập Lab (12 bài)** | 20% | Nộp qua Google Classroom, chấm tự động + manual |
| **Kiểm tra giữa kỳ (Midterm)** | 30% | Tuần 7, nội dung tuần 1-6 |
| **Đồ án cuối kỳ (Final Project)** | 40% | Kaggle competition hoặc đề tài tự chọn |
| **TỔNG** | **100%** | |

### 3.2. Yêu cầu về chuyên cần

- Tỷ lệ tham gia lớp lý thuyết: **≥ 80%** (vắng quá 3 buổi = không đủ điều kiện thi).
- Tỷ lệ tham gia lớp thực hành: **100%** (vắng 1 buổi thực hành = mất 2% điểm chuyên cần).

### 3.3. Quy định về bài tập

- **Hạn nộp:** Mỗi bài tập có deadline cụ thể (thường 1 tuần sau khi giao).
- **Nộp muộn:** 
  - 1-3 ngày: trừ 20% điểm.
  - 4-7 ngày: trừ 50% điểm.
  - > 7 ngày: không chấm điểm (0 điểm).
- **Đạo văn:** Nếu phát hiện đạo văn (copy code), cả 2 bên đều nhận 0 điểm cho bài tập đó.

### 3.4. Đồ án cuối kỳ (Final Project)

**Mục tiêu:**
- Áp dụng kiến thức ML đã học vào bài toán thực tế.
- Thực hiện đầy đủ quy trình: EDA → Preprocessing → Training → Evaluation.

**Hình thức:**
- **Option 1:** Tham gia Kaggle Competition (Titanic, House Prices, hoặc competition khác).
- **Option 2:** Đề tài tự chọn (phải được giảng viên phê duyệt).

**Yêu cầu:**
- Làm việc theo nhóm 2-3 người.
- Nộp:
  1. **Code (Jupyter Notebook):** Đầy đủ, có comment rõ ràng.
  2. **Báo cáo (PDF):** 8-10 trang, bao gồm: Introduction, Methodology, Results, Conclusion.
  3. **Slides trình bày:** 10-15 slides.
- Trình bày: 15 phút/nhóm + 5 phút Q&A.

**Tiêu chí đánh giá:**

| Tiêu chí | Tỷ lệ (%) |
|----------|-----------|
| Phân tích dữ liệu (EDA) | 20% |
| Tiền xử lý dữ liệu | 15% |
| Lựa chọn và triển khai mô hình | 25% |
| Đánh giá và cải thiện mô hình | 20% |
| Báo cáo và trình bày | 15% |
| Code quality | 5% |

**Deadline:** Tuần 15

---

## IV. TÀI LIỆU HỌC TẬP

### 4.1. Giáo trình chính

1. **"Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow"** - Aurélien Géron (2019)
   - Sách chính thức của môn học.
   - Có sẵn tại Thư viện trường.

2. **"Pattern Recognition and Machine Learning"** - Christopher Bishop (2006)
   - Tài liệu tham khảo nâng cao.

3. **"Machine Learning Yearning"** - Andrew Ng (Free PDF)
   - Hướng dẫn thực hành về cách xây dựng hệ thống ML.

### 4.2. Tài liệu trực tuyến

- **Course Website:** https://ml.hcmut.edu.vn/cs3021
- **Google Classroom:** [Link will be shared in class]
- **Kaggle Learn:** https://www.kaggle.com/learn
- **Scikit-learn Documentation:** https://scikit-learn.org/stable/

### 4.3. Video bài giảng

- **Andrew Ng - Machine Learning (Coursera):** https://www.coursera.org/learn/machine-learning
- **StatQuest with Josh Starmer:** https://www.youtube.com/c/joshstarmer
- **3Blue1Brown - Neural Networks:** https://www.youtube.com/c/3blue1brown

### 4.4. Tools & Libraries

- **Python 3.8+**
- **Jupyter Notebook / Google Colab**
- **NumPy, Pandas, Matplotlib, Seaborn**
- **Scikit-learn**
- **XGBoost, LightGBM (optional)**

---

## V. QUY ĐỊNH VỀ HỌC TẬP

### 5.1. Quy định chung

1. **Tham gia lớp học:** Sinh viên phải tham gia đầy đủ các buổi học lý thuyết và thực hành.
2. **Tắt điện thoại:** Không sử dụng điện thoại trong giờ học (trừ khi có sự cho phép của giảng viên).
3. **Laptop:** Được phép sử dụng laptop trong giờ thực hành, không được sử dụng trong giờ lý thuyết (trừ khi giảng viên yêu cầu).
4. **Trang phục:** Trang phục lịch sự, không mặc quần đùi, áo ba lỗ.

### 5.2. Quy định về thi cử

1. **Không được mang tài liệu** vào phòng thi giữa kỳ (trừ khi giảng viên cho phép).
2. **Không được sử dụng điện thoại, thiết bị điện tử** trong giờ thi.
3. **Vi phạm quy chế thi:** Sẽ bị xử lý kỷ luật nghiêm khắc (điểm 0, đình chỉ học tập).

### 5.3. Academic Integrity (Tính trung thực học thuật)

- **Đạo văn (Plagiarism):** Không được copy code, báo cáo từ internet hoặc bạn bè mà không trích dẫn nguồn.
- **Hợp tác:** Được khuyến khích thảo luận ý tưởng, nhưng code và báo cáo phải tự viết.
- **Sử dụng AI (ChatGPT, Copilot):** Được phép sử dụng để tham khảo, nhưng phải hiểu rõ code và tự viết lại bằng ngôn ngữ của mình.

---

## VI. LỊCH HỌC & PHÒNG HỌC

### Lớp CS3021.01

**Lý thuyết:**
- **Thứ:** Thứ 2
- **Tiết:** 7-9 (13:00-15:50)
- **Phòng:** H6-301
- **Giảng viên:** TS. Nguyễn Văn Minh

**Thực hành:**
- **Thứ:** Thứ 4
- **Tiết:** 10-12 (15:00-17:50)
- **Phòng:** Lab H6-403
- **Trợ giảng:** ThS. Trần Thị Lan

---

## VII. LIÊN HỆ & HỖ TRỢ

### 7.1. Giờ tư vấn (Office Hours)

- **Giảng viên:** TS. Nguyễn Văn Minh
  - Thứ 3, Thứ 5: 14:00-16:00
  - Phòng H6-308
  - Hoặc đặt lịch qua email: nv.minh@hcmut.edu.vn

- **Trợ giảng:** ThS. Trần Thị Lan
  - Thứ 4: 10:00-12:00
  - Lab H6-403
  - Email: tt.lan@hcmut.edu.vn

### 7.2. Cách đặt câu hỏi hiệu quả

1. **Tìm hiểu trước:** Đọc tài liệu, slide, Google trước khi hỏi.
2. **Mô tả rõ vấn đề:** Cung cấp đầy đủ thông tin (code, error message, screenshot).
3. **Sử dụng Google Classroom hoặc Email:** Đặt câu hỏi trên Classroom để mọi người cùng học hỏi.

### 7.3. Nhóm hỗ trợ

- **Facebook Group:** [Link sẽ được chia sẻ trong lớp]
- **Discord Server:** [Link sẽ được chia sẻ trong lớp]

---

## VIII. LỜI KHUYÊN CHO SINH VIÊN

### 8.1. Cách học hiệu quả

1. **Tham gia lớp đầy đủ:** Nghe giảng, ghi chú, đặt câu hỏi.
2. **Làm bài tập đúng hạn:** Không trì hoãn, làm dần từng tuần.
3. **Thực hành nhiều:** ML là môn thực hành, code càng nhiều càng giỏi.
4. **Tham gia Kaggle:** Học từ các notebook, competition của người khác.
5. **Đọc tài liệu:** Đọc sách, paper, blog để hiểu sâu hơn.
6. **Làm việc nhóm:** Thảo luận, chia sẻ kiến thức với bạn bè.

### 8.2. Tài nguyên bổ sung

- **Kaggle Datasets:** https://www.kaggle.com/datasets
- **UCI Machine Learning Repository:** https://archive.ics.uci.edu/ml/index.php
- **Papers with Code:** https://paperswithcode.com/
- **Towards Data Science (Medium):** https://towardsdatascience.com/

---

**Chúc các bạn học tập hiệu quả và đạt kết quả cao!**

---

**Giảng viên**  
**TS. Nguyễn Văn Minh**  
**Khoa Khoa học và Kỹ thuật Máy tính**

**Cập nhật: Tháng 8/2023**
