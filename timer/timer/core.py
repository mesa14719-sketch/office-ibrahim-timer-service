"""
ibrahim — class للمؤقت + التحقق من الترخيص
"""
import time
import threading
import datetime
import sys


class ibrahim:
    """
    مؤقت مع تحقق من الترخيص (تاريخ + كود).

    الاستخدام:
        ibrahim("2026-12-30", code="ahmed").start()
    """

    # ============================================================
    # 🏗️ Constructor
    # ============================================================
    def __init__(self, expiry: str, code: str = None, interval: int = 60):
        """
        Args:
            expiry:   تاريخ الانتهاء (YYYY-MM-DD)
            code:     كود الترخيص (من المطور)
            interval: فاصل التحقق (ثوانٍ)
        """
        self.expiry_str = expiry
        self.code       = code
        self.interval   = interval

        self._stop  = threading.Event()
        self._thread = None
        self._valid  = False
        self._reason = ""

        # تحويل التاريخ
        try:
            self.expiry = datetime.datetime.strptime(expiry, "%Y-%m-%d")
            self.expiry = self.expiry.replace(hour=23, minute=59, second=59)
        except ValueError:
            raise ValueError(f"❌ تاريخ غير صالح: {expiry} (استخدم YYYY-MM-DD)")

    # ============================================================
    # ✅ تحقق من التاريخ
    # ============================================================
    def check_date(self) -> bool:
        """يتحقق إذا التاريخ لم ينته بعد."""
        now = datetime.datetime.now()
        if now > self.expiry:
            self._reason = "expired"
            return False
        return True

    # ============================================================
    # ✅ تحقق من الكود (الخادم)
    # ============================================================
    def check_code(self) -> bool:
        """يتحقق من الكود عبر الخادم."""
        if not self.code:
            self._reason = "no_code"
            return False

        from .license import verify_license
        result = verify_license(self.code)

        if result.get("valid"):
            return True

        self._reason = result.get("error", "invalid_code")
        return False

    # ============================================================
    # ✅ التحقق الكامل
    # ============================================================
    def check(self) -> bool:
        """يتحقق من التاريخ + الكود."""
        if not self.check_date():
            return False
        if self.code and not self.check_code():
            return False
        self._valid = True
        return True

    # ============================================================
    # ⏱️ الوقت المتبقي
    # ============================================================
    def remaining(self) -> int:
        """الوقت المتبقي (ثوانٍ)."""
        delta = self.expiry - datetime.datetime.now()
        return max(0, int(delta.total_seconds()))

    def remaining_str(self) -> str:
        """الوقت المتبقي (نص)."""
        r = self.remaining()
        d = r // 86400
        h = (r % 86400) // 3600
        m = (r % 3600) // 60
        s = r % 60
        return f"{d}ي {h}س {m}د {s}ث"

    # ============================================================
    # 🚀 start
    # ============================================================
    def start(self):
        """يشغّل المؤقت — يتحقق فوراً."""
        if not self.check():
            print(f"❌ فشل التحقق: {self._reason}")
            sys.exit(1)

        print(f"✅ الترخيص صالح حتى: {self.expiry_str}")
        print(f"⏱️  المتبقي: {self.remaining_str()}")

        # شغّل loop (في الخلفية)
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def _loop(self):
        """حلقة التحقق الدوري."""
        while not self._stop.is_set():
            if not self.check_date():
                print(f"\n❌ انتهى الترخيص: {self.expiry_str}")
                self._stop.set()
                break

            if self.code and not self.check_code():
                print(f"\n❌ فشل التحقق: {self._reason}")
                self._stop.set()
                break

            self._stop.wait(self.interval)

    def stop(self):
        """يوقف المؤقت."""
        self._stop.set()

    # ============================================================
    # 🔍 الحالة
    # ============================================================
    def is_valid(self) -> bool:
        """هل الترخيص صالح الآن؟"""
        return self.check()

    def status(self) -> int:
        """
        يرجع:
            200 = صالح
            401 = كود خاطئ
            403 = منتهي
            404 = خطأ اتصال
        """
        if self.check_date():
            if self.code:
                if self.check_code():
                    return 200
                return 401
            return 200
        return 403

    # ============================================================
    # 📊 repr
    # ============================================================
    def __repr__(self):
        return f"<ibrahim expiry={self.expiry_str!r} code={self.code!r} valid={self._valid}>"
