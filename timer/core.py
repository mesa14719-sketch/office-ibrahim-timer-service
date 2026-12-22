"""ibrahim — class للمؤقت + التحقق من الترخيص (محلياً)"""
import threading
import datetime
import sys


class ibrahim:
    """
    مؤقت مع تحقق من الترخيص (تاريخ + كود).
    المستخدم يكتب التاريخ والكود بنفسه، والمكتبة تتحقق منهما محلياً.
    """

    def __init__(self, expiry: str, code: str = None, interval: int = 60):
        self.expiry_str = expiry
        self.code = code
        self.interval = interval
        self._stop = threading.Event()
        self._thread = None
        self._valid = False
        self._reason = ""
        self._status = None  # 200 أو 400

        # تحويل التاريخ
        try:
            self.expiry = datetime.datetime.strptime(expiry, "%Y-%m-%d")
            self.expiry = self.expiry.replace(hour=23, minute=59, second=59)
        except ValueError:
            raise ValueError(f"❌ تاريخ غير صالح: {expiry} (استخدم YYYY-MM-DD)")

    def check_date(self) -> bool:
        """يتحقق إذا التاريخ لم ينته بعد."""
        now = datetime.datetime.now()
        if now > self.expiry:
            self._reason = "expired"
            return False
        return True

    def check_code(self) -> bool:
        """
        يتحقق من الكود محلياً: أي كود غير فارغ وطوله >= 3 مقبول.
        (تم إلغاء التحقق من الخادم الخارجي)
        """
        if not self.code or len(str(self.code).strip()) < 3:
            self._reason = "invalid_code"
            return False
        return True

    def check(self) -> bool:
        """يتحقق من التاريخ + الكود."""
        if not self.check_date():
            return False
        if self.code and not self.check_code():
            return False
        self._valid = True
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
        """
        يشغّل المؤقت — يتحقق فوراً.
        يرجع 200 إذا الترخيص صالح، أو 400 إذا منتهي/خاطئ.
        """
        if not self.check():
            self._status = 400
            return 400

        self._status = 200
        # شغّل حلقة التحقق الدوري في الخلفية
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return 200

    def _loop(self):
        """حلقة التحقق الدوري."""
        while not self._stop.is_set():
            if not self.check_date():
                self._stop.set()
                break
            if self.code and not self.check_code():
                self._stop.set()
                break
            self._stop.wait(self.interval)

    def stop(self):
        """إيقاف المؤقت."""
        self._stop.set()

    def __eq__(self, other):
        """
        يسمح بمقارنة الكائن مباشرة مع 200 أو 400:
        time == 200  →  True إذا كان الترخيص صالحاً
        """
        if isinstance(other, int):
            return self._status == other
        return False

    def __repr__(self):
        return (
            f"<ibrahim expiry='{self.expiry_str}' "
            f"code='{self.code}' status={self._status}>"
        )
