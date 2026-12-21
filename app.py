import os
from flask import Flask, request, jsonify

# استيراد منطق المكتبة الموجود عندك
# ← عدّل هنا حسب اسم الدالة الفعلية في timer/license.py
from timer.license import check_license  # مثال: check_license(date, code)

app = Flask(__name__)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "ibrahim-timer",
        "status": "running",
        "endpoints": ["/health", "/verify"]
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/verify", methods=["POST"])
def verify():
    """
    يتوقع JSON بالشكل:
    {"date": "2026-12-31", "code": "ABC123"}
    """
    data = request.get_json(silent=True) or {}
    date = data.get("date")
    code = data.get("code")

    if not date or not code:
        return jsonify({"valid": False, "error": "date و code مطلوبان"}), 400

    try:
        # ← عدّل هنا حسب طريقة استدعاء الدالة عندك
        result = check_license(date, code)
        return jsonify({"valid": bool(result), "date": date}), 200
    except Exception as e:
        return jsonify({"valid": False, "error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
