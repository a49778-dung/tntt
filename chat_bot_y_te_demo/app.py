# app.py
from flask import Flask, render_template, request, jsonify
from openai import OpenAI

from nlp import tach_tu_khoa
from dialog import loi_chao, canh_bao
from vinmec_selenium import tim_kiem_vinmec, lay_noi_dung_vinmec_selenium

app = Flask(__name__)

# ==============================
# OPENAI API KEY
# ==============================
client = OpenAI(
    api_key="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"
)

# ==============================
# SYSTEM PROMPT
# ==============================
SYSTEM_MSG = (
    "Bạn là chatbot tư vấn y tế an toàn. "
    "Không chẩn đoán bệnh, không kê đơn. "
    "Chỉ tổng hợp thông tin từ nội dung Vinmec được cung cấp."
)

# ==============================
# PROMPT TỔNG HỢP
# ==============================
def build_prompt(user_text: str, title: str, link: str, full_text: str) -> str:
    return f"""
Người dùng mô tả triệu chứng: "{user_text}"

Dưới đây là NỘI DUNG ĐẦY ĐỦ từ Vinmec:
Tiêu đề: {title}
Nguồn: {link}

\"\"\"{full_text}\"\"\"

👉 Hãy TỔNG HỢP lại nội dung trên theo cấu trúc:

🩺 Triệu chứng liên quan:
- ...

🔍 Nguyên nhân có thể:
- ...

💡 Khuyến nghị chăm sóc:
- ...

⚠️ Khi nào cần đi khám:
- ...

📚 Nguồn:
- Vinmec: {link}

Yêu cầu:
- Không bịa thêm ngoài nội dung đã cho
- Không chẩn đoán chắc chắn
- Văn phong dễ hiểu, tiếng Việt
"""

# ==============================
# HOME
# ==============================
@app.route("/")
def home():
    return render_template("index.html", welcome=loi_chao())

# ==============================
# CHAT API
# ==============================
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"reply": "Bạn hãy nhập triệu chứng để mình hỗ trợ.\n\n" + canh_bao()})

    # NLP rút gọn từ khóa
    keywords = tach_tu_khoa(message)
    if not keywords:
        keywords = message.lower().strip()

    # 1️⃣ Tìm bài Vinmec
    results = tim_kiem_vinmec(keywords, limit=1, headless=True)
    if not results:
        return jsonify({"reply": "Không tìm được bài phù hợp trên Vinmec.\n\n" + canh_bao()})

    best = results[0]
    title = best["title"]
    link = best["link"]

    # 2️⃣ Lấy FULL nội dung bằng Selenium
    full_text = lay_noi_dung_vinmec_selenium(link, headless=True)
    if not full_text:
        return jsonify({
            "reply": f"Tìm được bài nhưng không lấy được nội dung.\nNguồn: {link}\n\n" + canh_bao()
        })

    # 3️⃣ ChatGPT tổng hợp
    prompt = build_prompt(message, title, link, full_text)

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_MSG},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )
        reply = resp.choices[0].message.content.strip()
    except Exception as e:
        reply = f"Lỗi khi gọi ChatGPT: {e}"

    return jsonify({"reply": reply + "\n\n" + canh_bao()})

# ==============================
# RUN
# ==============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
