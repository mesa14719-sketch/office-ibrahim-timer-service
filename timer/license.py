"""التحقق من الترخيص عبر الخادم — بلا تحقق محلي"""
import os
import json
import urllib.request
import urllib.error

SERVER_URL = os.environ.get(
    "IBRAHIM_SERVER_URL",
    "https://brahim-server.onrender.com"
)


def register_license(expiry: str, machine_id: str = "", timeout: int = 10) -> dict:
    try:
        payload = json.dumps({"expiry": expiry, "machine_id": machine_id}).encode("utf-8")
        req = urllib.request.Request(
            f"{SERVER_URL}/register",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("status") == "registered":
            return {"valid": True, "code": data.get("code"), "expiry": data.get("expiry")}
        return {"valid": False, "error": data.get("error", "register_failed")}
    except Exception as e:
        return {"valid": False, "error": str(e)}


def verify_license(code: str, expiry: str = "", machine_id: str = "", timeout: int = 10) -> dict:
    try:
        payload = {"code": code, "machine_id": machine_id}
        if expiry:
            payload["expiry"] = expiry
        req = urllib.request.Request(
            f"{SERVER_URL}/verify_license",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("status") == "valid":
            return {"valid": True, "expiry": data.get("expiry"), "server_time": data.get("server_time", 0)}
        return {"valid": False, "error": data.get("error", "unknown")}
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8"))
            return {"valid": False, "error": body.get("error", str(e))}
        except Exception:
            return {"valid": False, "error": f"HTTP {e.code}"}
    except urllib.error.URLError as e:
        return {"valid": False, "error": f"network: {e.reason}"}
    except Exception as e:
        return {"valid": False, "error": f"unknown: {e}"}


class ibrahim:
    """لا يفحص التاريخ محلياً. يعتمد فقط على رد السيرفر."""

    def __init__(self, expiry: str, code: str = ""):
        self.expiry = expiry
        self.code = code
        self.valid = False
        self.status = None
        self.error = None

    def start(self):
        res = verify_license(self.code, expiry=self.expiry)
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
        return f"<ibrahim expiry='{self.expiry}' code='{self.code}' valid={self.valid} status={self.status} error={self.error}>"
