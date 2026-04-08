# ĐỀ CƯƠNG CHI TIẾT HỌC PHẦN
## CS2001 - CẤU TRÚC DỮ LIỆU VÀ GIẢI THUẬT

---

**Khoa:** Khoa học và Kỹ thuật Máy tính  
**Ngành:** Khoa học Máy tính  
**Mã học phần:** CS2001  
**Số tín chỉ:** 4 (3 LT + 2 TH)  
**Học kỳ:** 3 hoặc 4  
**Năm học:** 2023-2024  

---

## I. THÔNG TIN CHUNG

### 1.1. Giảng viên

**Giảng viên lý thuyết:**
- **Họ tên:** PGS.TS. Trần Minh Quang
- **Email:** tm.quang@hcmut.edu.vn
- **Điện thoại:** (028) 38 647 256 - Ext. 5105
- **Phòng làm việc:** H6-305
- **Giờ nhận sinh viên:** Thứ 2, Thứ 4: 14:00-16:00

**Trợ giảng thực hành:**
- **Họ tên:** ThS. Phạm Văn Hùng
- **Email:** pv.hung@hcmut.edu.vn

### 1.2. Mô tả học phần

Học phần cung cấp kiến thức nền tảng về cấu trúc dữ liệu và giải thuật:
- Phân tích độ phức tạp thuật toán (Time & Space Complexity).
- Các cấu trúc dữ liệu cơ bản: Array, Linked List, Stack, Queue, Tree, Graph, Hash Table.
- Các thuật toán cơ bản: Sắp xếp, tìm kiếm, đệ quy, chia để trị, quy hoạch động.
- Ứng dụng thực tế của các cấu trúc dữ liệu và giải thuật.

Sinh viên sẽ triển khai các cấu trúc dữ liệu và giải thuật bằng C++.

### 1.3. Học phần tiên quyết

- **CS1001:** Nhập môn lập trình (bắt buộc qua, điểm ≥ D)
- **MATH1020:** Toán rời rạc (nên học trước)

### 1.4. Chuẩn đầu ra học phần (CLOs)

**CLO1:** Phân tích và đánh giá độ phức tạp của thuật toán (Big-O notation).

**CLO2:** Hiểu và triển khai các cấu trúc dữ liệu cơ bản (Array, Linked List, Stack, Queue, Tree, Graph, Hash Table).

**CLO3:** Nắm vững các thuật toán sắp xếp và tìm kiếm.

**CLO4:** Áp dụng kỹ thuật đệ quy, chia để trị, quy hoạch động để giải quyết bài toán.

**CLO5:** Lựa chọn cấu trúc dữ liệu và giải thuật phù hợp cho từng bài toán cụ thể.

---

## II. NỘI DUNG HỌC PHẦN

### 2.1. Lịch trình giảng dạy (15 tuần)

#### **Tuần 1: Giới thiệu & Phân tích độ phức tạp**
- Giới thiệu về cấu trúc dữ liệu và giải thuật.
- Độ phức tạp thời gian (Time Complexity): Big-O, Big-Theta, Big-Omega.
- Độ phức tạp không gian (Space Complexity).
- Best case, Average case, Worst case.

**Lab 1:** Phân tích độ phức tạp của các đoạn code đơn giản.

---

#### **Tuần 2: Mảng và Con trỏ (Array & Pointer)**
- Mảng 1 chiều, 2 chiều, đa chiều.
- Con trỏ (pointer) trong C++.
- Cấp phát động (Dynamic Memory Allocation): new, delete.
- Ứng dụng: ma trận, hình ảnh.

**Lab 2:** Bài tập về mảng và con trỏ.

---

#### **Tuần 3: Danh sách liên kết (Linked List)**
- Singly Linked List: Insert, Delete, Search, Traverse.
- Doubly Linked List.
- Circular Linked List.
- So sánh Array vs Linked List.

**Lab 3:** Triển khai Singly Linked List.

---

#### **Tuần 4: Stack (Ngăn xếp)**
- Khái niệm Stack: LIFO (Last In First Out).
- Các thao tác: Push, Pop, Peek, IsEmpty.
- Triển khai Stack bằng Array và Linked List.
- Ứng dụng: Kiểm tra dấu ngoặc, tính biểu thức hậu tố (Postfix), đệ quy.

**Lab 4:** Triển khai Stack và bài toán kiểm tra dấu ngoặc.

---

#### **Tuần 5: Queue (Hàng đợi)**
- Khái niệm Queue: FIFO (First In First Out).
- Các thao tác: Enqueue, Dequeue, Front, IsEmpty.
- Triển khai Queue bằng Array và Linked List.
- Circular Queue, Deque (Double-ended Queue).
- Ứng dụng: BFS, Scheduling, Buffer.

**Lab 5:** Triển khai Queue và Circular Queue.

---

#### **Tuần 6: Đệ quy (Recursion)**
- Khái niệm đệ quy.
- Các ví dụ kinh điển: Factorial, Fibonacci, Tower of Hanoi.
- Đệ quy đuôi (Tail Recursion).
- Phân tích độ phức tạp của đệ quy.
- So sánh đệ quy vs vòng lặp.

**Lab 6:** Bài tập đệ quy.

---

#### **Tuần 7: Kiểm tra giữa kỳ (Midterm Exam)**
- Nội dung: Tuần 1-6
- Hình thức: Trắc nghiệm + Tự luận
- Thời gian: 90 phút

---

#### **Tuần 8: Sắp xếp cơ bản (Basic Sorting)**
- Bubble Sort, Selection Sort, Insertion Sort.
- Phân tích độ phức tạp.
- So sánh các thuật toán.
- Stable vs Unstable sorting.

**Lab 7:** Triển khai và so sánh các thuật toán sắp xếp cơ bản.

---

#### **Tuần 9: Sắp xếp nâng cao (Advanced Sorting)**
- Merge Sort (Chia để trị).
- Quick Sort (Chia để trị).
- Heap Sort.
- Counting Sort, Radix Sort (Non-comparison based).
- Phân tích độ phức tạp.

**Lab 8:** Triển khai Merge Sort và Quick Sort.

---

#### **Tuần 10: Tìm kiếm (Searching)**
- Linear Search.
- Binary Search (trên mảng đã sắp xếp).
- Interpolation Search.
- Jump Search, Exponential Search.

**Lab 9:** Triển khai Binary Search và các biến thể.

---

#### **Tuần 11: Cây (Tree) - Phần 1**
- Khái niệm cây, thuật ngữ (root, leaf, height, depth).
- Binary Tree: Traversal (Inorder, Preorder, Postorder).
- Binary Search Tree (BST): Insert, Delete, Search.
- Phân tích độ phức tạp của BST.

**Lab 10:** Triển khai Binary Search Tree.

---

#### **Tuần 12: Cây (Tree) - Phần 2**
- AVL Tree (Self-balancing BST).
- Red-Black Tree (giới thiệu).
- B-Tree, B+ Tree (giới thiệu).
- Heap: Min Heap, Max Heap.
- Priority Queue.

**Lab 11:** Triển khai Min Heap và Max Heap.

---

#### **Tuần 13: Hash Table (Bảng băm)**
- Khái niệm Hash Table, Hash Function.
- Collision Resolution: Chaining, Open Addressing (Linear Probing, Quadratic Probing, Double Hashing).
- Load Factor, Rehashing.
- Ứng dụng: Dictionary, Cache.

**Lab 12:** Triển khai Hash Table với Chaining.

---

#### **Tuần 14: Graph (Đồ thị) - Phần 1**
- Khái niệm đồ thị: Directed, Undirected, Weighted.
- Biểu diễn đồ thị: Adjacency Matrix, Adjacency List.
- BFS (Breadth-First Search).
- DFS (Depth-First Search).
- Ứng dụng: Tìm đường đi, kiểm tra liên thông.

**Lab 13:** Triển khai BFS và DFS.

---

#### **Tuần 15: Graph (Đồ thị) - Phần 2 & Ôn tập**
- Thuật toán Dijkstra (Shortest Path).
- Thuật toán Prim (Minimum Spanning Tree).
- Thuật toán Kruskal (Minimum Spanning Tree).
- Topological Sorting.
- Ôn tập toàn bộ nội dung học kỳ.

**Lab 14:** Final Project Presentation.

---

## III. ĐÁNH GIÁ HỌC PHẦN

### 3.1. Cấu trúc điểm

| Thành phần | Tỷ lệ (%) | Ghi chú |
|------------|-----------|---------|
| **Chuyên cần & Tham gia lớp** | 10% | Điểm danh, tham gia thảo luận |
| **Bài tập Lab (14 bài)** | 20% | Nộp qua hệ thống judge online |
| **Kiểm tra giữa kỳ (Midterm)** | 30% | Tuần 7, nội dung tuần 1-6 |
| **Thi cuối kỳ (Final Exam)** | 30% | Toàn bộ nội dung học kỳ |
| **Final Project** | 10% | Bài toán tổng hợp |
| **TỔNG** | **100%** | |

### 3.2. Yêu cầu về chuyên cần

- Tỷ lệ tham gia lớp: **≥ 80%** (vắng quá 3 buổi = không đủ điều kiện thi).

### 3.3. Quy định về bài tập

- Bài tập được chấm tự động qua hệ thống judge (như Codeforces, LeetCode).
- Mỗi bài có nhiều test case, điểm phụ thuộc vào số test case pass.
- Không giới hạn số lần submit.
- Deadline: 1 tuần sau khi giao bài.
- Nộp muộn: trừ 50% điểm.

### 3.4. Final Project

**Mục tiêu:** Áp dụng kiến thức về cấu trúc dữ liệu và giải thuật vào bài toán thực tế.

**Hình thức:** Làm việc theo nhóm 2-3 người.

**Ví dụ đề tài:**
1. **Hệ thống quản lý sinh viên:** Sử dụng Hash Table, Binary Search Tree.
2. **Tìm đường đi ngắn nhất trên bản đồ:** Dijkstra, A*.
3. **Autocomplete (gợi ý từ):** Trie (Prefix Tree).
4. **Social Network Analysis:** Graph, BFS, DFS.

**Yêu cầu:**
- Nộp code (C++) + báo cáo (PDF) + video demo (5 phút).
- Trình bày: 10 phút/nhóm.

---

## IV. TÀI LIỆU HỌC TẬP

### 4.1. Giáo trình chính

1. **"Introduction to Algorithms"** - Cormen, Leiserson, Rivest, Stein (CLRS)
2. **"Data Structures and Algorithms in C++"** - Michael T. Goodrich
3. **"Competitive Programming 3"** - Steven Halim

### 4.2. Tài liệu trực tuyến

- **Course Website:** https://cs.hcmut.edu.vn/cs2001
- **VisuAlgo:** https://visualgo.net/ (Trực quan hóa thuật toán)
- **GeeksforGeeks:** https://www.geeksforgeeks.org/
- **LeetCode:** https://leetcode.com/
- **Codeforces:** https://codeforces.com/

### 4.3. Video bài giảng

- **MIT OpenCourseWare - Introduction to Algorithms:** https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/
- **Abdul Bari (YouTube):** https://www.youtube.com/channel/UCZCFT11CWBi3MHNlGf019nw

---

## V. QUY ĐỊNH VỀ HỌC TẬP

### 5.1. Ngôn ngữ lập trình

- **Ngôn ngữ chính:** C++ (C++11 trở lên).
- **IDE khuyến nghị:** Visual Studio Code, CLion, Code::Blocks.
- **Compiler:** g++ (MinGW trên Windows, gcc trên Linux/Mac).

### 5.2. Quy định về code

- Code phải **clean, có comment**.
- Tuân thủ coding style (Google C++ Style Guide).
- Không được sử dụng thư viện có sẵn cho các cấu trúc dữ liệu (VD: không dùng `std::vector`, `std::stack`, phải tự triển khai).

---

## VI. LỊCH HỌC

### Lớp CS2001.01

**Lý thuyết:**
- **Thứ:** Thứ 3
- **Tiết:** 1-3 (07:00-09:50)
- **Phòng:** H6-201

**Thực hành:**
- **Thứ:** Thứ 5
- **Tiết:** 7-9 (13:00-15:50)
- **Phòng:** Lab H6-402

---

## VII. LIÊN HỆ

**Giảng viên:** PGS.TS. Trần Minh Quang  
**Email:** tm.quang@hcmut.edu.vn  
**Office Hours:** Thứ 2, Thứ 4: 14:00-16:00, Phòng H6-305

---

**Chúc các bạn học tập tốt!**

**Cập nhật: Tháng 8/2023**
