"""التحقق من الترخيص عبر الخادم — نسخة ibrahim-timer"""
import os
import json
import urllib.request
import urllib.error

# ⚠️ عدّل هذا الرابط إلى رابط خدمتك على Render
SERVER_URL = os.environ.get(
    "IBRAHIM_SERVER_URL",
    "https://brahim-server.onrender.com"
)


def register_license(expiry: str, machine_id: str = "", timeout: int = 10) -> dict:
    """يطلب من السيرفر توليد كود جديد."""
    try:
        payload = json.dumps({
            "expiry": expiry,
            "machine_id": machine_id,
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{SERVER_URL}/register",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        if data.get("status") == "registered":
            return {
                "valid": True,
                "code": data.get("code"),
                "expiry": data.get("expiry"),
            }
        return {"valid": False, "error": data.get("error", "register_failed")}

    except Exception as e:
        return {"valid": False, "error": str(e)}


def verify_license(code: str, expiry: str = "", machine_id: str = "",
                   timeout: int = 10) -> dict:
    """
    يتحقق من الكود عبر السيرفر.
    إذا expiry مُرسل، السيرفر يتحقق منه مباشرة (المستخدم كتبه بنفسه).
    """
    try:
        payload = {
            "code": code,
            "machine_id": machine_id,
        }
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
            return {
                "valid": True,
                "expiry": data.get("expiry"),
                "server_time": data.get("server_time", 0),
            }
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
    """
    كلاس يرتبط بالسيرفر للتحقق من التاريخ والكود.
    المستخدم يكتب التاريخ والكود بنفسه، والسيرفر يتحقق منهما.
    """
    def __init__(self, expiry: str, code: str = ""):
        self.expiry = expiry
        self.code = code
        self.valid = False
        self.status = None  # 200 = صالح، 400 = منتهي/خاطئ
        self.error = None

    def start(self):
        """
        يتصل بالسيرفر للتحقق.
        يرجع 200 إذا صالح، 400 إذا منتهي/خاطئ.
        """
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
        """يسمح بـ time == 200 أو time == 400 بعد start()."""
        if isinstance(other, int):
            return self.status == other
        return False

    def __repr__(self):
        return (
            f"<ibrahim expiry='{self.expiry}' code='{self.code}' "
            f"valid={self.valid} status={self.status} error={self.error}>"
        )
