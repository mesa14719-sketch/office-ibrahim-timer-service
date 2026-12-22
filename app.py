import os
import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

# تخزين الأكواد (في الذاكرة — للتطوير)
licenses = {}


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "ibrahim-timer",
        "status": "running",
        "endpoints": ["/health", "/verify_time", "/verify_license"]
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


# ========== التحقق من التاريخ فقط ==========
@app.route("/verify_time", methods=["POST"])
def verify_time():
    data = request.get_json(silent=True) or {}
    expiry = data.get("expiry")

    if not expiry:
        return jsonify({"status": "invalid", "error": "expiry مطلوب"}), 400

    try:
        expiry_date = datetime.datetime.strptime(str(expiry), "%Y-%m-%d")
        expiry_date = expiry_date.replace(hour=23, minute=59, second=59)
    except ValueError:
        return jsonify({"status": "invalid", "error": "صيغة التاريخ غير صحيحة (YYYY-MM-DD)"}), 400

    now = datetime.datetime.utcnow()
    if now > expiry_date:
        return jsonify({
            "status": "invalid",
            "error": "License expired",
            "expiry": expiry,
            "server_time": now.timestamp()
        }), 200

    return jsonify({
        "status": "valid",
        "expiry": expiry,
        "server_time": now.timestamp()
    }), 200


# ========== التحقق من التاريخ + الكود ==========
@app.route("/verify_license", methods=["POST"])
def verify_license():
    data = request.get_json(silent=True) or {}
    code = data.get("code")
    expiry = data.get("expiry")

    if not code or not str(code).strip():
        return jsonify({"status": "invalid", "error": "code مطلوب"}), 400

    code = str(code).strip()

    # الحالة 1: تاريخ + كود
    if expiry:
        try:
            expiry_date = datetime.datetime.strptime(str(expiry), "%Y-%m-%d")
            expiry_date = expiry_date.replace(hour=23, minute=59, second=59)
        except ValueError:
            return jsonify({"status": "invalid", "error": "صيغة التاريخ غير صحيحة (YYYY-MM-DD)"}), 400

        if code not in licenses:
            licenses[code] = {
                "expiry": expiry,
                "created_at": datetime.datetime.utcnow().isoformat(),
                "active": True
            }
        else:
            stored = licenses[code].get("expiry")
            if stored != expiry:
                return jsonify({
                    "status": "invalid",
                    "error": "code_bound_to_different_expiry",
                    "stored_expiry": stored,
                    "sent_expiry": expiry
                }), 200
            if not licenses[code].get("active", True):
                return jsonify({"status": "invalid", "error": "License revoked"}), 200

        now = datetime.datetime.utcnow()
        if now > expiry_date:
            return jsonify({
                "status": "invalid",
                "error": "License expired",
                "expiry": expiry,
                "server_time": now.timestamp()
            }), 200

        return jsonify({
            "status": "valid",
            "expiry": expiry,
            "code": code,
            "server_time": now.timestamp()
        }), 200

    # الحالة 2: كود فقط (بدون تاريخ)
    license_data = licenses.get(code)
    if not license_data:
        return jsonify({"status": "invalid", "error": "Invalid license code"}), 200
    if not license_data.get("active", True):
        return jsonify({"status": "invalid", "error": "License revoked"}), 200

    try:
        expiry_date = datetime.datetime.strptime(license_data["expiry"], "%Y-%m-%d")
        expiry_date = expiry_date.replace(hour=23, minute=59, second=59)
        now = datetime.datetime.utcnow()
        if now > expiry_date:
            return jsonify({
                "status": "invalid",
                "error": "License expired",
                "expiry": license_data["expiry"]
            }), 200
    except Exception:
        return jsonify({"status": "invalid", "error": "Invalid expiry"}), 200

    return jsonify({
        "status": "valid",
        "expiry": license_data["expiry"],
        "server_time": datetime.datetime.utcnow().timestamp()
    }), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
