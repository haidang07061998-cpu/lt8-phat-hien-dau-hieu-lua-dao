# Dataset giả lập phát hiện tin nhắn lừa đảo tiếng Việt

Dataset tổng hợp (synthetic) phục vụ minh họa và huấn luyện thử nghiệm cho bài toán
phát hiện dấu hiệu lừa đảo trong tin nhắn/nội dung trực tuyến tiếng Việt.

## Quan trọng

- **Không chứa dữ liệu thật và không chứa PII**: số điện thoại, số tài khoản, số tiền,
  OTP đều là placeholder (`[PHONE]`, `[BANK_ACC]`, `[MONEY]`, `[OTP]`, `[TIME]`, `[DATE]`).
- **Mọi đường dẫn đều dùng tên miền `.example`** (miền dành riêng, không truy cập được),
  chỉ nhằm mục đích mô phỏng trong huấn luyện/phòng chống lừa đảo.
- Khi cần đánh giá thực tế hơn, có thể tham khảo các bộ dữ liệu SMS công khai có giấy phép
  rõ ràng, nhưng phải kiểm tra kỹ chất lượng nhãn (nhiều bộ gộp chung spam quảng cáo với
  lừa đảo) và giới hạn sử dụng.

## Tệp

| Tệp | Mô tả |
|---|---|
| `scam_simulated.csv` | Toàn bộ dataset |
| `train.csv` | Tập train (~80%, chia theo `template_group`) |
| `test.csv` | Tập test (~20%, không trùng mẫu/template với train) |
| `../scripts/generate_scam_dataset.py` | Script sinh dữ liệu (có thể sửa template và chạy lại) |

Thống kê hiện tại: **881 mẫu** — 508 mẫu lừa đảo (nhãn `1`) và 373 mẫu hợp lệ (nhãn `0`);
train 720 mẫu, test 161 mẫu; 18 loại kịch bản lừa đảo và 14 nhóm tin hợp lệ.
Theo kênh: `sms` 512 mẫu, `online_post` 148 mẫu, `online_comment` 109 mẫu,
`online_listing` 112 mẫu.

Tập test được chia theo nhóm template và bảo đảm có đủ 4 kênh:
105 `sms`, 24 `online_post`, 17 `online_comment`, 15 `online_listing`.

## Cột dữ liệu

| Cột | Ý nghĩa |
|---|---|
| `id` | Mã mẫu duy nhất |
| `channel` | Kênh nội dung: `sms`, `online_post` (bài đăng), `online_comment` (bình luận), `online_listing` (tin rao bán) |
| `text` | Nội dung tin nhắn/bài đăng/bình luận (giả lập) |
| `label` | `1` = lừa đảo/nguy cơ cao, `0` = tin hợp lệ (hard negative) |
| `scam_type` | Loại kịch bản (với nhãn 1) hoặc nhóm tin hợp lệ (với nhãn 0) |
| `signals` | Các dấu hiệu rủi ro, cách nhau bởi `;` (rỗng với nhãn 0) |
| `template_group` | Nhóm template gốc — dùng để chia train/test tránh rò rỉ |
| `source` | Luôn là `synthetic_simulated` |
| `split` | `train` hoặc `test` |

## Nhóm kịch bản lừa đảo (`scam_type` khi label = 1)

`fake_authority`, `bank_account`, `delivery`, `job_scam`, `investment`, `loan_scam`,
`prize_lottery`, `impersonation_relative`, `booking`, `malicious_app`, `charity`,
`account_error`, `cccd_verification`, `recruitment`, `recovery_scam`, `utility_brand`,
`fake_listing`, `rental_scam`.

## Nhóm tin hợp lệ / hard negative (`scam_type` khi label = 0)

`legit_bank`, `legit_delivery`, `legit_bill`, `legit_promo`, `legit_personal`,
`legit_appointment`, `legit_job`, `legit_authority`, `legit_sale`, `legit_rental`,
`legit_review`, `legit_investment`, `legit_charity`, `legit_greeting`.

Các mẫu này cố tình chứa từ khóa nhạy cảm (OTP, chuyển tiền, hóa đơn, khẩn cấp…)
nhưng không có dấu hiệu lừa đảo, giúp giảm cảnh báo nhầm (false positive).

## Bộ dấu hiệu (`signals`)

`impersonation`, `authority_claim`, `urgency`, `threat`, `account_threat`,
`financial_lure`, `high_return`, `prize_lure`, `advance_fee`, `credential_request`,
`otp_request`, `suspicious_link`, `malicious_app`, `identity_request`,
`request_transfer`, `secrecy_request`, `job_lure`, `recovery_lure`,
`delivery_lure`, `booking_lure`, `charity_lure`, `recruitment_lure`,
`fake_listing_lure`, `deposit_request`, `off_platform_contact`, `fake_social_proof`.

## Cách dùng nhanh

```python
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.svm import LinearSVC
from sklearn.metrics import classification_report

train = pd.read_csv("data/train.csv")
test = pd.read_csv("data/test.csv")

vec = FeatureUnion([
    ("word", TfidfVectorizer(ngram_range=(1, 2))),
    ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))),
])
X_train = vec.fit_transform(train["text"])
X_test = vec.transform(test["text"])

clf = LinearSVC(class_weight="balanced")
clf.fit(X_train, train["label"])
print(classification_report(test["label"], clf.predict(X_test), digits=3))
```

## Mức độ thực tế của dữ liệu

Dataset vẫn là **dữ liệu giả lập tự sinh** (seed cố định, sinh lại được bằng script), nhưng đã
được nâng độ thật hơn so với bản template cơ bản:

- Câu chữ dài/ngắn khác nhau, đúng văn phong từng kênh: SMS ngắn, `online_post` có tiêu đề và
  xuống dòng, `online_comment` ngắn và đời thường, `online_listing` có mô tả/giá/địa điểm.
- Thêm biến thể **teencode/viết tắt** (`ko`, `dc`, `mn`, `ib`, `tk`, `ck`, `sdt`…), emoji,
  câu không dấu, cách lách từ khóa (`O.T.P`). Các yếu tố này được áp dụng cho **cả hai lớp**
  để mô hình không học "có teencode/emoji = lừa đảo".
- Bổ sung mẫu lừa đảo **mềm hơn**: không có link, ít từ khóa mạnh, dụ chuyển tiền/đọc OTP
  qua hội thoại.
- Bổ sung **hard negatives** sát thực tế: cảnh báo chống lừa đảo của cơ quan chức năng (có
  nhắc chuyển tiền/OTP nhưng là lời khuyên), tin ngân hàng bảo trì khẩn cấp, rao bán xem
  trực tiếp, tuyển dụng không thu phí, khuyến mãi tại cửa hàng…
- Cân bằng lại các kênh online (mỗi kênh khoảng 109–148 mẫu) để đánh giá theo kênh có ý nghĩa hơn.
- Bổ sung lời chào/tin nhắn đời thường ngắn (`legit_greeting`) để giảm báo nhầm các câu như
  "xin chào", "cảm ơn", "hôm nay trời đẹp quá".
- Vẫn kiểm tra: không còn placeholder `{...}`, mọi URL dùng `.example`, không trùng lặp văn bản,
  không rò rỉ `template_group` giữa train/test.

## Giới hạn

- Dữ liệu **tổng hợp theo template + biến thể bề mặt**, dù tự nhiên hơn vẫn chưa đa dạng và
  nhiễu như tin nhắn/bài đăng thật ngoài đời.
- Số mẫu mỗi loại kịch bản còn ít (khoảng 4–56 mẫu), chưa đủ để đánh giá theo từng loại.
- Không nên dùng làm bằng chứng cho kết quả thực tế; chỉ dùng để minh họa/quy trình thử nghiệm.
- Cần kiểm tra thủ công nhãn và bổ sung mẫu thật (có sự đồng ý, đã ẩn danh) trước khi triển khai.
