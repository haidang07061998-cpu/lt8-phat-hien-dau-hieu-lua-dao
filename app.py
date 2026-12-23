# -*- coding: utf-8 -*-
"""Server localhost cho giao diện phát hiện dấu hiệu lừa đảo.

Cách chạy:
    python app.py
    python app.py --port 8080

Sau đó mở trình duyệt tại http://127.0.0.1:8000
Tùy chọn: đặt GEMINI_API_KEY trong biến môi trường hoặc tệp .env để bật nhận xét Gemini.
"""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from gemini_advisor import analyze_with_gemini, is_enabled
from scam_detector import (
    REASON_TEXT,
    STRONG_SIGNALS,
    load_model,
    predict_message,
    warning_level,
)

ROOT_DIR = Path(__file__).resolve().parent
WEB_DIR = ROOT_DIR / "web"
MAX_TEXT_LENGTH = 4000
MAX_BODY_BYTES = 64_000
CHANNELS = {"sms", "online_post", "online_comment", "online_listing"}
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/logo-cong-an.png": ("logo-cong-an.png", "image/png"),
    "/logo-hoc-vien.png": ("logo-hoc-vien.png", "image/png"),
    "/hoc-vien-an-ninh.jpg": ("hoc-vien-an-ninh.jpg", "image/jpeg"),
    "/banner-tieu-de.png": ("banner-tieu-de.png", "image/png"),
    "/dong-son-drum.svg": ("dong-son-drum.svg", "image/svg+xml"),
}
DISCLAIMER = "Kết quả chỉ mang tính hỗ trợ cảnh báo, không thay thế kiểm chứng thực tế."
CAUTION_NOTE = "Không đủ nguy cơ để cảnh báo, nhưng có tín hiệu cần kiểm chứng:"
SAFE_NOTE = "Không phát hiện dấu hiệu rủi ro nổi bật."
MODEL_NOTE = (
    "Mô hình đánh giá nội dung có nguy cơ dựa trên cách diễn đạt; "
    "chưa khớp luật tín hiệu cụ thể. Hãy kiểm chứng nội dung."
)


def analyze_text(model, text, channel, deep_model=None):
    """Kiểm tra dữ liệu đầu vào và trả về kết quả phân tích dạng JSON."""
    if not isinstance(text, str):
        raise ValueError("Nội dung không hợp lệ.")
    text = text.strip()
    if not text:
        raise ValueError("Vui lòng nhập nội dung cần kiểm tra.")
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"Nội dung quá dài (tối đa {MAX_TEXT_LENGTH} ký tự).")
    if channel not in CHANNELS:
        raise ValueError("Kênh nội dung không hợp lệ.")

    result = predict_message(model, text)
    signals = result["signals"]
    strong_signals = [signal for signal in signals if signal in STRONG_SIGNALS]
    reasons = list(result["reasons"])

    if result["level"] != "AN TOÀN":
        is_caution = False
        note = "" if reasons else MODEL_NOTE
    elif strong_signals:
        is_caution = True
        reasons = [REASON_TEXT.get(signal, signal) for signal in strong_signals[:4]]
        note = CAUTION_NOTE
    else:
        is_caution = False
        reasons = []
        note = SAFE_NOTE

    deep = {"available": False}
    if deep_model is not None:
        deep_prob = float(deep_model.predict_proba([text])[0][1])
        deep_level = warning_level(deep_prob)
        deep = {
            "available": True,
            "probability": round(deep_prob, 4),
            "level": deep_level,
            "agrees": deep_level == result["level"],
        }

    ai_result = analyze_with_gemini(
        text,
        {
            "level": result["level"],
            "probability": result["probability"],
            "signals": signals,
            "reasons": reasons,
        },
    )

    return {
        "channel": channel,
        "level": result["level"],
        "probability": round(float(result["probability"]), 4),
        "signals": signals,
        "reasons": reasons,
        "note": note,
        "is_caution": is_caution,
        "disclaimer": DISCLAIMER,
        "dl": deep,
        "ai": ai_result,
    }


class AppHandler(BaseHTTPRequestHandler):
    model = None
    deep_model = None
    server_version = "ScamWarningLocal/2.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, status, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False)
        self._send(status, body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self._send_json(200, {
                "status": "ok",
                "model_loaded": self.model is not None,
                "deep_model_loaded": self.deep_model is not None,
                "gemini_enabled": is_enabled(),
            })
            return
        if path in STATIC_FILES:
            filename, content_type = STATIC_FILES[path]
            target = WEB_DIR / filename
            if target.is_file():
                self._send(200, target.read_bytes(), content_type)
                return
        self._send_json(404, {"error": "Không tìm thấy tài nguyên."})

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/predict":
            self._send_json(404, {"error": "Không tìm thấy API."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(400, {"error": "Dữ liệu gửi lên không hợp lệ."})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send_json(400, {"error": "Dữ liệu JSON không hợp lệ."})
            return
        if not isinstance(payload, dict):
            self._send_json(400, {"error": "Dữ liệu gửi lên không hợp lệ."})
            return
        text = payload.get("text", "")
        channel = payload.get("channel", "sms")
        try:
            result = analyze_text(self.model, text, channel, self.deep_model)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return
        except Exception:
            self._send_json(500, {"error": "Có lỗi xảy ra khi phân tích. Vui lòng thử lại."})
            return
        self._send_json(200, result)


def main():
    parser = argparse.ArgumentParser(description="Chạy giao diện web localhost.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if not (WEB_DIR / "index.html").is_file():
        print("Không tìm thấy thư mục web/. Hãy chạy lệnh từ thư mục gốc của dự án.")
        return 1
    try:
        model = load_model()
    except (FileNotFoundError, OSError) as exc:
        print(exc)
        return 1

    deep_model = None
    try:
        from deep_detector import load_deep_model

        deep_model = load_deep_model()
        print("Đã tải mô hình học sâu MLP (models/deep_model.weights.h5).")
    except Exception:
        print("Chưa có mô hình học sâu MLP (chạy 'python train.py' để tạo). Bỏ qua lớp MLP.")

    AppHandler.model = model
    AppHandler.deep_model = deep_model
    print("Nhận xét Gemini:", "BẬT" if is_enabled() else "TẮT (chưa cấu hình GEMINI_API_KEY)")

    server = ThreadingHTTPServer((args.host, args.port), AppHandler)
    print(f"Đang chạy tại http://{args.host}:{args.port} (Ctrl+C để dừng)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
