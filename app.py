import os
from flask import Flask, request, jsonify

# استيراد الدالة الصحيحة
from ibrahim_timer.license import verify_license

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
    {"code": "ABC123", "machine_id": "اختياري"}
    """
    data = request.get_json(silent=True) or {}
    code = data.get("code")
    machine_id = data.get("machine_id", "")

    if not code:
        return jsonify({"valid": False, "error": "code مطلوب"}), 400

    try:
        result = verify_license(code, machine_id)
        
        if result.get("valid"):
            return jsonify({
                "status": "valid",
                "valid": True,
                "expiry": result.get("expiry"),
                "server_time": result.get("server_time")
            }), 200
        else:
            return jsonify({
                "status": "invalid",
                "valid": False,
                "error": result.get("error", "unknown")
            }), 200
            
    except Exception as e:
        return jsonify({"valid": False, "error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
