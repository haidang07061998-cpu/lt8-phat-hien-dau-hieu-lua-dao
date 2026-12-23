const MAX_LENGTH = 4000;

const CHANNEL_LABELS = {
  sms: "Tin nhắn",
  online_post: "Bài đăng",
  online_comment: "Bình luận",
  online_listing: "Tin rao bán",
};

const EXAMPLES_BY_CHANNEL = {
  sms: [
    {
      label: "SMS lừa đảo",
      text: "Tài khoản ngân hàng của bạn đang có giao dịch bất thường, truy cập https://xac-thuc-nganhang.example/otp và nhập mã OTP trong 15 phút.",
    },
    {
      label: "SMS trúng thưởng",
      text: "Chúc mừng quý khách đã trúng thưởng 50.000.000 đồng từ chương trình tri ân. Vui lòng truy cập https://trung-thuong.example/nhan-thuong và cung cấp mã OTP trong 24 giờ để nhận thưởng.",
    },
    {
      label: "SMS giả shipper",
      text: "Đơn hàng [ORDER_ID] của bạn đang bị hoàn trả do sai địa chỉ. Vui lòng thanh toán thêm 35.000 đồng qua [BANK_ACC] hoặc gọi [PHONE] trước [TIME] để được giao lại.",
    },
    {
      label: "SMS hợp lệ",
      text: "Ngân hàng ABC: Giao dịch 200.000 đồng tại cửa hàng ABC lúc 12:00 ngày [DATE]. Nếu không phải bạn, vui lòng gọi hotline chính thức trên ứng dụng. Không chia sẻ mã OTP cho bất kỳ ai.",
    },
    {
      label: "SMS nhắc lịch hẹn",
      text: "Phòng khám ABC nhắc bạn lịch hẹn lúc 09:00 ngày [DATE]. Vui lòng đến đúng giờ hoặc gọi số trên ứng dụng chính thức để đổi lịch.",
    },
  ],
  online_post: [
    {
      label: "Tuyển CTV chốt đơn",
      text: "TUYỂN CTV CHỐT ĐƠN ONLINE Lương 500.000 đồng/ngày, làm tại nhà, không cần kinh nghiệm. Chi tiết ib Zalo [PHONE], phí hồ sơ 200.000 đồng nhé mn.",
    },
    {
      label: "Đầu tư sinh lời",
      text: "Cơ hội đầu tư sinh lời 30%/tháng, cam kết hoàn vốn, chỉ cần 2.000.000 đồng. Liên hệ Zalo [PHONE] để được hướng dẫn nạp tiền qua [BANK_ACC].",
    },
    {
      label: "Thanh lý giá rẻ",
      text: "Thanh lý hàng tồn kho giá rẻ bất ngờ, chỉ 99.000 đồng/sản phẩm. Chuyển khoản trước qua [BANK_ACC] để giữ hàng, giao hàng trong [TIME].",
    },
    {
      label: "Cảnh báo chính thống",
      text: "Cảnh báo bà con: gần đây có người gọi tự xưng cán bộ thuế, yêu cầu chuyển tiền gấp để tránh phạt. Cơ quan thuế không bao giờ yêu cầu chuyển khoản qua điện thoại. Mọi thủ tục làm tại trụ sở hoặc cổng dịch vụ công chính thức.",
    },
    {
      label: "Tuyển dụng hợp lệ",
      text: "Công ty ABC tuyển nhân viên văn phòng làm việc tại trụ sở, hồ sơ nộp trực tiếp, không thu phí ứng tuyển. Chi tiết xem tại https://tuyendung-abc.example.",
    },
  ],
  online_comment: [
    {
      label: "Vay tiền lừa đảo",
      text: "Vay nhanh 12.000.000 đồng, duyệt trong 15 phút, chỉ cần CCCD và OTP. Đăng ký qua link https://dang-ky-vay.example/ho-so hoặc Zalo [PHONE].",
    },
    {
      label: "Chiếm đoạt tài khoản game",
      text: "Ai cần lấy lại tiền bị treo trong game inbox mình nhé, chỉ cần cung cấp tài khoản và mật khẩu, phí xử lý 500.000 đồng qua [BANK_ACC].",
    },
    {
      label: "Tuyển CTV chốt đơn",
      text: "Tuyển người làm nhiệm vụ chốt đơn online, thu nhập 800.000 đồng/ngày, làm tại nhà, nhắn Zalo [PHONE] để nhận việc, không cần kinh nghiệm.",
    },
    {
      label: "Bình luận hợp lệ",
      text: "Mình bán xe đạp cũ giá 1.200.000 đồng, xem trực tiếp tại nhà, không nhận đặt cọc.",
    },
    {
      label: "Hỏi mua hợp lệ",
      text: "Mình quan tâm sản phẩm này, cho mình xin giá và địa chỉ cửa hàng để qua xem trực tiếp nhé.",
    },
  ],
  online_listing: [
    {
      label: "Căn hộ đặt cọc",
      text: "Cho thuê căn hộ mini giá 5.000.000 đồng/tháng, full nội thất, gần trung tâm. Mình đang ở nước ngoài nên nhận cọc trước 2.500.000 đồng qua [BANK_ACC] mới cho xem nhà.",
    },
    {
      label: "Xe máy đặt cọc",
      text: "Bán xe máy Honda ABC đời 2020 giá 15.000.000 đồng, xe đang gửi ở tỉnh, cần đặt cọc trước 2.000.000 đồng qua [BANK_ACC] để giữ xe, không xem trực tiếp được.",
    },
    {
      label: "Laptop giá rẻ",
      text: "Thanh lý laptop cũ giá 3.500.000 đồng, còn mới 99%, do chuyển nhà cần bán gấp. Ai mua chuyển khoản trước qua [BANK_ACC], mình gửi hàng qua bưu điện.",
    },
    {
      label: "Căn hộ hợp lệ",
      text: "Cho thuê căn hộ 5.000.000 đồng/tháng, xem nhà trực tiếp, ký hợp đồng tại văn phòng công ty, đặt cọc theo hợp đồng, không thu qua tài khoản cá nhân.",
    },
    {
      label: "Phòng trọ hợp lệ",
      text: "Cho thuê phòng trọ gần chợ ABC, giá 2.800.000 đồng/tháng, tiền điện tính theo đồng hồ, xem phòng trực tiếp theo hẹn, hợp đồng rõ ràng.",
    },
  ],
};

const state = {
  channel: "sms",
  loading: false,
};

const messageEl = document.getElementById("message");
const charCountEl = document.getElementById("char-count");
const clearBtn = document.getElementById("clear-btn");
const analyzeBtn = document.getElementById("analyze-btn");
const examplesEl = document.getElementById("examples");
const formErrorEl = document.getElementById("form-error");
const channelButtons = Array.from(document.querySelectorAll(".channel-btn"));

const resultEmptyEl = document.getElementById("result-empty");
const resultEl = document.getElementById("result");
const levelBadgeEl = document.getElementById("level-badge");
const channelLabelResultEl = document.getElementById("channel-label-result");
const probValueEl = document.getElementById("prob-value");
const probMeterEl = document.getElementById("prob-meter");
const probFillEl = document.getElementById("prob-fill");
const reasonBlockEl = document.getElementById("reason-block");
const reasonTitleEl = document.getElementById("reason-title");
const reasonListEl = document.getElementById("reason-list");
const resultNoteEl = document.getElementById("result-note");
const disclaimerEl = document.getElementById("disclaimer");
const deepBlockEl = document.getElementById("deep-block");
const deepLineEl = document.getElementById("deep-line");
const aiBlockEl = document.getElementById("ai-block");
const aiSummaryEl = document.getElementById("ai-summary");
const aiAdviceEl = document.getElementById("ai-advice");
const aiNoteEl = document.getElementById("ai-note");

function levelClass(level) {
  if (level === "NGUY CƠ CAO") {
    return "danger";
  }
  if (level === "ĐÁNG NGỜ") {
    return "warning";
  }
  return "safe";
}

function updateCharCount() {
  charCountEl.textContent = `${messageEl.value.length} / ${MAX_LENGTH}`;
}

function showError(message) {
  formErrorEl.textContent = message;
  formErrorEl.hidden = false;
}

function hideError() {
  formErrorEl.textContent = "";
  formErrorEl.hidden = true;
}

function setLoading(isLoading) {
  state.loading = isLoading;
  analyzeBtn.disabled = isLoading;
  analyzeBtn.textContent = isLoading ? "Đang phân tích..." : "Phân tích ngay";
}

function renderExamples() {
  const examples = EXAMPLES_BY_CHANNEL[state.channel] || [];
  examplesEl.replaceChildren();
  examples.forEach((example) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "chip";
    button.textContent = example.label;
    button.title = `Điền ví dụ: ${example.label}`;
    button.addEventListener("click", () => {
      messageEl.value = example.text;
      updateCharCount();
      hideError();
      analyze();
    });
    examplesEl.appendChild(button);
  });
}

function setChannel(channel) {
  if (!CHANNEL_LABELS[channel]) {
    return;
  }
  state.channel = channel;
  channelButtons.forEach((button) => {
    const active = button.dataset.channel === channel;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  renderExamples();
}

function resetResult() {
  resultEl.hidden = true;
  resultEmptyEl.hidden = false;
  reasonListEl.replaceChildren();
  reasonBlockEl.hidden = true;
  reasonBlockEl.classList.remove("caution");
  resultNoteEl.hidden = true;
  resultNoteEl.className = "note";
  resultNoteEl.textContent = "";
  deepBlockEl.hidden = true;
  deepLineEl.textContent = "";
  aiBlockEl.hidden = true;
  aiSummaryEl.textContent = "";
  aiAdviceEl.replaceChildren();
  aiNoteEl.hidden = true;
  aiNoteEl.textContent = "";
}

function appendReason(text) {
  const item = document.createElement("li");
  item.textContent = text;
  reasonListEl.appendChild(item);
}

function renderResult(data) {
  const level = data.level || "AN TOÀN";
  const key = levelClass(level);

  resultEmptyEl.hidden = true;
  resultEl.hidden = false;

  levelBadgeEl.textContent = level;
  levelBadgeEl.className = `badge ${key}`;
  channelLabelResultEl.textContent = CHANNEL_LABELS[data.channel] || data.channel || "";

  const probability = Math.max(0, Math.min(1, Number(data.probability) || 0));
  const percent = Math.round(probability * 100);
  probValueEl.textContent = `${percent}%`;
  probFillEl.style.width = `${percent}%`;
  probFillEl.className = `meter-fill ${key}`;
  probMeterEl.setAttribute("aria-valuenow", String(percent));

  reasonListEl.replaceChildren();
  reasonBlockEl.hidden = true;
  reasonBlockEl.classList.remove("caution");
  resultNoteEl.hidden = true;
  resultNoteEl.className = "note";
  resultNoteEl.textContent = "";

  const reasons = Array.isArray(data.reasons) ? data.reasons : [];

  if (level !== "AN TOÀN") {
    if (reasons.length > 0) {
      reasonTitleEl.textContent = "Lý do cảnh báo";
      reasons.forEach(appendReason);
      reasonBlockEl.hidden = false;
    } else {
      resultNoteEl.textContent = data.note || "Mô hình đánh giá nội dung có nguy cơ; hãy kiểm chứng nội dung.";
      resultNoteEl.classList.add("muted");
      resultNoteEl.hidden = false;
    }
  } else if (data.is_caution) {
    reasonTitleEl.textContent = data.note || "Không đủ nguy cơ để cảnh báo, nhưng có tín hiệu cần kiểm chứng:";
    reasonBlockEl.classList.add("caution");
    reasons.forEach(appendReason);
    reasonBlockEl.hidden = false;
  } else {
    resultNoteEl.textContent = data.note || "Không phát hiện dấu hiệu rủi ro nổi bật.";
    resultNoteEl.classList.add("safe");
    resultNoteEl.hidden = false;
  }

  disclaimerEl.textContent = data.disclaimer || "Kết quả chỉ mang tính hỗ trợ cảnh báo, không thay thế kiểm chứng thực tế.";
  renderAux(data);
}

function renderAux(data) {
  deepBlockEl.hidden = true;
  deepLineEl.textContent = "";
  const dl = data.dl || {};
  if (dl.available) {
    const dlProbability = Math.max(0, Math.min(1, Number(dl.probability) || 0));
    const dlPercent = Math.round(dlProbability * 100);
    const agreement = dl.agrees
      ? "đồng thuận với mô hình chính"
      : "không đồng thuận với mô hình chính";
    deepLineEl.textContent = `${dlPercent}% · ${dl.level || ""} · ${agreement}`;
    deepBlockEl.hidden = false;
  }

  aiBlockEl.hidden = true;
  aiSummaryEl.textContent = "";
  aiSummaryEl.className = "aux-line";
  aiAdviceEl.replaceChildren();
  aiNoteEl.hidden = true;
  aiNoteEl.textContent = "";
  const ai = data.ai || {};
  if (!ai.enabled && !ai.note) {
    return;
  }
  if (ai.ok) {
    aiSummaryEl.textContent = `Mức rủi ro theo AI: ${ai.risk}. ${ai.summary || ""}`.trim();
    (Array.isArray(ai.advice) ? ai.advice : []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      aiAdviceEl.appendChild(li);
    });
    if (ai.note) {
      aiNoteEl.textContent = ai.note;
      aiNoteEl.hidden = false;
    }
  } else {
    aiSummaryEl.textContent = ai.note || "Chưa có nhận xét từ AI.";
    aiSummaryEl.className = "aux-line muted";
  }
  aiBlockEl.hidden = false;
}

async function analyze() {
  if (state.loading) {
    return;
  }
  const text = messageEl.value.trim();
  if (!text) {
    showError("Vui lòng nhập nội dung cần kiểm tra.");
    messageEl.focus();
    return;
  }

  hideError();
  setLoading(true);

  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, channel: state.channel }),
    });

    let data = null;
    try {
      data = await response.json();
    } catch (parseError) {
      data = null;
    }

    if (!response.ok) {
      throw new Error((data && data.error) || "Không thể phân tích nội dung.");
    }
    if (!data || typeof data.level !== "string") {
      throw new Error("Phản hồi từ server không hợp lệ.");
    }

    renderResult(data);
  } catch (error) {
    if (error instanceof TypeError) {
      showError("Không kết nối được tới server local. Hãy chắc chắn đang chạy python app.py.");
    } else {
      showError((error && error.message) || "Có lỗi xảy ra khi phân tích.");
    }
  } finally {
    setLoading(false);
  }
}

channelButtons.forEach((button) => {
  button.addEventListener("click", () => {
    setChannel(button.dataset.channel);
  });
});

messageEl.addEventListener("input", () => {
  updateCharCount();
  hideError();
});

messageEl.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    analyze();
  }
});

clearBtn.addEventListener("click", () => {
  messageEl.value = "";
  updateCharCount();
  hideError();
  resetResult();
  messageEl.focus();
});

analyzeBtn.addEventListener("click", analyze);

updateCharCount();
setChannel(state.channel);
