# -*- coding: utf-8 -*-
"""Demo đánh giá và minh họa cảnh báo.

Cách chạy:
    python demo.py

Gồm 2 phần:
1. Huấn luyện mô hình trên data/train.csv và đánh giá Precision/Recall/F1
   trên data/test.csv.
2. Minh họa dự đoán trên 4 thông điệp giả lập (tin nhắn + nội dung trực tuyến)
   kèm mức cảnh báo và lý do dựa trên tín hiệu luật.
"""

import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from scam_detector import (
    REASON_TEXT,
    STRONG_SIGNALS,
    evaluate_model,
    load_data,
    predict_message,
    train_model,
)


def print_prediction(text: str, channel: str, result: dict) -> None:
    print("-" * 64)
    print(f"[{channel}] {text}")
    print(
        f"  -> Mức cảnh báo: {result['level']} | "
        f"xác suất lừa đảo: {result['probability']:.2f}"
    )
    if result["level"] != "AN TOÀN" and result["reasons"]:
        print("  -> Lý do:")
        for reason in result["reasons"]:
            print(f"     - {reason}")
    elif result["level"] != "AN TOÀN":
        print(
            "  -> Mô hình đánh giá nội dung có nguy cơ dựa trên cách diễn đạt; "
            "chưa khớp luật tín hiệu cụ thể. Hãy kiểm chứng nội dung."
        )
    else:
        strong = [s for s in result["signals"] if s in STRONG_SIGNALS]
        if strong:
            print("  -> Không đủ nguy cơ để cảnh báo, nhưng có tín hiệu cần kiểm chứng:")
            for signal in strong[:4]:
                print(f"     - {REASON_TEXT.get(signal, signal)}")
        else:
            print("  -> Không phát hiện dấu hiệu rủi ro nổi bật.")
    print("-" * 64)


def main() -> None:
    train, test = load_data()
    model = train_model(train)

    print("=" * 64)
    print("ĐÁNH GIÁ TRÊN TẬP TEST (dữ liệu giả lập)")
    print(f"Số mẫu train: {len(train)} | Số mẫu test: {len(test)}")
    print("-" * 64)
    print(evaluate_model(model, test))
    print("Lưu ý: đây là dữ liệu giả lập theo mẫu, điểm chỉ mang tính minh họa.")
    print("=" * 64)

    print("\nMINH HỌA TRÊN THÔNG ĐIỆP GIẢ LẬP")
    samples = [
        ("sms",
         "THONG BAO KHAN: Tai khoan ngan hang cua ban dang co giao dich bat thuong luc 21:15. "
         "Vui long truy cap https://xac-thuc-nganhang.example/otp va nhap ma OTP de khoa giao dich "
         "trong 15 phut neu khong se bi tam ngung dich vu."),
        ("sms",
         "Ngân hàng ABC: Giao dịch 200.000 đồng tại cửa hàng ABC lúc 12:00 ngày [DATE]. "
         "Nếu không phải bạn, vui lòng gọi hotline chính thức trên ứng dụng. "
         "Không chia sẻ mã OTP cho bất kỳ ai."),
        ("online_post",
         "TUYỂN CTV ONLINE 500.000 đồng/NGÀY, KHÔNG CẦN KINH NGHIỆM, IB ZALO [PHONE] ĐỂ NHẬN VIỆC, "
         "CỌC TRƯỚC 200.000 đồng LẤY ĐƠN."),
        ("online_comment",
         "Mình bán xe đạp cũ giá 1.200.000 đồng, xem trực tiếp tại nhà, không nhận đặt cọc."),
    ]
    for channel, text in samples:
        result = predict_message(model, text)
        print_prediction(text, channel, result)


if __name__ == "__main__":
    main()
