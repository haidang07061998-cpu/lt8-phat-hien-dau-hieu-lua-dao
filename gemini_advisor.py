# -*- coding: utf-8 -*-
"""Tích hợp Google Gemini API để nhận xét nội dung (lớp bổ trợ, tùy chọn).

Cấu hình: đặt GEMINI_API_KEY trong biến môi trường hoặc tệp .env cùng thư mục.
Không có khóa -> bỏ qua, ứng dụng vẫn chạy bằng phân tích cục bộ.
Không bao giờ in khóa ra log hay gửi khóa xuống trình duyệt.
"""

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_TEXT_FOR_AI = 2000
TIMEOUT_SECONDS = 20

RISK_LABELS = {"CAO", "TRUNG BÌNH", "THẤP"}


def load_dotenv(path=None):
    """Đọc đơn giản tệp .env dạng KEY=VALUE (không ghi đè biến môi trường đã có)."""
    path = Path(path) if path else ROOT / ".env"
    if not path.is_file():
        return
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except OSError:
        pass


def get_config():
    load_dotenv()
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    base_url = os.environ.get("GEMINI_API_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    return key, model, base_url


def is_enabled():
    return bool(get_config()[0])


def build_prompt(text, local_result):
    reasons = "; ".join(local_result.get("reasons") or []) or "không có"
    signals = ", ".join(local_result.get("signals") or []) or "không có"
    snippet = text[:MAX_TEXT_FOR_AI]
    return (
        "Bạn là trợ lý hỗ trợ cảnh báo lừa đảo trực tuyến tại Việt Nam. "
        "Hãy đánh giá độc lập nội dung dưới đây và trả về DUY NHẤT một đối tượng JSON "
        'theo cấu trúc: {"muc_rui_ro": "CAO" | "TRUNG BÌNH" | "THẤP", '
        '"nhan_xet": "<1-3 câu giải thích ngắn gọn>", '
        '"loi_khuyen": ["<lời khuyên 1>", "<lời khuyên 2>"]}.\n\n'
        f"Nội dung cần đánh giá:\n\"\"\"\n{snippet}\n\"\"\"\n\n"
        "Kết quả phân tích cục bộ (chỉ để tham khảo, có thể sai):\n"
        f"- Mức cảnh báo: {local_result.get('level', 'không rõ')}\n"
        f"- Xác suất lừa đảo: {float(local_result.get('probability', 0.0)):.2f}\n"
        f"- Tín hiệu luật: {signals}\n"
        f"- Lý do: {reasons}\n\n"
        "Lưu ý: chỉ tư vấn, không khẳng định pháp lý; không tự động chặn nội dung. "
        "Nếu nội dung có dấu hiệu yêu cầu OTP, mật khẩu, chuyển tiền, đặt cọc, hãy nêu rõ rủi ro."
    )


def _extract_text(payload):
    candidates = payload.get("candidates") or []
    if not candidates:
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    # Bỏ qua các phần "suy nghĩ" (thought=True) nếu mô hình có trả kèm
    return "".join(part.get("text", "") for part in parts if not part.get("thought")).strip()


def parse_response(raw_text):
    """Tách JSON từ câu trả lời của Gemini, chịu được khối ```json ... ```."""
    text = (raw_text or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines:
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    data = None
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        data = None
    if not isinstance(data, dict):
        # Quét từng dấu "{" và giải mã từng đối tượng JSON: chịu được chữ dẫn/giải thích
        # thừa hoặc nhiều khối JSON; ưu tiên đối tượng có "muc_rui_ro" hợp lệ.
        expected = ("muc_rui_ro", "nhan_xet", "loi_khuyen")
        decoder = json.JSONDecoder()
        first_dict = None
        candidate = None
        idx = text.find("{")
        while idx != -1:
            try:
                obj, _ = decoder.raw_decode(text[idx:])
            except ValueError:
                obj = None
            if isinstance(obj, dict):
                if first_dict is None:
                    first_dict = obj
                if candidate is None and any(k in obj for k in expected):
                    candidate = obj
                if str(obj.get("muc_rui_ro", "")).strip().upper() in RISK_LABELS:
                    data = obj
                    break
            idx = text.find("{", idx + 1)
        if not isinstance(data, dict):
            data = candidate if candidate is not None else first_dict
    if not isinstance(data, dict):
        return {"risk": "KHÔNG XÁC ĐỊNH", "summary": text[:500], "advice": []}
    risk = str(data.get("muc_rui_ro", "")).strip().upper()
    if risk not in RISK_LABELS:
        risk = "KHÔNG XÁC ĐỊNH"
    summary = str(data.get("nhan_xet", "")).strip()
    advice_raw = data.get("loi_khuyen", [])
    if isinstance(advice_raw, str):
        advice = [advice_raw] if advice_raw.strip() else []
    elif isinstance(advice_raw, list):
        advice = [str(item).strip() for item in advice_raw if str(item).strip()]
    else:
        advice = []
    return {"risk": risk, "summary": summary, "advice": advice[:3]}


def analyze_with_gemini(text, local_result, timeout=TIMEOUT_SECONDS):
    """Gọi Gemini để nhận xét nội dung. Không bao giờ ném lỗi ra ngoài."""
    key, model, base_url = get_config()
    if not key:
        return {
            "enabled": False,
            "ok": False,
            "provider": "Google Gemini",
            "model": model,
            "note": "Chưa cấu hình GEMINI_API_KEY nên bỏ qua nhận xét AI.",
        }
    url = f"{base_url.rstrip('/')}/{model}:generateContent"
    body = {
        "contents": [{"role": "user", "parts": [{"text": build_prompt(text, local_result)}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 512,
            "responseMimeType": "application/json",
        },
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return {
            "enabled": True, "ok": False, "provider": "Google Gemini", "model": model,
            "note": f"Gemini trả về lỗi HTTP {exc.code}; bỏ qua nhận xét AI.",
        }
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return {
            "enabled": True, "ok": False, "provider": "Google Gemini", "model": model,
            "note": "Không kết nối được Gemini (mạng hoặc quá thời gian chờ); bỏ qua nhận xét AI.",
        }
    try:
        raw_text = _extract_text(payload)
        parsed = parse_response(raw_text)
    except (KeyError, TypeError, ValueError):
        return {
            "enabled": True, "ok": False, "provider": "Google Gemini", "model": model,
            "note": "Phản hồi Gemini không đúng định dạng; bỏ qua nhận xét AI.",
        }
    return {
        "enabled": True,
        "ok": True,
        "provider": "Google Gemini",
        "model": model,
        "risk": parsed["risk"],
        "summary": parsed["summary"],
        "advice": parsed["advice"],
        "note": "Nhận xét do mô hình AI tạo, chỉ mang tính tham khảo.",
    }
