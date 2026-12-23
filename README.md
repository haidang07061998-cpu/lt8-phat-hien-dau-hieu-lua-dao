# Phát hiện dấu hiệu lừa đảo trong tin nhắn và nội dung trực tuyến

Sản phẩm nhỏ phục vụ 4 yêu cầu:

1. Khảo sát dấu hiệu ngôn ngữ thường gặp và xác định mục tiêu hỗ trợ cảnh báo.
2. Biểu diễn văn bản (TF-IDF word + char n-gram) và phân loại nhị phân
   (Logistic Regression; bổ sung mạng nơ-ron học sâu MLP để so sánh và cho ý kiến thứ hai).
3. Quy trình thu thập hợp pháp, gán nhãn, làm sạch, dự đoán nguy cơ và giải thích
   lý do cảnh báo (kèm lớp nhận xét tùy chọn qua Google Gemini API).
4. Minh họa trên thông điệp giả lập, đánh giá Precision / Recall / F1-score và
   biện pháp hạn chế cảnh báo nhầm.

Kho GitHub công khai này chỉ gồm mã nguồn và hướng dẫn sử dụng; báo cáo, slide và dữ liệu cá nhân không được đưa lên.

## Tải về và cài đặt nhanh trên Windows

1. Tải mã nguồn: bấm **Code → Download ZIP** trên GitHub (hoặc `git clone <địa-chỉ-repo>`), sau đó giải nén vào một thư mục.
2. Cài **Python 3.11** (hoặc 3.10+) từ <https://www.python.org/downloads/>. Khi cài nhớ tick ô **Add python.exe to PATH**.
3. Nháy đúp **`cai_dat.bat`** (chỉ cần chạy một lần). Script sẽ tạo môi trường ảo `.venv` và cài các thư viện trong `requirements.txt`; lần đầu có thể mất vài phút vì TensorFlow khá nặng.
4. Nháy đúp **`chay_ung_dung.bat`** để mở ứng dụng. Trình duyệt sẽ tự mở địa chỉ `http://127.0.0.1:8000`. Giữ cửa sổ dòng lệnh mở trong lúc sử dụng; nhấn `Ctrl+C` để dừng.
   - Nếu muốn dùng cổng khác: `chay_ung_dung.bat 8080`.
5. **Tùy chọn — bật nhận xét Gemini:** sau khi chạy `cai_dat.bat`, mở file `.env` và điền khóa `GEMINI_API_KEY` của bạn (lấy tại <https://aistudio.google.com/apikey>). Không điền khóa thì ứng dụng vẫn chạy đầy đủ chức năng cục bộ; chỉ nên bật Gemini với dữ liệu giả lập. Không đưa file `.env` lên Git.

Không cần huấn luyện lại vì thư mục `models/` đã có sẵn mô hình. Nếu thiếu `models/scam_model.joblib`, script chạy sẽ tự gọi `train.py` (hoặc chạy tay `.venv\Scripts\python.exe train.py`).

## Cấu trúc thư mục

```text
.
├── data/
│   ├── scam_simulated.csv     # Toàn bộ dữ liệu giả lập (881 mẫu)
│   ├── train.csv              # Tập train (720 mẫu)
│   ├── test.csv               # Tập test (161 mẫu)
│   └── README.md              # Mô tả cột, nhãn, thống kê dữ liệu
├── scripts/
│   └── generate_scam_dataset.py  # Sinh lại dữ liệu giả lập từ template
├── scam_detector.py           # Lõi: tín hiệu luật, TF-IDF + Logistic Regression, dự đoán
├── deep_detector.py           # Mô hình học sâu MLP (TensorFlow/Keras) và kết hợp LR + MLP
├── gemini_advisor.py          # Lớp nhận xét tùy chọn qua Google Gemini API
├── train.py                   # Huấn luyện, đánh giá, lưu các mô hình vào models/
├── predict.py                 # Dự đoán một nội dung mới (--model lr|deep|ensemble, --gemini)
├── app.py                     # Server localhost + API dự đoán
├── web/
│   ├── index.html             # Giao diện nhập nội dung và xem cảnh báo
│   ├── style.css
│   ├── app.js
│   ├── dong-son-drum.svg      # Họa tiết trống đồng in chìm toàn khung hình
│   └── logo-cong-an.png       # Logo Bộ Công An do người dùng cung cấp
├── demo.py                    # Đánh giá + minh họa 4 thông điệp giả lập
├── models/
│   ├── scam_model.joblib      # Sinh ra sau khi chạy train.py (Logistic Regression)
│   ├── deep_model.weights.h5  # Trọng số MLP học sâu (sinh ra sau khi chạy train.py)
│   └── deep_vectorizer.joblib # Bộ trích xuất TF-IDF đi kèm mô hình học sâu
├── .env.example               # Mẫu cấu hình GEMINI_API_KEY (sao chép thành .env)
├── cai_dat.bat                # Windows: tạo .venv và cài thư viện (chạy một lần)
├── chay_ung_dung.bat          # Windows: chạy nhanh giao diện web
├── requirements.txt
└── README.md
```

## Cài đặt

Yêu cầu Python 3.10+ (đã chạy thử với Python 3.11).

```bash
pip install -r requirements.txt
```

`tensorflow` được dùng cho mô hình học sâu MLP. Nếu chỉ muốn chạy mô hình Logistic
Regression, có thể bỏ dòng `tensorflow` trong `requirements.txt`; ứng dụng vẫn chạy
bình thường và bỏ qua phần MLP.

## Chạy nhanh

```bash
# 1. Huấn luyện Logistic Regression + MLP học sâu, in chỉ số và lưu mô hình
python train.py

# 2. Dự đoán một nội dung bất kỳ
python predict.py --text "Tài khoản của bạn bị khóa, nhập OTP tại https://xac-thuc-nganhang.example/otp ngay"
python predict.py --text "Tuyển CTV online, cọc trước 200.000 đồng, IB Zalo" --channel online_post

# Chọn mô hình khác hoặc gọi thêm nhận xét Gemini (nếu đã cấu hình GEMINI_API_KEY)
python predict.py --model deep --text "Nội dung cần kiểm tra"
python predict.py --model ensemble --text "Nội dung cần kiểm tra"
python predict.py --gemini --text "Nội dung cần kiểm tra"

# Hoặc nhập trực tiếp từ bàn phím
python predict.py

# 3. Chạy demo đánh giá + 4 ví dụ minh họa
python demo.py

# 4. Chạy giao diện web trên localhost
python app.py
# Mở trình duyệt: http://127.0.0.1:8000
# Đổi cổng nếu cần: python app.py --port 8080
```

Nếu muốn sinh lại dữ liệu từ template:

```bash
python scripts/generate_scam_dataset.py
```

## Mô hình học sâu (MLP) và Gemini API

**Mô hình học sâu** (`deep_detector.py`) dùng cùng đặc trưng TF-IDF word + char như mô
hình chính, đưa qua mạng nơ-ron nhiều lớp bằng TensorFlow/Keras:
`Dense(64, ReLU) → Dropout(0.3) → Dense(32, ReLU) → Dropout(0.2) → Dense(1, sigmoid)`.
Huấn luyện bằng Adam (`lr=1e-3`), hàm mất mát binary cross-entropy, `class_weight`
cân bằng hai lớp, dừng sớm theo `val_loss` (patience 12), tách 15% validation theo
chiến lược phân tầng và cố định hạt giống 42 để kết quả lặp lại được. Trên máy CPU,
huấn luyện mất khoảng 15–20 giây; tệp trọng số `deep_model.weights.h5` khoảng 3,5 MB.

**Gemini API** (`gemini_advisor.py`) là lớp bổ trợ **tùy chọn** để nhận xét nội dung
bằng tiếng Việt (mức rủi ro theo AI, nhận xét ngắn, lời khuyên). Cách bật:

```bash
# Windows PowerShell
Copy-Item .env.example .env
# Mở .env và điền: GEMINI_API_KEY=<khóa của bạn>
```

hoặc đặt biến môi trường `GEMINI_API_KEY` (tùy chọn `GEMINI_MODEL`, mặc định
`gemini-3.5-flash-lite`). Quy tắc an toàn:

- Khóa chỉ đọc ở phía server (biến môi trường hoặc `.env`, đã nằm trong `.gitignore`),
  **không bao giờ** gửi xuống trình duyệt hay in ra log.
- Không có khóa → ứng dụng bỏ qua Gemini và chỉ trả kết quả cục bộ.
- Lỗi mạng, HTTP error, quá thời gian chờ (20 giây) hoặc phản hồi sai định dạng đều được
  bỏ qua an toàn; phân tích cục bộ vẫn hoạt động bình thường.
- Khi bật Gemini, tối đa 2000 ký tự đầu của nội dung được gửi tới Google Gemini API.

## Giao diện web localhost

Chạy `python app.py` rồi mở `http://127.0.0.1:8000`. Server dùng thư viện chuẩn của
Python, không cần cài thêm gói và chỉ phục vụ trên máy local (mặc định `127.0.0.1`).
Giao diện theo phong cách Công an nhân dân (đỏ – vàng), dùng ảnh `web/logo-cong-an.png`
(Logo Bộ Công An do người dùng cung cấp) và ghi rõ "Bản minh họa" để tránh hiểu nhầm là
cổng thông tin chính thức.

Trên giao diện có thể:

- Chọn kênh nội dung: Tin nhắn, Bài đăng, Bình luận hoặc Tin rao bán.
- Nhập nội dung cần kiểm tra hoặc bấm một nút **Ví dụ nhanh**.
- Bấm **Phân tích ngay** (hoặc `Ctrl + Enter`) để xem mức cảnh báo, xác suất và lý do.
- Xem thêm khối **Mô hình học sâu (MLP)** (xác suất, mức cảnh báo và mô hình có đồng
  thuận với mô hình chính hay không) và khối **Nhận xét từ AI (Google Gemini)** khi bật
  `GEMINI_API_KEY`; khi chưa cấu hình khóa, khối AI hiển thị ghi chú bỏ qua.
- Khi mức là An toàn nhưng luật vẫn thấy tín hiệu mạnh (ví dụ yêu cầu OTP), giao diện
  hiển thị mục "tín hiệu cần kiểm chứng" thay vì khẳng định không có rủi ro.

Server không lưu nội dung người dùng nhập và không ghi nội dung vào log. API nội bộ
phục vụ giao diện là `POST /api/predict` với JSON `{"text": "...", "channel": "sms"}`;
phản hồi có thêm trường `dl` (kết quả MLP) và `ai` (kết quả Gemini hoặc ghi chú bỏ qua).
Nếu chưa có tệp `models/scam_model.joblib`, hãy chạy `python train.py` trước.

## Kết quả hiện tại trên tập test

Dữ liệu gồm **881 mẫu** (508 lừa đảo / 373 hợp lệ), train 720 / test 161.
Tập test có đủ 4 kênh: 105 `sms`, 24 `online_post`, 17 `online_comment`,
15 `online_listing`.

Mô hình chính – Logistic Regression + TF-IDF (ngưỡng 0,5):

| Lớp | Precision | Recall | F1-score | Số mẫu |
|---|---|---|---|---|
| 0 – Hợp lệ | 0.944 | 1.000 | 0.971 | 68 |
| 1 – Lừa đảo | 1.000 | 0.957 | 0.978 | 93 |
| **Tổng** | **0.977** | **0.975** | **0.975** | **161** |

So sánh ba mô hình cục bộ trên cùng tập test (chỉ số lớp lừa đảo):

| Mô hình | Ngưỡng | Accuracy | Precision | Recall | F1-score |
|---|---|---|---|---|---|
| Logistic Regression | 0,50 | 0,975 | 1,000 | 0,957 | 0,978 |
| Logistic Regression | 0,40 | 0,957 | 0,967 | 0,957 | 0,962 |
| MLP học sâu | 0,50 | 1,000 | 1,000 | 1,000 | 1,000 |
| MLP học sâu | 0,40 | 1,000 | 1,000 | 1,000 | 1,000 |
| Kết hợp LR + MLP | 0,50 | 0,988 | 1,000 | 0,978 | 0,989 |
| Kết hợp LR + MLP | 0,40 | 1,000 | 1,000 | 1,000 | 1,000 |

*Lưu ý: tập test chỉ có 161 mẫu giả lập nên kết quả MLP đạt 1,000 **không** khẳng định
mô hình tốt hơn trên dữ liệu thật; cần kiểm chứng lại với dữ liệu thật đã ẩn danh. Vì vậy
ứng dụng vẫn lấy Logistic Regression làm mô hình chính (giữ nguyên mọi số liệu minh họa
trong báo cáo), còn MLP được hiển thị như ý kiến thứ hai.*

Mô hình Logistic Regression không báo nhầm mẫu hợp lệ nào nhưng bỏ sót 4 mẫu lừa đảo khó
(biến thể của tin giả danh nhân viên ngân hàng hỏi OTP, không có link, không dùng từ khóa
mạnh). Dữ liệu đã được làm thực tế hơn (teencode/emoji/không dấu cho cả hai lớp, bài đăng
nhiều dòng, lừa đảo "mềm", hard negatives sát thực tế, cân bằng kênh online, bổ sung lời
chào/tin nhắn đời thường ngắn để tránh báo nhầm các câu như "xin chào") — xem
[data/README.md](data/README.md#mức-độ-thực-tế-của-dữ-liệu).

## Phạm vi và giới hạn

- Dữ liệu **giả lập tự sinh** (template + biến thể văn phong teencode/emoji/không dấu), không
  chứa PII thật; mọi đường dẫn dùng tên miền `.example`. Dữ liệu chỉ dùng để minh họa quy
  trình, **không dùng trực tiếp cho thực tế**.
- Sản phẩm cố tình giữ đơn giản: mô hình chính là TF-IDF + Logistic Regression, bổ sung
  mạng MLP nhỏ chạy trên CPU; không dùng mô hình ngôn ngữ lớn (PhoBERT), không thu thập
  dữ liệu thật; giao diện web chỉ chạy localhost, không có server công khai.
- Khi **không** cấu hình `GEMINI_API_KEY`, toàn bộ phân tích diễn ra cục bộ trên máy, không
  gửi nội dung ra bên ngoài. Khi cấu hình khóa, nội dung (tối đa 2000 ký tự đầu) được gửi
  tới Google Gemini API để lấy nhận xét bổ trợ; kết quả AI chỉ mang tính tham khảo.
- Khi muốn dùng thật: cần thay bằng dữ liệu thật đã được ẩn danh và đồng ý sử dụng, gán nhãn
  chéo, đánh giá theo từng kênh/thời gian, thu phản hồi "báo nhầm" và cập nhật định kỳ.
- Công cụ chỉ đưa ra cảnh báo tham khảo kèm lý do, **không tự động chặn** nội dung.
