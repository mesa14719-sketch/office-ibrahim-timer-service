import os
import uuid
import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

# تخزين التراخيص في الذاكرة (للتطوير)
# في الإنتاج استخدم قاعدة بيانات
licenses = {}


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "ibrahim-timer",
        "status": "running",
        "endpoints": ["/health", "/register", "/verify_license"]
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/register", methods=["POST"])
def register():
    """
    يولد كود ترخيص جديد
    يتوقع: {"expiry": "2026-12-30", "machine_id": "xxx"}
    """
    data = request.get_json(silent=True) or {}
    expiry = data.get("expiry")
    machine_id = data.get("machine_id", "")

    if not expiry:
        return jsonify({"error": "expiry مطلوب"}), 400

    try:
        datetime.datetime.strptime(expiry, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "صيغة التاريخ غير صحيحة (YYYY-MM-DD)"}), 400

    # توليد كود فريد
    code = str(uuid.uuid4()).replace("-", "")[:16].upper()

    licenses[code] = {
        "expiry": expiry,
        "machine_id": machine_id,
        "created_at": datetime.datetime.utcnow().isoformat(),
        "active": True
    }

    return jsonify({
        "status": "registered",
        "code": code,
        "expiry": expiry
    }), 200


@app.route("/verify_license", methods=["POST"])
def verify_license():
    """
    يتحقق من الكود
    يتوقع: {"code": "XXXX", "machine_id": "xxx"}
    """
    data = request.get_json(silent=True) or {}
    code = data.get("code")
    machine_id = data.get("machine_id", "")

    if not code:
        return jsonify({"error": "code مطلوب"}), 400

    license_data = licenses.get(code)

    if not license_data:
        return jsonify({"error": "Invalid license code"}), 200

    if not license_data.get("active"):
        return jsonify({"error": "License revoked"}), 200

    # تحقق من التاريخ
    try:
        expiry_date = datetime.datetime.strptime(license_data["expiry"], "%Y-%m-%d")
        expiry_date = expiry_date.replace(hour=23, minute=59, second=59)
        if datetime.datetime.utcnow() > expiry_date:
            return jsonify({"error": "License expired"}), 200
    except Exception:
        return jsonify({"error": "Invalid expiry"}), 200

    return jsonify({
        "status": "valid",
        "expiry": license_data["expiry"],
        "server_time": datetime.datetime.utcnow().timestamp()
    }), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
