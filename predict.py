# -*- coding: utf-8 -*-
"""Dự đoán nguy cơ lừa đảo cho một tin nhắn hoặc nội dung trực tuyến.

Cách chạy:
    python predict.py --text "Nội dung cần kiểm tra"
    python predict.py --text "Nội dung..." --channel online_post
    python predict.py --model deep --text "..."      # MLP học sâu
    python predict.py --model ensemble --text "..."  # trung bình LR + MLP
    python predict.py --gemini --text "..."          # kèm nhận xét Gemini (nếu có API key)
    python predict.py                                # nhập trực tiếp từ bàn phím

Cần chạy train.py trước để có mô hình trong models/.
"""

import argparse
import os
import sys

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from scam_detector import REASON_TEXT, STRONG_SIGNALS, load_model, predict_message

CHANNELS = ["sms", "online_post", "online_comment", "online_listing"]
MODELS = ["lr", "deep", "ensemble"]


def load_selected_model(name):
    lr_model = load_model()
    if name == "lr":
        return lr_model
    from deep_detector import EnsembleScamDetector, load_deep_model

    deep_model = load_deep_model()
    if name == "deep":
        return deep_model
    return EnsembleScamDetector(lr_model, deep_model)


def print_result(text: str, channel: str, result: dict, ai: dict = None) -> None:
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
    elif any(signal in STRONG_SIGNALS for signal in result["signals"]):
        print("  -> Không đủ nguy cơ để cảnh báo, nhưng có tín hiệu cần kiểm chứng:")
        for signal in result["signals"]:
            if signal in STRONG_SIGNALS:
                print(f"     - {REASON_TEXT.get(signal, signal)}")
    else:
        print("  -> Không phát hiện dấu hiệu rủi ro nổi bật.")
    if ai is not None:
        if ai.get("ok"):
            print(f"  -> Nhận xét Gemini ({ai.get('model')}): mức {ai.get('risk')}")
            if ai.get("summary"):
                print(f"     {ai['summary']}")
            for item in ai.get("advice") or []:
                print(f"     - {item}")
        elif ai.get("note"):
            print(f"  -> Gemini: {ai['note']}")
    print("-" * 64)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Dự đoán nguy cơ lừa đảo cho một nội dung."
    )
    parser.add_argument("--text", help="Nội dung cần kiểm tra")
    parser.add_argument("--channel", default="sms", choices=CHANNELS)
    parser.add_argument("--model", default="lr", choices=MODELS, help="Mô hình cục bộ sử dụng")
    parser.add_argument("--gemini", action="store_true", help="Gọi Gemini để nhận xét thêm")
    args = parser.parse_args()

    model = load_selected_model(args.model)
    text = args.text
    if not text:
        try:
            text = input("Nhập nội dung cần kiểm tra: ").strip()
        except EOFError:
            return
    if not text:
        print("Chưa nhập nội dung.")
        return
    result = predict_message(model, text)
    ai = None
    if args.gemini:
        from gemini_advisor import analyze_with_gemini

        ai = analyze_with_gemini(text, result)
    print_result(text, args.channel, result, ai)


if __name__ == "__main__":
    main()
