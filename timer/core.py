"""
ibrahim — class للمؤقت + التحقق من الترخيص
"""
import threading
import datetime
import sys


class ibrahim:
    """
    مؤقت مع تحقق من الترخيص.

    الاستخدام:
        ibrahim("2026-12-30").start()
    """

    def __init__(self, expiry: str, code: str = None, interval: int = 60):
        self.expiry_str = expiry
        self.code       = code
        self.interval   = interval

        self._stop   = threading.Event()
        self._thread = None
        self._valid  = False
        self._reason = ""
        self._dead   = False   # ترخيص ميت

        try:
            self.expiry = datetime.datetime.strptime(expiry, "%Y-%m-%d")
            self.expiry = self.expiry.replace(hour=23, minute=59, second=59)
        except ValueError:
            raise ValueError(f"❌ تاريخ غير صالح: {expiry} (استخدم YYYY-MM-DD)")

    def check_date(self) -> bool:
        now = datetime.datetime.now()
        if now > self.expiry:
            self._reason = "expired"
            self._dead = True
            return False
        return True

    def _get_machine_id(self) -> str:
        from .utils import get_machine_id
        return get_machine_id()

    def register(self) -> bool:
        """يسجل عند السيرفر ويأخذ كود جديد."""
        from .license import register_license

        machine_id = self._get_machine_id()
        result = register_license(self.expiry_str, machine_id)

        if result.get("valid") and result.get("code"):
            self.code = result["code"]
            print(f"🔑 تم توليد كود الترخيص: {self.code}")
            return True

        self._reason = result.get("error", "register_failed")
        return False

    def check_code(self) -> bool:
        if not self.code:
            self._reason = "no_code"
            return False

        from .license import verify_license
        result = verify_license(self.code, self._get_machine_id())

        if result.get("valid"):
            return True

        self._reason = result.get("error", "invalid_code")
        if self._reason in ("License expired", "License revoked", "Invalid license code"):
            self._dead = True
        return False

    def check(self) -> bool:
        if not self.check_date():
            return False

        # إذا ما في كود → سجّل عند السيرفر
        if not self.code:
            if not self.register():
                return False

        if not self.check_code():
            return False

        self._valid = True
        self._dead = False
        return True

    def remaining(self) -> int:
        delta = self.expiry - datetime.datetime.now()
        return max(0, int(delta.total_seconds()))

    def remaining_str(self) -> str:
        r = self.remaining()
        d = r // 86400
        h = (r % 86400) // 3600
        m = (r % 3600) // 60
        s = r % 60
        return f"{d}ي {h}س {m}د {s}ث"

    def start(self):
        if not self.check():
            print(f"❌ فشل التحقق: {self._reason}")
            sys.exit(1)

        print(f"✅ الترخيص صالح حتى: {self.expiry_str}")
        print(f"⏱️  المتبقي: {self.remaining_str()}")

        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def _loop(self):
        while not self._stop.is_set():
            if not self.check_date():
                print(f"\n❌ انتهى الترخيص: {self.expiry_str}")
                self._dead = True
                self._stop.set()
                break

            if self.code and not self.check_code():
                print(f"\n❌ فشل التحقق: {self._reason}")
                self._stop.set()
                break

            self._stop.wait(self.interval)

    def stop(self):
        self._stop.set()

    def is_valid(self) -> bool:
        return self.check()

    def is_dead(self) -> bool:
        """هل الترخيص ميت؟"""
        self.check()
        return self._dead

    def status(self) -> str:
        """
        يرجع:
            "valid"  = صالح
            "dead"   = ميت (منتهي أو ملغي)
            "error"  = خطأ اتصال أو غيره
        """
        if self.check():
            return "valid"
        if self._dead:
            return "dead"
        return "error"

    def __repr__(self):
        return f"<ibrahim expiry={self.expiry_str!r} code={self.code!r} valid={self._valid} dead={self._dead}>"
