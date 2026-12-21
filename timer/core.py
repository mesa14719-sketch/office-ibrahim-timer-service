"""
ibrahim — class للمؤقت + التحقق من الترخيص
"""
import threading
import datetime
import sys


class ibrahim:
    def __init__(self, expiry: str, code: str = None, interval: int = 60):
        self.expiry_str = expiry
        self.code = code
        self.interval = interval
        self._stop = threading.Event()
        self._thread = None
        self._valid = False
        self._reason = ""

        try:
            self.expiry = datetime.datetime.strptime(expiry, "%Y-%m-%d")
            self.expiry = self.expiry.replace(hour=23, minute=59, second=59)
        except ValueError:
            raise ValueError(f"❌ تاريخ غير صالح: {expiry} (استخدم YYYY-MM-DD)")

    def check_date(self) -> bool:
        if datetime.datetime.now() > self.expiry:
            self._reason = "expired"
            return False
        return True

    def check_code(self) -> bool:
        if not self.code:
            self._reason = "no_code"
            return False
        from .license import verify_license
        result = verify_license(self.code)
        if result.get("valid"):
            return True
        self._reason = result.get("error", "invalid_code")
        return False

    def check(self) -> bool:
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
        return f"{r // 86400}ي {(r % 86400) // 3600}س {(r % 3600) // 60}د {r % 60}ث"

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

    def status(self) -> int:
        if self.check_date():
            if self.code:
                if self.check_code():
                    return 200
                return 401
            return 200
        return 403
