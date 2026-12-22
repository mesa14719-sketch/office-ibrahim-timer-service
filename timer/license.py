"""التحقق من الترخيص عبر الخادم — نسخة هجينة (تاريخ + كود اختياري)"""
import os
import json
import urllib.request
import urllib.error

SERVER_URL = os.environ.get(
    "IBRAHIM_SERVER_URL",
    "https://brahim-server.onrender.com"
)


def _post(url: str, payload: dict, timeout: int = 10) -> dict:
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8"))
            return {"status": "invalid", "error": body.get("error", str(e))}
        except Exception:
            return {"status": "invalid", "error": f"HTTP {e.code}"}
    except urllib.error.URLError as e:
        return {"status": "invalid", "error": f"network: {e.reason}"}
    except Exception as e:
        return {"status": "invalid", "error": f"unknown: {e}"}


def verify_time(expiry: str, timeout: int = 10) -> dict:
    """التحقق من التاريخ فقط."""
    data = _post(f"{SERVER_URL}/verify_time", {"expiry": expiry}, timeout=timeout)
    if data.get("status") == "valid":
        return {"valid": True, "expiry": data.get("expiry"), "server_time": data.get("server_time", 0)}
    return {"valid": False, "error": data.get("error", "unknown")}


def verify_license(code: str, expiry: str = "", timeout: int = 10) -> dict:
    """التحقق من الكود (والتاريخ إذا مُرسل)."""
    payload = {"code": code}
    if expiry:
        payload["expiry"] = expiry
    data = _post(f"{SERVER_URL}/verify_license", payload, timeout=timeout)
    if data.get("status") == "valid":
        return {"valid": True, "expiry": data.get("expiry"), "server_time": data.get("server_time", 0)}
    return {"valid": False, "error": data.get("error", "unknown")}


def register_license(expiry: str, timeout: int = 10) -> dict:
    """توليد كود جديد للسيرفر (اختياري)."""
    # ملاحظة: /register غير موجود في server.py الحالي
    # إذا أردته، أضفه أو استخدم verify_license مباشرة
    return {"valid": False, "error": "use ibrahim(expiry, code) directly"}


class ibrahim:
    """
    التحقق من الوقت/الترخيص عبر السيرفر.
    - تاريخ فقط: ibrahim("2027-06-01")
    - تاريخ + كود: ibrahim("2027-06-01", code="aghhhh")
    """

    def __init__(self, expiry: str, code: str = ""):
        self.expiry = expiry
        self.code = code
        self.valid = False
        self.status = None
        self.error = None

    def start(self):
        if self.code:
            res = verify_license(self.code, expiry=self.expiry)
        else:
            res = verify_time(self.expiry)

        if res.get("valid"):
            self.valid = True
            self.status = 200
            return 200

        self.valid = False
        self.status = 400
        self.error = res.get("error")
        return 400

    def __eq__(self, other):
        if isinstance(other, int):
            return self.status == other
        return False

    def __repr__(self):
        return (
            f"<ibrahim expiry='{self.expiry}' code='{self.code}' "
            f"valid={self.valid} status={self.status} error={self.error}>"
        )
