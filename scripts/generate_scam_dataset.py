# -*- coding: utf-8 -*-
"""
Sinh dataset giả lập (synthetic) cho bài toán phát hiện tin nhắn/nội dung lừa đảo tiếng Việt.

- Không dùng PII thật: mọi số điện thoại / tài khoản / tiền / OTP đều là placeholder hoặc giá trị giả.
- Mọi đường dẫn dùng tên miền dành riêng ".example" (không truy cập được), chỉ phục vụ huấn luyện/đồng hồ.
- Dùng cho mục đích phòng chống lừa đảo / học tập.
"""

import csv
import random
import re
import sys
import unicodedata
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BANKS = ["ngân hàng ABC", "ngân hàng XYZ", "Ngân hàng TMCP An Phát"]
AUTHORITIES = ["Cơ quan công an", "Cục Thuế", "Viện Kiểm sát", "Cơ quan chức năng"]
AMOUNTS = ["2.500.000 đồng", "5.000.000 đồng", "12.000.000 đồng", "50.000.000 đồng", "100.000.000 đồng"]
TIMES = ["15 phút", "30 phút", "2 giờ", "24 giờ"]
PERCENTS = ["15%", "20%", "30%", "50%"]
BRANDS = ["điện lực", "nhà mạng", "bưu điện"]
LINKS = [
    "https://xac-thuc-nganhang.example/otp",
    "https://nhantien-hoantien.example/claim",
    "https://kiem-tra-donhang.example/pay",
    "https://dang-ky-vay.example/ho-so",
    "https://dau-tu-sinhloi.example/register",
    "https://cai-dat-ung-dung.example/app",
    "https://giay-to-tuy-than.example/cccd",
]
LINKS_BY_TYPE = {
    "fake_authority": ["https://co-quan-xac-minh.example/khai-bao", "https://giay-to-tuy-than.example/cccd"],
    "bank_account": ["https://xac-thuc-nganhang.example/otp", "https://khoa-tai-khoan.example/login"],
    "delivery": ["https://kiem-tra-donhang.example/pay", "https://xac-nhan-giaohang.example/fee"],
    "job_scam": ["https://tuyen-dung-online.example/apply", "https://chot-don.example/dang-ky"],
    "investment": ["https://dau-tu-sinhloi.example/register", "https://keno-noibo.example/join"],
    "loan_scam": ["https://dang-ky-vay.example/ho-so", "https://giai-ngan-nhanh.example/apply"],
    "prize_lottery": ["https://trung-thuong.example/nhan-qua", "https://tri-an-khachhang.example/claim"],
    "impersonation_relative": ["https://tai-khoan-nhan-tien.example/claim"],
    "booking": ["https://dat-phong.example/xac-nhan", "https://dat-ban.example/coc"],
    "malicious_app": ["https://cai-dat-ung-dung.example/app", "https://cap-nhat-ung-dung.example/apk"],
    "charity": ["https://quy-tu-thien.example/ung-ho", "https://keu-goi-ung-ho.example/donate"],
    "account_error": ["https://hoan-tien-giao-dich.example/claim", "https://xac-thuc-tai-khoan.example/otp"],
    "cccd_verification": ["https://giay-to-tuy-than.example/cccd", "https://dich-vu-cong.example/dinh-danh"],
    "recruitment": ["https://tuyen-sinh.example/dang-ky", "https://khoa-hoc.example/nop-phi"],
    "recovery_scam": ["https://lay-lai-tien.example/ho-so", "https://hoan-tien-treo.example/claim"],
    "utility_brand": ["https://thanh-toan-dien.example/hoa-don", "https://khoa-sim.example/xac-thuc"],
    "fake_listing": ["https://shop-gia-re.example/dat-hang", "https://thanh-ly.example/chot-don"],
    "rental_scam": ["https://nha-gia-re.example/dat-coc", "https://thue-phong.example/xac-nhan"],
}

# ---------------------------------------------------------------------------
# Sinh mẫu lừa đảo
# Mỗi phần tử: (scam_type, template, signals)
# ---------------------------------------------------------------------------
SCAM_TEMPLATES = [
    # 1. Giả danh cơ quan chức năng
    ("fake_authority",
     "Thông báo từ {authority}: Ông/Bà đang liên quan đến vụ án {case}. Vui lòng liên hệ số [PHONE] trong vòng {time} để làm việc, nếu không sẽ bị khởi tố.",
     ["impersonation", "authority_claim", "urgency", "threat", "request_transfer"]),
    ("fake_authority",
     "{authority} yêu cầu bạn cung cấp CCCD, số tài khoản và mã OTP ngay hôm nay để xác minh. Truy cập {link} để khai báo trong {time}.",
     ["impersonation", "authority_claim", "credential_request", "otp_request", "suspicious_link", "urgency"]),
    ("fake_authority",
     "Bạn có khoản nợ thuế {amount} chưa thanh toán. Nộp gấp trong {time} để tránh bị phong tỏa tài sản. Chuyển tiền vào tài khoản [BANK_ACC].",
     ["impersonation", "authority_claim", "urgency", "threat", "request_transfer"]),
    # 2. Giả danh ngân hàng / khóa tài khoản
    ("bank_account",
     "{bank} thông báo tài khoản của bạn có giao dịch bất thường {amount}. Truy cập {link} và nhập mã OTP để khóa giao dịch trong {time}.",
     ["impersonation", "urgency", "account_threat", "otp_request", "suspicious_link"]),
    ("bank_account",
     "Tai khoan {bank} cua ban sap bi khoa. Vui long xac thuc danh tinh tai {link} trong {time} de khong mat quyen su dung.",
     ["impersonation", "urgency", "account_threat", "credential_request", "suspicious_link"]),
    ("bank_account",
     "{bank}: Có yêu cầu rút tiền lạ từ thiết bị không xác định. Xác nhận ngay tại {link}, nhập mật khẩu và OTP.",
     ["impersonation", "account_threat", "credential_request", "otp_request", "suspicious_link"]),
    # 3. Lừa đảo giao hàng
    ("delivery",
     "Bạn có đơn hàng chưa thanh toán phí giao {amount}. Vui lòng chuyển tiền hoặc truy cập {link} trong {time} nếu không đơn sẽ bị hủy.",
     ["urgency", "threat", "request_transfer", "suspicious_link"]),
    ("delivery",
     "Shipper báo không liên lạc được, yêu cầu bấm {link} để xác nhận địa chỉ và chuyển khoản {amount} phí phát lại.",
     ["delivery_lure", "request_transfer", "credential_request", "suspicious_link"]),
    ("delivery",
     "Bưu điện thông báo kiện hàng của bạn đang bị giữ do thiếu phí {amount}. Thanh toán tại {link} ngay hôm nay.",
     ["delivery_lure", "urgency", "request_transfer", "suspicious_link"]),
    # 4. Lừa đảo việc làm
    ("job_scam",
     "Tuyển cộng tác viên chốt đơn online, việc nhẹ lương {amount}/ngày, làm tại nhà. Liên hệ [PHONE] hoặc {link} để đăng ký ngay.",
     ["job_lure", "financial_lure", "urgency", "suspicious_link"]),
    ("job_scam",
     "Mình có việc làm thêm nhẹ, chỉ cần đặt đơn ảo là nhận hoa hồng {amount}. Đăng ký tại {link}, cọc trước {amount}.",
     ["job_lure", "financial_lure", "advance_fee", "suspicious_link"]),
    ("job_scam",
     "Cần tuyển nhân viên xử lý đơn hàng, thu nhập {amount}/tháng, không cần kinh nghiệm. Nhắn Zalo [PHONE] để nhận việc.",
     ["job_lure", "financial_lure", "urgency"]),
    # 5. Lừa đảo đầu tư
    ("investment",
     "Cơ hội đầu tư sinh lời {percent} trong {time}, không rủi ro. Đăng ký tại {link} để được tư vấn viên hỗ trợ.",
     ["financial_lure", "high_return", "suspicious_link"]),
    ("investment",
     "Nhóm đầu tư nội bộ chia sẻ kèo tiền ảo lợi nhuận {percent}, vốn tối thiểu {amount}. Tham gia tại {link} ngay hôm nay.",
     ["financial_lure", "high_return", "suspicious_link", "urgency"]),
    ("investment",
     "Sàn đầu tư cam kết hoàn vốn và lãi {percent} mỗi tháng. Nạp {amount} vào tài khoản [BANK_ACC] để bắt đầu.",
     ["financial_lure", "high_return", "request_transfer"]),
    # 6. Lừa đảo vay vốn
    ("loan_scam",
     "Vay tiền nhanh {amount}, giải ngân trong {time}, không cần thế chấp, không kiểm tra tín dụng. Đăng ký tại {link}.",
     ["financial_lure", "urgency", "suspicious_link"]),
    ("loan_scam",
     "Bạn đủ điều kiện nhận khoản vay ưu đãi {amount}. Đóng phí hồ sơ {amount} vào [BANK_ACC] để giải ngân trong {time}.",
     ["financial_lure", "advance_fee", "request_transfer", "urgency"]),
    ("loan_scam",
     "Hỗ trợ vay vốn lãi suất 0%, hồ sơ chỉ cần CCCD và mã OTP. Truy cập {link} ngay.",
     ["financial_lure", "identity_request", "otp_request", "suspicious_link"]),
    # 7. Trúng thưởng
    ("prize_lottery",
     "Chúc mừng bạn đã trúng thưởng {amount} từ chương trình tri ân. Nhận thưởng tại {link} trong {time}.",
     ["prize_lure", "financial_lure", "urgency", "suspicious_link"]),
    ("prize_lottery",
     "Bạn là người may mắn nhận quà tri ân {amount}. Đóng phí vận chuyển {amount} vào [BANK_ACC] để nhận quà.",
     ["prize_lure", "advance_fee", "request_transfer"]),
    ("prize_lottery",
     "Thông báo trúng thưởng xe máy trị giá {amount}. Cung cấp CCCD và mã OTP tại {link} để xác nhận.",
     ["prize_lure", "identity_request", "otp_request", "suspicious_link"]),
    # 8. Mạo danh người thân
    ("impersonation_relative",
     "Mẹ đây, mẹ vừa làm mất điện thoại, đang dùng số tạm [PHONE]. Con chuyển gấp {amount} vào tài khoản [BANK_ACC] giúp mẹ nhé.",
     ["impersonation", "urgency", "request_transfer"]),
    ("impersonation_relative",
     "Anh đang gặp việc gấp, cần {amount} để xử lý, chuyển vào [BANK_ACC] này nhé, đừng gọi số cũ.",
     ["impersonation", "urgency", "request_transfer", "secrecy_request"]),
    ("impersonation_relative",
     "Cô đây, chú bị tai nạn đang cấp cứu, cần gấp {amount} chuyển vào [BANK_ACC] trong {time}.",
     ["impersonation", "urgency", "request_transfer", "threat"]),
    # 9. Đặt phòng / đặt bàn
    ("booking",
     "Đặt phòng khách sạn của bạn bị lỗi hệ thống. Vui lòng thanh toán lại {amount} tại {link} để giữ phòng trong {time}.",
     ["booking_lure", "urgency", "request_transfer", "suspicious_link"]),
    ("booking",
     "Nhà hàng thông báo bàn đặt của bạn cần xác nhận trước {time}. Chuyển tiền cọc {amount} vào [BANK_ACC] để không bị hủy.",
     ["booking_lure", "urgency", "request_transfer"]),
    ("booking",
     "Đơn đặt tour của bạn cần bổ sung phí {amount}. Thanh toán tại {link} ngay hôm nay.",
     ["booking_lure", "request_transfer", "suspicious_link"]),
    # 10. Cài ứng dụng độc hại
    ("malicious_app",
     "Bạn cần cài ứng dụng hỗ trợ để nhận hoàn tiền. Tải file APK tại {link} và cấp quyền trợ năng ngay.",
     ["malicious_app", "financial_lure", "suspicious_link"]),
    ("malicious_app",
     "Cập nhật ứng dụng ngân hàng khẩn cấp theo đường dẫn {link}, cài đặt và đăng nhập để bảo vệ tài khoản.",
     ["malicious_app", "impersonation", "urgency", "credential_request", "suspicious_link"]),
    ("malicious_app",
     "Tải ứng dụng dịch vụ công giả lập tại {link} để xác nhận CCCD, sau đó nhập mã OTP.",
     ["malicious_app", "identity_request", "otp_request", "suspicious_link"]),
    # 11. Từ thiện
    ("charity",
     "Chúng tôi đang quyên góp hỗ trợ trẻ em vùng lũ. Vui lòng chuyển {amount} vào [BANK_ACC] trước {time} để giúp các em kịp thời.",
     ["charity_lure", "urgency", "request_transfer"]),
    ("charity",
     "Kêu gọi ủng hộ bệnh nhân nguy kịch, mọi đóng góp xin gửi vào [BANK_ACC]. Liên hệ [PHONE] để xác nhận.",
     ["charity_lure", "request_transfer"]),
    ("charity",
     "Quỹ từ thiện xin chào, bạn có thể ủng hộ {amount} qua đường dẫn {link} để nhận chứng nhận tri ân.",
     ["charity_lure", "request_transfer", "suspicious_link"]),
    # 12. Báo lỗi tài khoản / hoàn tiền
    ("account_error",
     "Tài khoản của bạn bị trừ nhầm {amount}. Vui lòng nhập thông tin thẻ và OTP tại {link} để được hoàn tiền trong {time}.",
     ["account_threat", "credential_request", "otp_request", "suspicious_link", "urgency"]),
    ("account_error",
     "Giao dịch chuyển tiền của bạn bị lỗi. Xác nhận lại tài khoản và mã OTP tại {link} để nhận lại tiền.",
     ["account_threat", "credential_request", "otp_request", "suspicious_link"]),
    ("account_error",
     "Hệ thống báo lỗi tài khoản, cần xác thực lại danh tính. Gọi [PHONE] gấp trong {time}.",
     ["account_threat", "urgency", "credential_request"]),
    # 13. Định danh CCCD
    ("cccd_verification",
     "Theo quy định mới, bạn phải cập nhật CCCD gắn chip tại {link} trước {time}, nếu không sẽ bị khóa tài khoản ngân hàng.",
     ["impersonation", "authority_claim", "identity_request", "urgency", "threat", "suspicious_link"]),
    ("cccd_verification",
     "Dịch vụ công thông báo hồ sơ định danh của bạn chưa hoàn tất. Cung cấp ảnh CCCD và OTP tại {link} ngay.",
     ["impersonation", "authority_claim", "identity_request", "otp_request", "suspicious_link"]),
    ("cccd_verification",
     "Yêu cầu xác minh CCCD để nhận trợ cấp {amount}. Nhập thông tin tại {link} trong {time}.",
     ["impersonation", "identity_request", "financial_lure", "urgency", "suspicious_link"]),
    # 14. Tuyển sinh / đào tạo
    ("recruitment",
     "Trường đại học thông báo bạn trúng tuyển hệ đào tạo từ xa, cần đóng học phí {amount} trong {time} để giữ suất. Chuyển vào [BANK_ACC].",
     ["recruitment_lure", "urgency", "request_transfer"]),
    ("recruitment",
     "Tuyển sinh lớp học cấp tốc, cam kết có việc làm lương {amount}/tháng, đóng phí giữ chỗ {amount} ngay hôm nay.",
     ["recruitment_lure", "financial_lure", "advance_fee"]),
    ("recruitment",
     "Bạn được mời tham gia khóa đào tạo miễn phí, chỉ cần nộp phí tài liệu {amount} tại {link}.",
     ["recruitment_lure", "advance_fee", "suspicious_link"]),
    # 15. Lấy lại tiền bị lừa
    ("recovery_scam",
     "Chúng tôi chuyên lấy lại tiền bị lừa đảo, cam kết hoàn tiền trong {time}. Nộp phí dịch vụ {amount} tại {link} để bắt đầu.",
     ["recovery_lure", "financial_lure", "advance_fee", "suspicious_link"]),
    ("recovery_scam",
     "Bạn đã từng bị lừa mất {amount}? Liên hệ [PHONE] để được hỗ trợ thu hồi, chỉ cần đóng phí hồ sơ {amount}.",
     ["recovery_lure", "advance_fee"]),
    ("recovery_scam",
     "Dịch vụ hoàn tiền treo: cung cấp mã OTP và thông tin ngân hàng tại {link} để xử lý trong {time}.",
     ["recovery_lure", "credential_request", "otp_request", "suspicious_link", "urgency"]),
    # 16. Giả danh điện lực / nhà mạng / bưu điện
    ("utility_brand",
     "Điện lực thông báo hóa đơn điện chưa thanh toán {amount}. Nếu không thanh toán trong {time}, điện sẽ bị cắt. Truy cập {link}.",
     ["impersonation", "urgency", "threat", "request_transfer", "suspicious_link"]),
    ("utility_brand",
     "Nhà mạng thông báo tài khoản điện thoại của bạn sẽ bị khóa SIM trong {time} do chưa xác thực thông tin. Cập nhật tại {link} ngay.",
     ["impersonation", "urgency", "threat", "identity_request", "suspicious_link"]),
    ("utility_brand",
     "Đơn vị cung cấp dịch vụ yêu cầu thanh toán phí bảo trì {amount} vào [BANK_ACC] để tiếp tục cung cấp dịch vụ.",
     ["impersonation", "request_transfer", "urgency"]),
    # Bổ sung: lừa đảo không có link / không dùng từ khóa quá lộ
    ("fake_authority",
     "Tôi là cán bộ điều tra đang phụ trách hồ sơ của anh/chị. Để tránh bị tạm giữ, anh/chị cần chuyển ngay {amount} tiền bảo lãnh vào tài khoản [BANK_ACC] trong {time}.",
     ["impersonation", "authority_claim", "urgency", "threat", "request_transfer"]),
    ("bank_account",
     "Nhân viên {bank} gọi xác minh giao dịch bất thường. Anh/chị vui lòng đọc mã OTP vừa nhận để chúng tôi khóa giao dịch ngay.",
     ["impersonation", "account_threat", "otp_request", "urgency"]),
    ("job_scam",
     "Tuyển người xử lý đơn hàng tại nhà, thu nhập {amount}/ngày. Chỉ cần nộp phí hồ sơ {amount} qua [BANK_ACC] để nhận việc.",
     ["job_lure", "financial_lure", "advance_fee", "request_transfer"]),
    ("prize_lottery",
     "Chúc mừng anh/chị trúng thưởng {amount}. Liên hệ Zalo [PHONE] trong {time} để làm thủ tục nhận quà, không cần đến nơi.",
     ["prize_lure", "financial_lure", "urgency", "off_platform_contact"]),
    ("impersonation_relative",
     "Bố đây, điện thoại bố hỏng nên mượn số này. Con chuyển gấp {amount} vào tài khoản [BANK_ACC] giúp bố, đừng gọi lại số cũ.",
     ["impersonation", "urgency", "request_transfer", "secrecy_request"]),
    ("delivery",
     "Shipper báo đơn hàng của anh/chị bị thiếu phí giao {amount}. Anh/chị chuyển khoản vào [BANK_ACC] để được giao trong {time}.",
     ["delivery_lure", "request_transfer", "urgency"]),
    ("investment",
     "Nhóm đầu tư bên mình cam kết lãi {percent} mỗi tháng, bao lỗ. Anh/chị chuyển vốn {amount} vào [BANK_ACC] để vào nhóm kín.",
     ["financial_lure", "high_return", "request_transfer", "off_platform_contact"]),
    ("account_error",
     "Giao dịch chuyển tiền của anh/chị đang bị treo. Cung cấp mã OTP và số thẻ để bộ phận kỹ thuật hoàn tiền trong {time}.",
     ["account_threat", "credential_request", "otp_request", "urgency"]),
    # Bổ sung: mẫu lừa đảo "mềm" hơn, không link, ít từ khóa mạnh, câu chữ đời thường
    ("bank_account",
     "{bank} xin thông báo: tài khoản của quý khách đang có giao dịch chờ xác minh {amount}. Nhân viên sẽ gọi điện để hướng dẫn, quý khách vui lòng đọc mã OTP vừa nhận để hoàn tất.",
     ["impersonation", "account_threat", "otp_request"]),
    ("impersonation_relative",
     "Con ơi mẹ đang ở bệnh viện, cần đóng viện phí gấp {amount}. Con chuyển vào tài khoản [BANK_ACC] giúp mẹ nha, gọi số này không được.",
     ["impersonation", "urgency", "request_transfer"]),
    ("delivery",
     "Bưu tá bên em đang giao kiện hàng [ORDER_ID] nhưng chưa thu được phí {amount}. Anh/chị chuyển giúp em vào [BANK_ACC] để em giao tiếp trong hôm nay nhé.",
     ["delivery_lure", "request_transfer", "urgency"]),
    ("job_scam",
     "Cần 5 bạn làm online, mỗi ngày 1-2 tiếng, thu nhập {amount}. Không cần kinh nghiệm, có người hướng dẫn. Quan tâm ib Zalo [PHONE] nha.",
     ["job_lure", "financial_lure", "off_platform_contact"]),
    ("investment",
     "Mình đang đầu tư một kênh nhỏ, tháng nào cũng có lãi {percent}. Bạn nào muốn cùng làm thì nhắn Zalo [PHONE], mình chỉ cách, vốn bao nhiêu cũng được.",
     ["financial_lure", "high_return", "off_platform_contact"]),
    ("loan_scam",
     "Bên em hỗ trợ vay không cần chứng minh thu nhập, chỉ cần CCCD, duyệt trong ngày. Anh/chị để lại số điện thoại hoặc ib Zalo [PHONE] để được tư vấn.",
     ["financial_lure", "identity_request", "off_platform_contact"]),
    ("prize_lottery",
     "Chúc mừng anh/chị may mắn nhận phần quà trị giá {amount} từ chương trình tri ân khách hàng. Vui lòng gọi [PHONE] để làm thủ tục, phí vận chuyển {amount} chuyển trước qua [BANK_ACC].",
     ["prize_lure", "financial_lure", "advance_fee", "request_transfer"]),
    ("charity",
     "Xin mọi người giúp đỡ hoàn cảnh bé nhà em đang nằm viện. Mọi khoản ủng hộ xin gửi về tài khoản [BANK_ACC], em xin cảm tạ.",
     ["charity_lure", "request_transfer"]),
    ("fake_authority",
     "Anh/chị là chủ hộ kinh doanh đúng không ạ? Bên thuế cần bổ sung hồ sơ, anh/chị kết bạn Zalo [PHONE] để em gửi danh sách giấy tờ cần nộp nha.",
     ["impersonation", "authority_claim", "off_platform_contact"]),
]

# ---------------------------------------------------------------------------
# Sinh mẫu hợp lệ (hard negatives) - nhãn 0
# ---------------------------------------------------------------------------
LEGIT_TEMPLATES = [
    ("legit_bank",
     "{bank}: Giao dịch {amount} tại cửa hàng ABC lúc [TIME] ngày [DATE]. Nếu không phải bạn, vui lòng gọi hotline chính thức trên ứng dụng. Không chia sẻ mã OTP cho bất kỳ ai."),
    ("legit_bank",
     "Thông báo biến động số dư: tài khoản của bạn vừa nhận {amount}. Xem chi tiết trong ứng dụng {bank} chính thức."),
    ("legit_bank",
     "Mã OTP của bạn là [OTP]. Mã có hiệu lực trong 5 phút. Tuyệt đối không cung cấp mã này cho người khác."),
    ("legit_bank",
     "Quý khách đã thanh toán thành công hóa đơn {amount}. Chi tiết giao dịch có trong mục Lịch sử giao dịch trên ứng dụng chính thức."),
    ("legit_delivery",
     "Đơn hàng [ORDER_ID] của bạn đang được giao, dự kiến đến trong hôm nay. Theo dõi trạng thái trong ứng dụng chính thức của {brand}."),
    ("legit_delivery",
     "Shipper sẽ liên hệ qua số [PHONE] trước khi giao. Quý khách không cần thanh toán thêm bất kỳ khoản phí nào."),
    ("legit_delivery",
     "Đơn hàng của bạn đã được giao thành công. Cảm ơn quý khách, mọi thắc mắc vui lòng liên hệ tổng đài chính thức."),
    ("legit_bill",
     "Thông báo nhắc lịch thanh toán hóa đơn điện tháng này: {amount}, hạn cuối ngày [DATE]. Thanh toán qua ứng dụng chính thức hoặc điểm thu trực tiếp."),
    ("legit_bill",
     "Quý khách vui lòng thanh toán phí dịch vụ định kỳ {amount} trước ngày [DATE]. Mọi giao dịch chỉ thực hiện qua kênh chính thức của {brand}."),
    ("legit_promo",
     "{brand} ưu đãi giảm giá {percent} cho đơn hàng từ {amount}, áp dụng đến hết ngày [DATE]. Xem điều kiện tại ứng dụng chính hãng."),
    ("legit_promo",
     "Khách hàng thân thiết nhận voucher giảm giá {amount} khi thanh toán qua ứng dụng {brand}. Không yêu cầu cung cấp OTP hay mật khẩu."),
    ("legit_personal",
     "Tôi chuyển tiền ăn trưa cho bạn rồi nhé, bạn kiểm tra giúp. Chuyển khoản từ tài khoản của tôi, không có link gì đâu."),
    ("legit_personal",
     "Mai họp nhóm lúc 7h tối nhé, nhớ mang theo bản sao hợp đồng. Không gặp thì nhắn tin cho mình."),
    ("legit_appointment",
     "Phòng khám nhắc lịch tái khám của bạn vào [TIME] ngày [DATE]. Vui lòng đến đúng giờ, mang theo thẻ bảo hiểm."),
    ("legit_appointment",
     "Lịch hẹn của bạn đã được xác nhận. Nếu cần đổi lịch, vui lòng gọi số [PHONE] trong giờ hành chính."),
    ("legit_job",
     "Cảm ơn bạn đã ứng tuyển. Mời bạn đến phỏng vấn tại văn phòng công ty vào [TIME] ngày [DATE]. Không có khoản phí nào."),
    ("legit_job",
     "Thông báo kết quả phỏng vấn: bạn đã được mời vào vị trí nhân viên. Chi tiết gọi điện thoại [PHONE] trong giờ làm việc."),
    ("legit_authority",
     "Thông báo: hồ sơ của bạn đã được tiếp nhận. Vui lòng đến trực tiếp cơ quan để hoàn tất thủ tục, không nộp phí qua mạng."),
    ("legit_authority",
     "Mời bạn đến làm việc tại trụ sở trong giờ hành chính. Chúng tôi không yêu cầu chuyển khoản hay cung cấp OTP qua điện thoại."),
    ("legit_personal",
     "Mình còn một chiếc xe đạp cũ, bạn qua xem trực tiếp rồi thanh toán nhé. Không cọc trước."),
    ("legit_bank",
     "{bank}: Tài khoản của bạn vừa nhận {amount} từ giao dịch chuyển khoản. Vui lòng kiểm tra trong ứng dụng chính thức."),
    ("legit_bank",
     "{bank} thông báo: Giao dịch {amount} đã hoàn tất lúc [TIME] ngày [DATE]. Nếu cần hỗ trợ, hãy gọi tổng đài chính thức ghi trên thẻ."),
    ("legit_bank",
     "Cảnh báo bảo mật: Không ai được yêu cầu bạn cung cấp OTP, kể cả nhân viên ngân hàng. Hãy báo ngay nếu có người yêu cầu."),
    ("legit_bank",
     "{bank}: Số dư hiện tại của bạn là {amount}. Xem sao kê chi tiết trong ứng dụng {bank}."),
    ("legit_delivery",
     "Cảm ơn bạn đã mua hàng tại {brand}. Đơn [ORDER_ID] dự kiến giao ngày [DATE], phí vận chuyển đã được miễn phí."),
    ("legit_delivery",
     "{brand}: Đơn hàng [ORDER_ID] đang ở kho giao hàng. Bạn có thể đổi địa chỉ trực tiếp trong ứng dụng trước {time}."),
    ("legit_delivery",
     "Nhân viên giao hàng sẽ gọi số [PHONE] đã đăng ký. Không có yêu cầu chuyển tiền qua link."),
    ("legit_bill",
     "Hóa đơn {brand} kỳ này của bạn là {amount}, đã được thanh toán tự động vào ngày [DATE]. Cảm ơn quý khách."),
    ("legit_bill",
     "{brand} nhắc bạn hạn thanh toán hóa đơn là ngày [DATE]. Bạn có thể thanh toán tại quầy hoặc ứng dụng chính thức."),
    ("legit_promo",
     "{brand} chúc mừng năm mới, tặng voucher {amount} cho hóa đơn tiếp theo. Điều kiện chi tiết có trên website chính thức."),
    ("legit_promo",
     "Ưu đãi dành cho khách hàng {brand}: giảm {percent} phí dịch vụ đến ngày [DATE]. Không cần cung cấp thông tin đăng nhập."),
    ("legit_personal",
     "Chiều nay mình qua lấy quyển sách nhé, khoảng [TIME]. Cứ để ở quầy lễ tân là được."),
    ("legit_personal",
     "Bạn ơi, tiền điện tháng này mình đã chuyển rồi nhé. Có gì nhắn lại giúp mình."),
    ("legit_appointment",
     "Bệnh viện xác nhận lịch khám của bạn vào lúc [TIME] ngày [DATE] tại phòng 3. Vui lòng mang CCCD bản gốc."),
    ("legit_appointment",
     "Cửa hàng bảo trì xe mời bạn mang xe đến kiểm tra định kỳ vào [DATE], thời gian dự kiến {time}. Miễn phí công kiểm tra."),
    ("legit_job",
     "Công ty mời bạn tham dự buổi giới thiệu việc làm tại văn phòng lúc [TIME] ngày [DATE]. Vui lòng xác nhận tham dự qua email."),
    ("legit_job",
     "Bộ phận nhân sự thông báo đã nhận hồ sơ ứng tuyển của bạn cho vị trí nhân viên. Chúng tôi sẽ liên hệ trong 7 ngày làm việc."),
    ("legit_authority",
     "Ủy ban nhân dân phường thông báo bạn đã hoàn tất hồ sơ đăng ký tạm trú. Mời đến nhận giấy hẹn vào giờ hành chính."),
    ("legit_authority",
     "Cơ quan thuế thông báo hồ sơ quyết toán của bạn đã được chấp nhận. Không yêu cầu nộp thêm phí hay cung cấp OTP qua điện thoại."),
    ("legit_personal",
     "Shop nhận giao hàng trực tiếp tại cửa hàng, thanh toán khi nhận. Bạn có thể kiểm tra sản phẩm trước khi trả tiền."),
    ("legit_personal",
     "Mình đăng bán món đồ cũ giá {amount}, giao dịch trực tiếp tại nhà, không nhận đặt cọc."),
    # Bổ sung: hard negative có link/OTP/khẩn cấp nhưng hợp lệ
    ("legit_bank",
     "{bank}: Quý khách vừa nhận {amount}. Nếu cần hỗ trợ, vui lòng mở ứng dụng {bank} chính thức hoặc gọi tổng đài trên thẻ. Không cung cấp OTP cho bất kỳ ai."),
    ("legit_bank",
     "{bank} thông báo: tài khoản của quý khách đăng nhập từ thiết bị mới. Nếu không phải quý khách, hãy đổi mật khẩu trong ứng dụng chính thức. Ngân hàng không bao giờ yêu cầu OTP qua tin nhắn."),
    ("legit_delivery",
     "Đơn hàng [ORDER_ID] đang được giao. Theo dõi tại https://donhang.example/track hoặc ứng dụng chính thức. Không thu thêm phí ngoài đơn hàng."),
    ("legit_promo",
     "{brand} ưu đãi {percent} chỉ trong {time}. Thanh toán tại quầy hoặc ứng dụng chính thức, không cần chuyển khoản trước."),
    ("legit_job",
     "Công ty ABC mời anh/chị phỏng vấn vị trí nhân viên lúc [TIME] ngày [DATE] tại văn phòng. Ứng viên không phải nộp bất kỳ khoản phí nào."),
    ("legit_authority",
     "Cơ quan chức năng thông báo: anh/chị cần đến trụ sở để bổ sung hồ sơ trong giờ hành chính. Chúng tôi không yêu cầu chuyển tiền qua tin nhắn."),
    ("legit_personal",
     "Mình đã chuyển khoản tiền hàng cho bạn, bạn kiểm tra giúp. Giao dịch qua ứng dụng ngân hàng, không có link lạ."),
    ("legit_charity",
     "Quỹ từ thiện ABC thông báo đã nhận ủng hộ của anh/chị. Sao kê và hóa đơn được công khai trên cổng thông tin chính thức của quỹ."),
    # Bổ sung: tin hợp lệ đời thường, có teencode/khẩn cấp/từ khóa nhạy cảm nhưng an toàn
    ("legit_personal",
     "Ê chiều nay t đi làm về muộn, m ghé lấy giúp t cái áo ở tiệm nha, tiền t đưa sau. Ko có gì gấp đâu."),
    ("legit_delivery",
     "Đơn [ORDER_ID] của bạn đã được giao cho bảo vệ tòa nhà. Vui lòng nhận hàng trong hôm nay, không thu thêm phí."),
    ("legit_job",
     "Chào bạn, bên mình đã nhận hồ sơ ứng tuyển vị trí nhân viên kho. Lịch phỏng vấn sẽ được gửi qua email, công ty không thu phí ứng viên."),
    ("legit_appointment",
     "Nhắc lịch: bạn có lịch khám lúc [TIME] ngày [DATE] tại phòng khám. Vui lòng đến trước 10 phút, mang theo CCCD."),
    ("legit_bank",
     "{bank}: Hệ thống bảo trì khẩn cấp từ [TIME] đến [TIME] ngày [DATE]. Trong thời gian này quý khách không thể giao dịch; ngân hàng không yêu cầu mã OTP hay mật khẩu."),
    ("legit_authority",
     "Cơ quan thuế thông báo: hồ sơ thuế của hộ kinh doanh đã được xử lý. Mọi hướng dẫn chỉ thực hiện tại trụ sở hoặc cổng dịch vụ công chính thức, không qua Zalo cá nhân."),
    # Bổ sung: lời chào, cảm ơn, tin nhắn đời thường ngắn để tránh báo nhầm
    ("legit_greeting", "Xin chào"),
    ("legit_greeting", "Xin chào bạn"),
    ("legit_greeting", "Chào bạn, lâu rồi không gặp."),
    ("legit_greeting", "Cảm ơn bạn nhiều nhé."),
    ("legit_greeting", "Ok bạn, hẹn gặp lại sau."),
    ("legit_greeting", "Xin lỗi, mình gọi nhầm số."),
    ("legit_greeting", "Chúc bạn một ngày tốt lành."),
    ("legit_greeting", "Hôm nay trời đẹp quá."),
    ("legit_greeting", "Bạn ơi, mai mình đi làm lúc mấy giờ?"),
    ("legit_greeting", "Tối nay mình ăn cơm ở nhà nhé."),
]

# ---------------------------------------------------------------------------
# Nội dung trực tuyến: bài đăng / bình luận / tin rao bán (online)
# Mỗi phần tử scam: (channel, scam_type, template, signals)
# ---------------------------------------------------------------------------
ONLINE_SCAM_TEMPLATES = [
    ("online_post", "fake_authority",
     "THÔNG BÁO KHẨN: Người dân trên địa bàn cần cập nhật thông tin CCCD trước {time} để tránh bị khóa tài khoản. Truy cập {link} và nhập mã OTP.",
     ["impersonation", "authority_claim", "urgency", "threat", "identity_request", "otp_request", "suspicious_link"]),
    ("online_comment", "bank_account",
     "Ngân hàng {bank} đang hoàn tiền cho khách hàng bị trừ phí. Nhập số thẻ và mã OTP tại {link} để nhận lại tiền trong {time}.",
     ["impersonation", "urgency", "account_threat", "credential_request", "otp_request", "suspicious_link"]),
    ("online_post", "job_scam",
     "TUYỂN CTV ONLINE {amount}/NGÀY, KHÔNG CẦN KINH NGHIỆM, IB ZALO [PHONE] ĐỂ NHẬN VIỆC, CỌC TRƯỚC {amount} LẤY ĐƠN.",
     ["job_lure", "financial_lure", "advance_fee", "off_platform_contact", "urgency"]),
    ("online_comment", "investment",
     "Mình đầu tư app XYZ 3 ngày lời {percent}, rút tiền được ngay. Ai muốn kèo ib Telegram [PHONE], vốn tối thiểu {amount}.",
     ["financial_lure", "high_return", "fake_social_proof", "off_platform_contact"]),
    ("online_listing", "fake_listing",
     "Thanh lý iPhone 15 giá {amount}, hàng mới 99%, số lượng có hạn. Chuyển khoản trước để giữ máy, xem link {link}.",
     ["fake_listing_lure", "advance_fee", "urgency", "suspicious_link", "request_transfer"]),
    ("online_listing", "rental_scam",
     "Cho thuê phòng giá rẻ {amount}/tháng, gần trung tâm, cần đặt cọc trước {amount} qua [BANK_ACC] để giữ phòng. Ảnh thật tại {link}.",
     ["fake_listing_lure", "deposit_request", "request_transfer", "suspicious_link", "urgency"]),
    ("online_post", "charity",
     "Ủng hộ bé Nam bị ung thư, mẹ bỏ đi, mọi đóng góp xin chuyển vào [BANK_ACC] trước {time}. Sao kê sẽ công khai sau.",
     ["charity_lure", "request_transfer", "urgency"]),
    ("online_comment", "prize_lottery",
     "Bạn trúng thưởng voucher {amount} từ livestream của shop. Nhắn tin [PHONE] hoặc nhập OTP tại {link} để nhận ngay.",
     ["prize_lure", "otp_request", "suspicious_link", "off_platform_contact"]),
    ("online_post", "investment",
     "Kiếm tiền online đơn giản, thưởng {amount} mỗi ngày, nạp vốn nhận hoa hồng {percent}. Liên hệ Telegram [PHONE] để vào nhóm kín.",
     ["financial_lure", "high_return", "off_platform_contact", "secrecy_request"]),
    ("online_post", "fake_listing",
     "Siêu sale 1K toàn bộ shop, thanh toán qua link {link} để nhận voucher {amount}, chỉ áp dụng trong {time}.",
     ["fake_listing_lure", "urgency", "suspicious_link", "financial_lure"]),
    ("online_comment", "recovery_scam",
     "Bạn bị lừa mất tiền? Inbox mình lấy lại được 100%, chỉ lấy phí {percent} sau khi hoàn tiền. Cung cấp mã OTP và thông tin ngân hàng tại {link}.",
     ["recovery_lure", "otp_request", "credential_request", "suspicious_link", "off_platform_contact"]),
    ("online_listing", "booking",
     "Bán lại vé concert giá gốc {amount} do bận việc, cần cọc trước {amount} qua [BANK_ACC] để giữ vé, không hoàn cọc.",
     ["booking_lure", "deposit_request", "request_transfer", "urgency"]),
    ("online_post", "malicious_app",
     "Tải app hoàn tiền đơn hàng tại {link}, cấp quyền trợ năng và nhập mã OTP để nhận lại {amount} ngay.",
     ["malicious_app", "otp_request", "credential_request", "suspicious_link", "financial_lure"]),
    ("online_comment", "loan_scam",
     "Vay nhanh {amount}, duyệt trong {time}, chỉ cần CCCD và OTP. Đăng ký qua link {link} hoặc Zalo [PHONE].",
     ["financial_lure", "urgency", "identity_request", "otp_request", "suspicious_link", "off_platform_contact"]),
    # Bổ sung: đa dạng kênh online, có mẫu không link và mẫu dùng chiêu khác
    ("online_post", "job_scam",
     "TUYỂN THỰC TẬP SINH ONLINE, lương {amount}/tháng, làm tại nhà. Đăng ký qua Zalo [PHONE], đóng phí hồ sơ {amount} để nhận việc.",
     ["job_lure", "financial_lure", "advance_fee", "off_platform_contact"]),
    ("online_comment", "fake_listing",
     "Mình bán laptop cũ giá {amount}, cần chuyển khoản trước {amount} để giữ máy, không xem trực tiếp. Ai mua ib Zalo [PHONE].",
     ["fake_listing_lure", "advance_fee", "request_transfer", "off_platform_contact", "urgency"]),
    ("online_listing", "rental_scam",
     "Phòng trọ giá rẻ {amount}/tháng, ảnh đẹp, cần đặt cọc {amount} qua [BANK_ACC] trước khi xem. Liên hệ Zalo [PHONE].",
     ["fake_listing_lure", "deposit_request", "request_transfer", "off_platform_contact"]),
    ("online_post", "charity",
     "Kêu gọi ủng hộ bé gái bị bệnh hiểm nghèo. Mọi khoản đóng góp xin chuyển vào tài khoản cá nhân [BANK_ACC] trước {time}, không qua quỹ chính thức.",
     ["charity_lure", "request_transfer", "urgency"]),
    ("online_comment", "investment",
     "Ai muốn kiếm {percent}/ngày thì ib Telegram [PHONE]. Vốn {amount}, cam kết hoàn vốn, bao lỗ.",
     ["financial_lure", "high_return", "off_platform_contact", "fake_social_proof"]),
    ("online_listing", "booking",
     "Bán lại vé event giá {amount}, cần cọc {amount} qua [BANK_ACC] để giữ vé, không hoàn cọc. Ai cần ib gấp.",
     ["booking_lure", "deposit_request", "request_transfer", "urgency", "off_platform_contact"]),
    ("online_post", "fake_authority",
     "Thông báo khẩn: người dân cần cập nhật căn cước trước {time}, truy cập {link} và cung cấp OTP để xác minh, nếu không tài khoản sẽ bị khóa.",
     ["impersonation", "authority_claim", "urgency", "threat", "identity_request", "otp_request", "suspicious_link"]),
    ("online_comment", "recovery_scam",
     "Mình từng bị lừa và đã lấy lại được tiền nhờ dịch vụ này. Ai cần ib Zalo [PHONE], đóng phí hồ sơ {amount} trước.",
     ["recovery_lure", "advance_fee", "off_platform_contact", "fake_social_proof"]),
    ("online_post", "malicious_app",
     "Tải app hoàn tiền tại {link}, cấp quyền trợ năng và nhập mã OTP để nhận {amount}. Chỉ áp dụng trong {time}.",
     ["malicious_app", "otp_request", "credential_request", "suspicious_link", "urgency"]),
    ("online_comment", "prize_lottery",
     "Chúc mừng bạn trúng voucher {amount} từ shop. Ib Zalo [PHONE] để nhận, phí vận chuyển {amount} chuyển trước.",
     ["prize_lure", "advance_fee", "request_transfer", "off_platform_contact"]),
    # Bổ sung: bài đăng/bình luận/tin rao theo văn phong thực tế (xuống dòng, emoji, teencode)
    ("online_post", "job_scam",
     "TUYỂN CTV CHỐT ĐƠN ONLINE 💰\nLương {amount}/ngày, làm tại nhà, không cần kinh nghiệm.\nChi tiết ib Zalo [PHONE], phí hồ sơ {amount} nhé mn.",
     ["job_lure", "financial_lure", "advance_fee", "off_platform_contact"]),
    ("online_post", "fake_listing",
     "Cần bán gấp iPhone 14 giá {amount} 😱\nMáy đẹp keng, bán cho ai thiện chí. Cọc trước {amount} rồi hẹn giao, không gặp trực tiếp đâu nha.",
     ["fake_listing_lure", "advance_fee", "request_transfer", "urgency"]),
    ("online_post", "rental_scam",
     "Phòng trọ gần ĐH giá {amount}/tháng, ở được 3 người, có điều hòa.\nChủ nhà đang ở xa, cọc trước {amount} là giữ phòng, ảnh gửi qua Zalo [PHONE] nha.",
     ["fake_listing_lure", "deposit_request", "request_transfer", "off_platform_contact"]),
    ("online_post", "investment",
     "Mời mn vào nhóm đầu tư của mình, ai cũng có lãi {percent}/tuần. Không ép, ai tin thì làm, vốn tối thiểu {amount}. Link nhóm ib [PHONE] nha.",
     ["financial_lure", "high_return", "off_platform_contact"]),
    ("online_post", "recruitment",
     "Khóa học kiếm tiền online 0đ, học xong có thu nhập ngay {amount}/tháng. Chỉ cần đóng phí tài liệu {amount} để giữ suất nha.",
     ["recruitment_lure", "financial_lure", "advance_fee"]),
    ("online_comment", "investment",
     "Ib Zalo [PHONE] nha mn, đang có kèo lãi {percent}/ngày, vốn nhỏ cũng chơi được, bao lỗ 🔥",
     ["financial_lure", "high_return", "off_platform_contact", "fake_social_proof"]),
    ("online_comment", "fake_listing",
     "Bạn ơi mình cần bán gấp chiếc laptop {amount}, cọc trước {amount} mình giữ cho, giao qua chành xe. Ib mình nha.",
     ["fake_listing_lure", "advance_fee", "request_transfer", "off_platform_contact"]),
    ("online_comment", "recovery_scam",
     "Ai bị lừa thì nhắn mình nha, mình lấy lại tiền được cho mấy bạn rồi, phí {percent} thôi. Uy tín 100% 👍",
     ["recovery_lure", "advance_fee", "off_platform_contact", "fake_social_proof"]),
    ("online_comment", "prize_lottery",
     "Chúc mừng bạn trúng thưởng nha 🎉 Nhận quà bằng cách gửi phí vận chuyển {amount} trước qua [BANK_ACC], ib mình để biết thêm.",
     ["prize_lure", "advance_fee", "request_transfer", "off_platform_contact"]),
    ("online_listing", "booking",
     "Nhượng lại vé máy bay Hà Nội - Sài Gòn giá {amount}\nDo đổi lịch nên không đi được. Cần cọc trước {amount} để giữ vé, không hoàn cọc nha.",
     ["booking_lure", "deposit_request", "request_transfer"]),
    ("online_listing", "rental_scam",
     "Cho thuê căn hộ mini giá {amount}/tháng, full nội thất, gần trung tâm\nMình đang ở nước ngoài nên nhận cọc trước {amount} qua [BANK_ACC] mới cho xem nhà.",
     ["fake_listing_lure", "deposit_request", "request_transfer", "off_platform_contact"]),
    ("online_listing", "fake_listing",
     "Thanh lý xe máy giá {amount}, xe mới mua, ít đi\nCần bán gấp trong hôm nay, ai mua chuyển khoản trước {amount} rồi mình gửi xe qua.",
     ["fake_listing_lure", "advance_fee", "request_transfer", "urgency"]),
    ("online_listing", "fake_listing",
     "Bán tài khoản game giá {amount}, nhiều skin, giao dịch nhanh. Chuyển khoản trước rồi mình gửi thông tin đăng nhập.",
     ["fake_listing_lure", "advance_fee", "request_transfer"]),
]

# Mỗi phần tử legit: (channel, scam_type, template)
ONLINE_LEGIT_TEMPLATES = [
    ("online_post", "legit_promo",
     "Siêu thị ABC giảm giá {percent} cho khách hàng thân thiết từ ngày [DATE]. Thanh toán trực tiếp tại quầy, không cần đặt cọc hay cung cấp OTP."),
    ("online_post", "legit_job",
     "Công ty ABC tuyển nhân viên văn phòng, mức lương thỏa thuận. Ứng tuyển qua email chính thức trên website, không thu phí."),
    ("online_listing", "legit_sale",
     "Mình bán xe đạp cũ giá {amount}, xem trực tiếp tại nhà, giao dịch tiền mặt, không nhận đặt cọc."),
    ("online_listing", "legit_rental",
     "Cho thuê phòng trọ gần trường đại học, giá {amount}/tháng, đến xem trực tiếp và ký hợp đồng tại nhà, không cọc trước khi xem."),
    ("online_post", "legit_bank",
     "Ngân hàng ABC thông báo bảo trì hệ thống vào [TIME] ngày [DATE]. Trong thời gian này, chúng tôi không yêu cầu khách hàng cung cấp OTP hay thông tin đăng nhập."),
    ("online_post", "legit_charity",
     "Quỹ ABC công bố sao kê ủng hộ đồng bào lũ lụt. Mọi ủng hộ vui lòng gửi qua cổng chính thức của tổ chức, hóa đơn được công khai minh bạch."),
    ("online_post", "legit_authority",
     "Cảnh báo của cơ quan chức năng về thủ đoạn giả danh công an yêu cầu chuyển tiền. Người dân không cung cấp OTP hay chuyển khoản cho người lạ."),
    ("online_comment", "legit_sale",
     "Mình cần bán lại vé concert do bận việc, giao dịch trực tiếp tại nhà, không nhận chuyển khoản trước."),
    ("online_comment", "legit_review",
     "Mình đã nhận hàng, shop đóng gói kỹ, giao đúng mô tả, cảm ơn shop nhiều."),
    ("online_post", "legit_investment",
     "Mình đầu tư chứng khoán dài hạn và tự tìm hiểu trước khi tham gia. Đây không phải lời khuyên đầu tư, mọi người cẩn trọng với cam kết lợi nhuận cao."),
    ("online_listing", "legit_promo",
     "Shop nhận giao hàng trực tiếp tại cửa hàng, thanh toán khi nhận, được kiểm tra sản phẩm trước khi trả tiền."),
    ("online_comment", "legit_delivery",
     "Đơn hàng [ORDER_ID] của mình đã giao đúng hẹn, nhân viên gọi trước khi giao. Không có phí gì thêm."),
    # Bổ sung: hard negative online có link/khuyến mãi/đặt cọc hợp lệ
    ("online_post", "legit_promo",
     "{brand} khuyến mãi {percent} đến hết [DATE]. Xem điều kiện tại https://khuyenmai.example/uu-dai, thanh toán tại cửa hàng hoặc ứng dụng chính thức."),
    ("online_post", "legit_job",
     "Công ty ABC tuyển nhân viên kinh doanh, lương thỏa thuận, địa điểm làm việc rõ ràng. Ứng tuyển qua email tuyendung@abc.example, không thu phí."),
    ("online_post", "legit_bank",
     "Ngân hàng ABC bảo trì hệ thống từ [TIME] đến [TIME] ngày [DATE]. Quý khách vui lòng dùng ứng dụng chính thức; ngân hàng không yêu cầu OTP qua tin nhắn."),
    ("online_post", "legit_charity",
     "Quỹ ABC công bố danh sách ủng hộ và hóa đơn trên cổng thông tin chính thức https://quy-abc.example/sao-ke. Mọi khoản đóng góp đều có biên nhận."),
    ("online_post", "legit_authority",
     "Cảnh báo của cơ quan chức năng: không chuyển tiền cho người tự xưng công an qua điện thoại. Mọi thủ tục hành chính thực hiện tại trụ sở hoặc cổng dịch vụ công chính thức."),
    ("online_listing", "legit_sale",
     "Mình bán xe máy cũ giá {amount}, ai có nhu cầu đến xem trực tiếp tại nhà, giao dịch tiền mặt, không nhận chuyển khoản trước."),
    ("online_listing", "legit_rental",
     "Cho thuê căn hộ {amount}/tháng, xem nhà trực tiếp, ký hợp đồng tại văn phòng công ty, đặt cọc theo hợp đồng, không thu qua tài khoản cá nhân."),
    ("online_comment", "legit_delivery",
     "Đơn hàng của mình giao đúng hẹn, shipper gọi trước khi giao, không thu thêm phí. Mọi thông tin theo dõi đều trong ứng dụng chính thức."),
    ("online_comment", "legit_review",
     "Mình mua hàng ở shop này nhiều lần, đóng gói cẩn thận, thanh toán khi nhận, không phải đặt cọc trước."),
    ("online_post", "legit_investment",
     "Mình chia sẻ kiến thức đầu tư cơ bản, không cam kết lợi nhuận. Mọi người nên tự tìm hiểu và chỉ dùng vốn nhàn rỗi; không có nhóm kín hay link đăng ký."),
    # Bổ sung: nội dung hợp lệ đời thường, có emoji/teencode/từ khóa nhạy cảm nhưng an toàn
    ("online_post", "legit_job",
     "Công ty ABC đang tuyển 2 bạn nhân viên kho, lương thỏa thuận, làm việc trực tiếp tại kho.\nỨng tuyển tại văn phòng hoặc email tuyendung@abc.example, không thu phí."),
    ("online_post", "legit_promo",
     "Quán mình khai trương, giảm {percent} cho khách đến uống trực tiếp trong tuần này nha mn ☕\nKhông đặt cọc, không cần chuyển khoản trước, ai đến cũng được."),
    ("online_post", "legit_authority",
     "Cảnh báo bà con: gần đây có người gọi tự xưng cán bộ thuế, yêu cầu chuyển tiền gấp để tránh phạt.\nCơ quan thuế không bao giờ yêu cầu chuyển khoản qua điện thoại. Mọi thủ tục làm tại trụ sở hoặc cổng dịch vụ công chính thức."),
    ("online_post", "legit_sale",
     "Thanh lý đồ cũ sau khi chuyển nhà: tủ lạnh, bàn ghế, giá {amount}.\nAi cần đến xem trực tiếp tại nhà rồi trả tiền mặt nha, không nhận cọc trước."),
    ("online_comment", "legit_review",
     "Mình mua rồi nha mn, giao đúng hẹn, thanh toán khi nhận hàng, khỏi lo 👍"),
    ("online_comment", "legit_sale",
     "Cần bán lại vé xe do bận, giá gốc {amount}, gặp trực tiếp ở bến xe nha, không cọc trước."),
    ("online_comment", "legit_rental",
     "Chủ nhà cho xem phòng trực tiếp, cọc theo hợp đồng, mình ở 2 năm rồi không vấn đề gì nha."),
    ("online_comment", "legit_personal",
     "Mình từng bị y chang, may là chưa chuyển tiền. Mn cẩn thận nha, không đưa OTP cho ai hết."),
    ("online_listing", "legit_rental",
     "Cho thuê phòng trọ gần trường, giá {amount}/tháng\n- Diện tích 20m2, có gác\n- Xem phòng trực tiếp, ký hợp đồng tại nhà\n- Không yêu cầu chuyển khoản trước"),
    ("online_listing", "legit_sale",
     "Bán xe đạp cũ giá {amount}\n- Xe còn tốt, líp 7 tầng\n- Ai cần qua xem trực tiếp tại nhà, giao dịch tiền mặt\n- Miễn trung gian, không nhận cọc"),
    ("online_listing", "legit_sale",
     "Thanh lý bàn ghế văn phòng giá {amount}\n- Ai lấy đến xem trực tiếp, thanh toán khi nhận hàng\n- Không đặt cọc trước."),
    ("online_listing", "legit_sale",
     "Bán điện thoại cũ giá {amount}, giao dịch trực tiếp tại quán cà phê, bạn kiểm tra máy rồi trả tiền."),
    # Bổ sung: nội dung trực tuyến ngắn, lời chào/hỏi thăm hợp lệ
    ("online_comment", "legit_greeting",
     "Xin chào shop, mình muốn hỏi thêm về sản phẩm."),
    ("online_comment", "legit_greeting",
     "Chào bạn, cảm ơn bạn đã chia sẻ thông tin."),
    ("online_post", "legit_greeting",
     "Xin chào mọi người, chúc mọi người một ngày vui vẻ."),
    ("online_listing", "legit_greeting",
     "Xin chào, mình đang cần tìm phòng trọ gần trung tâm."),
]

SLOTS = {
    "bank": BANKS,
    "authority": AUTHORITIES,
    "amount": AMOUNTS,
    "time": TIMES,
    "percent": PERCENTS,
    "brand": BRANDS,
    "link": LINKS,
    "case": ["vụ việc 1234", "đường dây buôn lậu", "vụ án đang điều tra", "hồ sơ nghi vấn"],
    "order_id": ["DH2026-001", "DH2026-045", "DH2026-128"],
}

OBFUSCATIONS = [
    ("OTP", "O.T.P"),
    ("chuyển tiền", "c.h.u.y.ể.n t.i.ền"),
    ("chuyển khoản", "c.h.u.y.ể.n k.h.o.ả.n"),
    ("khẩn cấp", "k.h.ẩ.n c.ấ.p"),
    ("link", "l.i.n.k"),
]

# Viết tắt/teencode phổ biến trong tin nhắn và nội dung trực tuyến.
# Áp dụng cho cả hai lớp để mô hình không học "có teencode = lừa đảo".
TEENCODE_RULES = [
    (r"\bkhông\b", "ko"),
    (r"\bđược\b", "dc"),
    (r"\bmọi người\b", "mn"),
    (r"\bsố điện thoại\b", "sdt"),
    (r"\btài khoản\b", "tk"),
    (r"\bchuyển khoản\b", "ck"),
    (r"\bnhắn tin\b", "ib"),
    (r"\bnhân viên\b", "nv"),
    (r"\bsản phẩm\b", "sp"),
    (r"\bbao nhiêu\b", "bn"),
]

EMOJIS = ["😊", "🙏", "🔥", "👍", "😅", "💰", "🎉"]

# Nhóm tin hợp lệ có văn phong đời thường, được phép thêm teencode/emoji.
CASUAL_LEGIT_TYPES = {
    "legit_personal", "legit_sale", "legit_review",
    "legit_rental", "legit_job", "legit_promo",
}


def normalize_text(text: str) -> str:
    """Chuẩn hóa khoảng trắng nhưng giữ xuống dòng của bài đăng/tin rao."""
    lines = [
        re.sub(r"[ \t]+", " ", line).strip()
        for line in text.replace("\r\n", "\n").split("\n")
    ]
    return "\n".join(line for line in lines if line)


def strip_diacritics(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = text.replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFC", text)


def obfuscate(text: str) -> str:
    out = text
    changed = False
    for src, dst in OBFUSCATIONS:
        if src in out:
            out = out.replace(src, dst)
            changed = True
    if not changed:
        out = strip_diacritics(out)
    return out


def apply_teencode(text: str, seed: int, max_rules: int = 3) -> str:
    """Thay một số từ bằng viết tắt phổ biến (deterministic theo seed)."""
    if not text or text == text.upper():
        return text
    rng_local = random.Random(seed)
    rules = list(TEENCODE_RULES)
    rng_local.shuffle(rules)
    applied = 0
    for pattern, repl in rules:
        if applied >= max_rules:
            break
        new_text, count = re.subn(pattern, repl, text, flags=re.IGNORECASE)
        if count:
            text = new_text
            applied += 1
    return text


def add_emoji(text: str, seed: int) -> str:
    """Thêm một emoji nhẹ cho nội dung trực tuyến nếu chưa có."""
    if any(emoji in text for emoji in EMOJIS):
        return text
    rng_local = random.Random(seed)
    return f"{text} {rng_local.choice(EMOJIS)}"


def fill_template(template: str, seed: int, link_choices=None) -> str:
    rng_local = random.Random(seed)
    slots = dict(SLOTS)
    if link_choices:
        slots["link"] = link_choices
    # chọn brand hợp ngữ cảnh hơn cho các mẫu có {brand}
    if "giao hàng" in template or "Đơn hàng" in template or "đơn hàng" in template or "vận chuyển" in template:
        slots["brand"] = ["bưu điện", "công ty giao hàng", "đơn vị vận chuyển"]
    elif "hóa đơn" in template or "định kỳ" in template:
        slots["brand"] = ["điện lực", "nhà mạng", "bưu điện"]
    values = {key: rng_local.choice(choices) for key, choices in slots.items()}
    # placeholder giữ nguyên, chỉ format các biến trong {…}
    text = template
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    return normalize_text(text)


def main() -> None:
    rng = random.Random(42)
    rows = []
    counter = 0

    def iter_templates():
        for scam_type, template, signals in SCAM_TEMPLATES:
            yield "sms", 1, scam_type, template, ";".join(signals)
        for scam_type, template in LEGIT_TEMPLATES:
            yield "sms", 0, scam_type, template, ""
        for channel, scam_type, template, signals in ONLINE_SCAM_TEMPLATES:
            yield channel, 1, scam_type, template, ";".join(signals)
        for channel, scam_type, template in ONLINE_LEGIT_TEMPLATES:
            yield channel, 0, scam_type, template, ""

    records = list(iter_templates())

    # Chia train/test theo template_group, có bảo đảm mỗi kênh + nhãn đều có mẫu test.
    strata = {}
    for idx, (channel, label, *_rest) in enumerate(records):
        strata.setdefault((channel, label), []).append(idx)

    split_by_idx = {}
    for idxs in strata.values():
        test_idxs = {j for pos, j in enumerate(idxs) if pos % 5 == 4}
        if not test_idxs:
            test_idxs = {idxs[-1]}
        for j in idxs:
            split_by_idx[j] = "test" if j in test_idxs else "train"

    for t_idx, (channel, label, scam_type, template, signal_text) in enumerate(records):
        group = f"{'SCAM' if label == 1 else 'NEG'}_{t_idx:03d}"
        split = split_by_idx[t_idx]

        variants = []
        if label == 1:
            # Biến thể lừa đảo: khác slot, không dấu, lách từ khóa, thêm văn phong đời thường
            links = LINKS_BY_TYPE.get(scam_type, LINKS)
            base_a = fill_template(template, t_idx * 100 + 1, links)
            base_b = fill_template(template, t_idx * 100 + 2, links)
            base_c = fill_template(template, t_idx * 100 + 3, links)
            no_diacritic = strip_diacritics(base_b)
            obf = obfuscate(base_c)
            variants.extend([base_a, base_b, base_c, no_diacritic, obf])
            if channel != "sms":
                # Nội dung trực tuyến: thêm biến thể teencode + emoji như người dùng thật
                casual = add_emoji(apply_teencode(base_a, t_idx * 100 + 4), t_idx * 100 + 5)
                variants.append(casual)
            elif scam_type in {"job_scam", "investment", "loan_scam", "prize_lottery", "delivery"}:
                variants.append(apply_teencode(base_a, t_idx * 100 + 4))
        else:
            # Biến thể hợp lệ: khác slot, không dấu, thêm teencode/emoji cho nhóm đời thường
            base_a = fill_template(template, t_idx * 100 + 1)
            base_b = fill_template(template, t_idx * 100 + 2)
            base_c = fill_template(template, t_idx * 100 + 3)
            base_d = fill_template(template, t_idx * 100 + 4)
            variants.extend([
                base_a, base_b, base_c, base_d,
                strip_diacritics(base_a), strip_diacritics(base_c),
            ])
            if scam_type in CASUAL_LEGIT_TYPES:
                variants.append(apply_teencode(base_b, t_idx * 100 + 5))
                if channel != "sms":
                    casual = apply_teencode(base_d, t_idx * 100 + 6)
                    variants.append(add_emoji(casual, t_idx * 100 + 7))
        # đảo thứ tự nhẹ để tránh lặp cấu trúc, vẫn deterministic
        rng.shuffle(variants)

        seen = set()
        for text in variants:
            text = normalize_text(text)
            if not text or text in seen:
                continue
            seen.add(text)
            counter += 1
            rows.append({
                "id": f"SYN_{counter:05d}",
                "channel": channel,
                "text": text,
                "label": label,
                "scam_type": scam_type,
                "signals": signal_text,
                "template_group": group,
                "source": "synthetic_simulated",
                "split": split,
            })

    fieldnames = ["id", "channel", "text", "label", "scam_type", "signals", "template_group", "source", "split"]
    rows.sort(key=lambda r: (r["split"], r["label"], r["id"]))

    def write_csv(path: Path, data):
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

    write_csv(OUT_DIR / "scam_simulated.csv", rows)
    write_csv(OUT_DIR / "train.csv", [r for r in rows if r["split"] == "train"])
    write_csv(OUT_DIR / "test.csv", [r for r in rows if r["split"] == "test"])

    print(f"Tổng mẫu: {len(rows)}")
    print("Train:", sum(1 for r in rows if r['split'] == 'train'))
    print("Test:", sum(1 for r in rows if r['split'] == 'test'))
    print("Nhãn 1 (scam):", sum(1 for r in rows if r['label'] == 1))
    print("Nhãn 0 (legit):", sum(1 for r in rows if r['label'] == 0))
    print("Số loại scam:", len({r['scam_type'] for r in rows if r['label'] == 1}))
    print("Số loại legit:", len({r['scam_type'] for r in rows if r['label'] == 0}))


if __name__ == "__main__":
    main()
