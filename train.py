# -*- coding: utf-8 -*-
"""Huấn luyện và đánh giá hai mô hình cục bộ (Logistic Regression và MLP học sâu),
in chỉ số và lưu mô hình vào models/.

Cách chạy:
    python train.py
"""

import os
import sys

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from deep_detector import DeepScamDetector, EnsembleScamDetector, save_deep_model
from scam_detector import evaluate_model, load_data, save_model, train_model


def summary_row(name, model, test_df):
    proba = model.predict_proba(test_df["text"])[:, 1]
    row = [name]
    for threshold in (0.5, 0.4):
        y_pred = (proba >= threshold).astype(int)
        row.append(
            f"Acc {accuracy_score(test_df['label'], y_pred):.3f} | "
            f"P {precision_score(test_df['label'], y_pred, zero_division=0):.3f} | "
            f"R {recall_score(test_df['label'], y_pred, zero_division=0):.3f} | "
            f"F1 {f1_score(test_df['label'], y_pred, zero_division=0):.3f}"
        )
    return row


def main() -> None:
    train, test = load_data()

    print("=" * 72)
    print("HUẤN LUYỆN MÔ HÌNH PHÁT HIỆN DẤU HIỆU LỪA ĐẢO")
    print(f"Số mẫu train: {len(train)} | Số mẫu test: {len(test)}")
    print("-" * 72)
    print("[1/2] Logistic Regression (TF-IDF word + char)")
    lr_model = train_model(train)
    print(evaluate_model(lr_model, test))
    lr_path = save_model(lr_model)
    print(f"Đã lưu mô hình: {lr_path}")
    print("-" * 72)

    print("[2/2] Mô hình học sâu MLP (TF-IDF -> Dense 64 -> 32 -> 1, TensorFlow/Keras)")
    deep_model = DeepScamDetector().fit(train["text"], train["label"])
    print(evaluate_model(deep_model, test))
    deep_path = save_deep_model(deep_model)
    print(f"Đã lưu mô hình học sâu: {deep_path}")
    print("-" * 72)

    ensemble = EnsembleScamDetector(lr_model, deep_model)
    print("SO SÁNH TRÊN TẬP KIỂM TRA (ngưỡng phân loại 0,5 | ngưỡng cảnh báo 0,40)")
    for name, model in [
        ("Logistic Regression", lr_model),
        ("MLP học sâu", deep_model),
        ("Kết hợp LR + MLP", ensemble),
    ]:
        row = summary_row(name, model, test)
        print(f"- {row[0]}")
        print(f"    @0,5 : {row[1]}")
        print(f"    @0,40: {row[2]}")
    print("-" * 72)
    print("Lưu ý: dữ liệu giả lập nên kết quả chỉ mang tính minh họa.")
    print('Dùng thử: python predict.py --text "Nội dung cần kiểm tra"')
    print("=" * 72)


if __name__ == "__main__":
    main()
