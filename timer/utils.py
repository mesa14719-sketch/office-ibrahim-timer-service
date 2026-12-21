"""أدوات مساعدة."""
import hashlib
import platform
import os


def get_machine_id() -> str:
    """توليد machine_id ثابت للجهاز."""
    raw = f"{platform.node()}|{platform.machine()}|{platform.processor()}"
    try:
        if os.path.exists("/proc/cpuinfo"):
            with open("/proc/cpuinfo", "rb") as f:
                raw += hashlib.sha256(f.read(4096)).hexdigest()
    except Exception:
        pass
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def format_time(seconds: int) -> str:
    """تنسيق الوقت."""
    d = seconds // 86400
    h = (seconds % 86400) // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{d}ي {h}س {m}د {s}ث"
