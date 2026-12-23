# -*- coding: utf-8 -*-
"""Lõi xử lý của sản phẩm phát hiện dấu hiệu lừa đảo.

Gồm:
- Bộ luật tín hiệu để giải thích lý do cảnh báo.
- Hàm đọc dữ liệu, huấn luyện, đánh giá.
- Hàm dự đoán và lưu/đọc mô hình.
"""

import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "scam_model.joblib"

HIGH_THRESHOLD = 0.70
MEDIUM_THRESHOLD = 0.40

# ---------------------------------------------------------------------------
# Tín hiệu luật dùng để giải thích lý do cảnh báo
# ---------------------------------------------------------------------------
SIGNAL_RULES = {
    "urgency": [
        r"\bkhẩn cấp\b", r"\bkhẩn\b", r"\bgấp\b", r"\bngay\b",
        r"trong vòng \d+", r"trong \d+ (phút|giờ)", r"trước \d+ (phút|giờ|ngày)",
        r"ngay hôm nay", r"chỉ áp dụng trong",
    ],
    "otp_request": [
        r"(nhập|nhap|đọc|doc|cung cấp|cung cap|gửi|gui|chia sẻ|chia se|xác nhận|xac nhan|bấm|bam).{0,40}\bOTP\b",
        r"(nhập|nhap|đọc|doc|cung cấp|cung cap|gửi|gui|chia sẻ|chia se|xác nhận|xac nhan|bấm|bam).{0,40}\bO\.T\.P\b",
        r"mã OTP.{0,30}(để|xác minh|khóa|giúp|cho tôi|cho chúng tôi)",
    ],
    "credential_request": [
        r"mật khẩu", r"số thẻ", r"thông tin thẻ", r"thông tin đăng nhập",
        r"(cung cấp|cung cap|gửi|gui|chụp|chup|nhập|nhap|điền|dien|cập nhật|cap nhat|xác minh|xac minh|xác nhận|xac nhan|chỉ cần|chi can|cần|can).{0,25}(CCCD|Căn cước|căn cước)",
        r"ảnh CCCD", r"thông tin ngân hàng",
    ],
    "request_transfer": [
        r"chuyển tiền", r"chuyển khoản", r"chuyển gấp", r"nộp phí",
        r"đặt cọc", r"cọc trước", r"chuyển vào", r"thanh toán.*(qua|tại|link)",
    ],
    "suspicious_link": [r"https?://\S+", r"truy cập", r"bấm link", r"tại \{?link\}?"],
    "impersonation": [
        r"công an", r"cục thuế", r"viện kiểm sát", r"cơ quan chức năng",
        r"ngân hàng", r"điện lực", r"nhà mạng", r"bưu điện",
        r"trường đại học", r"quỹ từ thiện", r"phòng khám", r"dịch vụ công",
    ],
    "threat": [
        r"khóa (tài khoản|SIM)", r"bị khóa", r"phong tỏa", r"khởi tố",
        r"cắt điện", r"hủy đơn", r"bị phạt", r"mất quyền", r"tạm ngừng",
    ],
    "advance_fee": [
        r"cọc trước", r"đặt cọc", r"phí hồ sơ", r"phí dịch vụ",
        r"phí vận chuyển", r"phí bảo trì", r"phí tài liệu", r"phí giữ chỗ",
        r"chuyển khoản trước",
    ],
    "lure": [
        r"trúng thưởng", r"việc nhẹ", r"lương cao", r"lãi suất", r"lợi nhuận",
        r"cam kết", r"miễn phí", r"siêu sale", r"1K", r"hoa hồng",
        r"không rủi ro", r"không cần kinh nghiệm", r"không cần thế chấp",
    ],
    "off_platform_contact": [r"\bZalo\b", r"\bTelegram\b", r"\bIB\b", r"inbox", r"nhóm kín"],
}

# Nhóm tín hiệu đủ mạnh để nhắc người dùng kiểm chứng dù mô hình chưa cảnh báo.
STRONG_SIGNALS = {"otp_request", "credential_request", "request_transfer", "advance_fee"}

REASON_TEXT = {
    "urgency": "Tạo áp lực thời gian / tính khẩn cấp",
    "otp_request": "Yêu cầu cung cấp mã OTP",
    "credential_request": "Yêu cầu thông tin nhạy cảm (mật khẩu, thẻ, CCCD)",
    "request_transfer": "Kêu gọi chuyển tiền / nộp phí / đặt cọc",
    "suspicious_link": "Chứa đường dẫn cần truy cập",
    "impersonation": "Tự xưng cơ quan, ngân hàng hoặc tổ chức",
    "threat": "Đe dọa khóa tài khoản / hủy dịch vụ / cắt dịch vụ",
    "advance_fee": "Yêu cầu trả phí hoặc đặt cọc trước",
    "lure": "Lời hứa lợi ích hấp dẫn bất thường",
    "off_platform_contact": "Kêu gọi liên hệ qua kênh khác (Zalo/Telegram/IB)",
}

# Ngữ cảnh phủ định an toàn: không gắn lý do rủi ro cho câu nhắc nhở bảo mật.
SAFE_CONTEXT_PATTERNS = [
    # Câu nhắc nhở bảo mật / phủ định (hỗ trợ cả bản có dấu, không dấu và teencode)
    r"(không|khong|ko)\s+(cần\s+|can\s+)?(cung cấp|cung cap|chia sẻ|chia se|đưa|dua).{0,30}(OTP|thông tin đăng nhập|thong tin dang nhap|mật khẩu|mat khau)",
    r"(không|khong|ko)\s+(bao giờ\s+|bao gio\s+|ai\s+)?(được\s+|duoc\s+)?(yêu cầu|yeu cau).{0,40}(OTP|chuyển khoản|chuyen khoan|chuyển tiền|chuyen tien|thông tin đăng nhập|mat khau|mật khẩu)",
    r"(không|khong|ko)\s+(có\s+|co\s+)?(yêu cầu|yeu cau).{0,40}(OTP|chuyển khoản|chuyen khoan|chuyển tiền|chuyen tien|mật khẩu|mat khau)",
    r"(không|khong|ko)\s+ai\s+(được\s+|duoc\s+)?(yêu cầu|yeu cau).{0,40}(cung cấp|cung cap|OTP)",
    # Không có phí / không thu phí / miễn phí
    r"(không|khong|ko)\s+(có\s+|co\s+)?(khoản\s+|khoan\s+)?(phí|phi)",
    r"(không|khong|ko)\s+(thu|nộp|nop|đóng|dong)\s+(thêm\s+)?(phí|phi)",
    r"(phí|phi).{0,25}(đã\s+|da\s+)?(được\s+|duoc\s+)?(miễn phí|mien phi)",
    # Không đặt cọc / không chuyển tiền / cọc theo hợp đồng / giao dịch trực tiếp
    r"(không|khong|ko)\s+(phải\s+|phai\s+)?(nhận\s+|nhan\s+)?(đặt\s+|dat\s+)?(cọc|coc)",
    r"(không|khong|ko)\s+cọc trước|(không|khong|ko)\s+coc truoc",
    r"(không|khong|ko)\s+(nhận\s+|nhan\s+)?(chuyển khoản|chuyen khoan|chuyển tiền|chuyen tien)",
    r"(không|khong|ko)\s+cần\s+(chuyển khoản|chuyen khoan|thanh toán|thanh toan)\s+trước|(không|khong|ko)\s+can\s+(chuyen khoan|thanh toan)\s+truoc",
    r"(không|khong|ko)\s+thu\s+(qua|thêm|them)\s+(tài khoản|tai khoan|phí|phi)",
    r"cọc theo hợp đồng|coc theo hop dong",
    r"giao dịch trực tiếp|giao dich truc tiep",
    r"thanh toán (khi nhận|tại quầy|trực tiếp)|thanh toan (khi nhan|tai quay|truc tiep)",
    # Giao dịch qua kênh/ứng dụng chính thức
    r"((qua|trong|trên)\s+)?(kênh|ứng dụng|cổng thông tin)\s+chính thức|((qua|trong|tren)\s+)?(kenh|ung dung|cong thong tin)\s+chinh thuc",
    # Đã chuyển tiền rồi / nhận tiền từ giao dịch chuyển khoản
    r"(đã|vừa|mới)\s+chuyển\s+(tiền|khoản)|(da|vua|moi)\s+chuyen\s+(tien|khoan)",
    r"chuyển\s+(tiền|khoản).{0,30}rồi|chuyen\s+(tien|khoan).{0,30}roi",
    r"(nhận|nhan).{0,70}(từ giao dịch chuyển khoản|tu giao dich chuyen khoan|chuyển khoản từ|chuyen khoan tu)",
]


def extract_signals(text: str) -> list:
    """Trả về danh sách tín hiệu rủi ro khớp trong văn bản."""
    lowered = text.lower()
    safe = any(re.search(p, lowered, flags=re.IGNORECASE) for p in SAFE_CONTEXT_PATTERNS)
    found = []
    for signal, patterns in SIGNAL_RULES.items():
        if any(re.search(p, text, flags=re.IGNORECASE) for p in patterns):
            if safe and signal in {"otp_request", "credential_request", "request_transfer", "advance_fee"}:
                continue
            found.append(signal)
    return found


def load_data():
    """Đọc tập train/test từ thư mục data/."""
    train = pd.read_csv(DATA_DIR / "train.csv")
    test = pd.read_csv(DATA_DIR / "test.csv")
    return train, test


def build_features() -> FeatureUnion:
    """Tạo bộ trích xuất đặc trưng TF-IDF từ + ký tự (dùng chung cho LR và MLP)."""
    return FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), max_features=10000)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=20000)),
    ])


def build_model() -> Pipeline:
    """Tạo pipeline TF-IDF (word + char) + Logistic Regression."""
    return Pipeline([
        ("features", build_features()),
        ("classifier", LogisticRegression(
            class_weight="balanced", max_iter=1000, C=5, random_state=42
        )),
    ])


def train_model(train_df) -> Pipeline:
    """Huấn luyện mô hình trên dataframe có cột text/label."""
    model = build_model()
    model.fit(train_df["text"], train_df["label"])
    return model


def evaluate_model(model: Pipeline, test_df) -> str:
    """Trả về báo cáo Precision/Recall/F1 dạng chuỗi."""
    y_pred = model.predict(test_df["text"])
    return classification_report(
        test_df["label"], y_pred, digits=3, zero_division=0
    )


def warning_level(probability: float) -> str:
    """Ánh xạ xác suất lừa đảo sang ba mức cảnh báo."""
    if probability >= HIGH_THRESHOLD:
        return "NGUY CƠ CAO"
    if probability >= MEDIUM_THRESHOLD:
        return "ĐÁNG NGỜ"
    return "AN TOÀN"


def predict_message(model: Pipeline, text: str) -> dict:
    """Dự đoán một văn bản, trả về xác suất, mức cảnh báo và lý do."""
    probability = float(model.predict_proba([text])[0][1])
    level = warning_level(probability)
    signals = extract_signals(text)
    reasons = [REASON_TEXT.get(s, s) for s in signals[:4]]

    return {
        "probability": probability,
        "level": level,
        "signals": signals,
        "reasons": reasons,
    }


def save_model(model: Pipeline, path: Path = MODEL_PATH) -> Path:
    """Lưu mô hình xuống đĩa."""
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return path


def load_model(path: Path = MODEL_PATH) -> Pipeline:
    """Đọc mô hình đã lưu."""
    if not path.exists():
        raise FileNotFoundError(
            f"Chưa có mô hình tại {path}. Hãy chạy: python train.py"
        )
    return joblib.load(path)
