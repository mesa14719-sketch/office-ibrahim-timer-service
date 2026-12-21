"""التحقق من الترخيص عبر الخادم."""
import json
import urllib.request
import urllib.error

# ⚠️ ضع رابط خادمك هنا
SERVER_URL = "https://brahim-server.onrender.com"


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


def verify_license(code: str, machine_id: str = "", timeout: int = 10) -> dict:
    """يتحقق من الكود عبر الخادم."""
    try:
        payload = json.dumps({
            "code": code,
            "machine_id": machine_id,
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{SERVER_URL}/verify_license",
            data=payload,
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
