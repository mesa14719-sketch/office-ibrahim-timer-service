import os
import uuid
import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

# تخزين التراخيص في الذاكرة (code -> {expiry, machine_id, active, ...})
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
    يولد كود ترخيص جديد مربوط بتاريخ.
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
    يتحقق من الكود ويربطه بتاريخ واحد عند أول استخدام.
    يتوقع: {"code": "aghhhh", "expiry": "2026-12-31", "machine_id": "xxx"}

    القواعد:
    - أول مرة يُستخدم الكود: يُربط بالتاريخ المُرسل ويُخزَّن.
    - بعد ذلك: يجب أن يطابق التاريخ المُرسل التاريخ المخزّن، وإلا → invalid.
    - إذا لم يُرسل expiry: يقرأ التاريخ المخزّن (إن وُجد).
    """
    data = request.get_json(silent=True) or {}
    code = data.get("code")
    expiry = data.get("expiry")
    machine_id = data.get("machine_id", "")

    if not code or not str(code).strip():
        return jsonify({"status": "invalid", "error": "code مطلوب"}), 400

    code = str(code).strip()

    # ===== الحالة 1: المستخدم أرسل expiry =====
    if expiry:
        # تحقق من صيغة التاريخ
        try:
            expiry_date = datetime.datetime.strptime(str(expiry), "%Y-%m-%d")
            expiry_date = expiry_date.replace(hour=23, minute=59, second=59)
        except ValueError:
            return jsonify({
                "status": "invalid",
                "error": "صيغة التاريخ غير صحيحة (YYYY-MM-DD)"
            }), 400

        # إذا الكود غير مخزّن → اربطه بهذا التاريخ (أول استخدام)
        if code not in licenses:
            licenses[code] = {
                "expiry": expiry,
                "machine_id": machine_id,
                "created_at": datetime.datetime.utcnow().isoformat(),
                "active": True,
                "bound_at": datetime.datetime.utcnow().isoformat()
            }
        else:
            # الكود مخزّن مسبقاً → يجب أن يطابق التاريخ المخزّن
            stored = licenses[code].get("expiry")
            if stored != expiry:
                return jsonify({
                    "status": "invalid",
                    "error": "code_bound_to_different_expiry",
                    "stored_expiry": stored,
                    "sent_expiry": expiry
                }), 200
            if not licenses[code].get("active", True):
                return jsonify({
                    "status": "invalid",
                    "error": "License revoked"
                }), 200

        # تحقق من أن التاريخ لم ينتهِ (بتوقيت السيرفر)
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

    # ===== الحالة 2: بدون expiry → اقرأ من التخزين =====
    license_data = licenses.get(code)

    if not license_data:
        return jsonify({
            "status": "invalid",
            "error": "Invalid license code"
        }), 200

    if not license_data.get("active", True):
        return jsonify({
            "status": "invalid",
            "error": "License revoked"
        }), 200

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
