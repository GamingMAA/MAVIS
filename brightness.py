# ==========================================================
# MAVIS - BRIGHTNESS CONTROL
# commands/system/brightness.py
# ==========================================================

from __future__ import annotations

import subprocess
import sys


# ==========================================================
# CONFIGURATION
# ==========================================================

POWERSHELL_TIMEOUT = 5


# ==========================================================
# POWERSHELL
# ==========================================================

def _run_powershell(command: str) -> str | None:
    """
    Chạy PowerShell một cách an toàn.

    Không sử dụng thư viện Python WMI.
    Không để PowerShell chạy vô thời hạn.
    """

    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                command,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=POWERSHELL_TIMEOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

        if result.returncode != 0:
            return None

        return result.stdout.strip()

    except subprocess.TimeoutExpired:
        print("[BRIGHTNESS ERROR] PowerShell timeout.")
        return None

    except FileNotFoundError:
        print("[BRIGHTNESS ERROR] Không tìm thấy PowerShell.")
        return None

    except Exception as error:
        print(
            "[BRIGHTNESS ERROR] "
            f"{error}"
        )
        return None


# ==========================================================
# MAVIS BRIGHTNESS
# ==========================================================

class MavisBrightness:
    """
    Điều khiển độ sáng màn hình Windows.

    Hỗ trợ:

        - Đọc độ sáng hiện tại
        - Đặt độ sáng
        - Tăng độ sáng
        - Giảm độ sáng
        - Kiểm tra hỗ trợ

    Không cần:

        - import wmi
        - package WMI
        - package pywin32

    Sử dụng WMI có sẵn trong Windows thông qua PowerShell.
    """

    def __init__(self) -> None:
        self._supported: bool | None = None

    # ======================================================
    # GET BRIGHTNESS
    # ======================================================

    def get_brightness(self) -> int | None:
        """
        Đọc độ sáng hiện tại.

        Trả về:
            0 - 100

        Nếu không hỗ trợ:
            None
        """

        command = (
            "try { "
            "$monitor = Get-CimInstance "
            "-Namespace root/wmi "
            "-ClassName WmiMonitorBrightness "
            "| Select-Object -First 1; "
            "if ($null -eq $monitor) { exit 2 }; "
            "[Console]::Write("
            "$monitor.CurrentBrightness"
            ") "
            "} "
            "catch { exit 3 }"
        )

        output = _run_powershell(command)

        if output is None or output == "":
            self._supported = False
            return None

        try:
            value = int(output)

        except ValueError:
            self._supported = False

            print(
                "[BRIGHTNESS ERROR] "
                f"Dữ liệu độ sáng không hợp lệ: {output}"
            )

            return None

        value = max(
            0,
            min(100, value),
        )

        self._supported = True

        return value

    # ======================================================
    # SET BRIGHTNESS
    # ======================================================

    def set_brightness(
        self,
        percent: int | float,
    ) -> bool:
        """
        Đặt độ sáng theo phần trăm.

        Ví dụ:

            set_brightness(30)
            set_brightness(50)
            set_brightness(100)
        """

        try:
            percent = float(percent)

        except (TypeError, ValueError):
            print(
                "[BRIGHTNESS ERROR] "
                "Giá trị độ sáng không hợp lệ."
            )

            return False

        percent = max(
            0.0,
            min(100.0, percent),
        )

        target = round(percent)

        command = (
            "try { "
            "$methods = Get-CimInstance "
            "-Namespace root/wmi "
            "-ClassName WmiMonitorBrightnessMethods; "
            "if ($null -eq $methods) { exit 2 }; "
            f"$methods | ForEach-Object {{ "
            f"$_.WmiSetBrightness(5, {target}) "
            "}} "
            "} "
            "catch { exit 3 }"
        )

        result = _run_powershell(command)

        if result is None:
            self._supported = False
            return False

        self._supported = True

        return True

    # ======================================================
    # INCREASE
    # ======================================================

    def increase(
        self,
        amount: int | float = 10,
    ) -> int | None:
        """
        Tăng độ sáng.

        Mặc định:
            +10%
        """

        try:
            amount = float(amount)

        except (TypeError, ValueError):
            print(
                "[BRIGHTNESS ERROR] "
                "Giá trị tăng không hợp lệ."
            )

            return None

        current = self.get_brightness()

        if current is None:
            return None

        target = min(
            100.0,
            current + amount,
        )

        if not self.set_brightness(target):
            return None

        return round(target)

    # ======================================================
    # DECREASE
    # ======================================================

    def decrease(
        self,
        amount: int | float = 10,
    ) -> int | None:
        """
        Giảm độ sáng.

        Mặc định:
            -10%
        """

        try:
            amount = float(amount)

        except (TypeError, ValueError):
            print(
                "[BRIGHTNESS ERROR] "
                "Giá trị giảm không hợp lệ."
            )

            return None

        current = self.get_brightness()

        if current is None:
            return None

        target = max(
            0.0,
            current - amount,
        )

        if not self.set_brightness(target):
            return None

        return round(target)

    # ======================================================
    # SUPPORT CHECK
    # ======================================================

    def is_supported(self) -> bool:
        """
        Kiểm tra Windows có hỗ trợ điều khiển độ sáng hay không.
        """

        if self._supported is True:
            return True

        return self.get_brightness() is not None


# ==========================================================
# GLOBAL INSTANCE
# ==========================================================

_brightness = MavisBrightness()


# ==========================================================
# PUBLIC FUNCTIONS
# ==========================================================

def get_brightness() -> int | None:
    """
    Lấy độ sáng hiện tại.
    """

    return _brightness.get_brightness()


def set_brightness(
    percent: int | float,
) -> bool:
    """
    Đặt độ sáng.
    """

    return _brightness.set_brightness(percent)


def increase_brightness(
    amount: int | float = 10,
) -> int | None:
    """
    Tăng độ sáng.
    """

    return _brightness.increase(amount)


def decrease_brightness(
    amount: int | float = 10,
) -> int | None:
    """
    Giảm độ sáng.
    """

    return _brightness.decrease(amount)


def is_brightness_supported() -> bool:
    """
    Kiểm tra hỗ trợ điều khiển độ sáng.
    """

    return _brightness.is_supported()


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS BRIGHTNESS TEST")
    print("=" * 60)
    print()

    # ------------------------------------------------------
    # CHECK
    # ------------------------------------------------------

    current = get_brightness()

    if current is None:

        print(
            "[TEST] Không đọc được độ sáng."
        )

        print()

        print(
            "[TEST] Màn hình có thể không hỗ trợ "
            "Windows WMI Brightness."
        )

        print()

        print(
            "[TEST] Brightness engine FAILED."
        )

        print("=" * 60)

        sys.exit(1)

    # ------------------------------------------------------
    # RESULT
    # ------------------------------------------------------

    print(
        f"[TEST] Độ sáng hiện tại: {current}%"
    )

    print(
        "[TEST] Brightness control: SUPPORTED"
    )

    print()

    # ------------------------------------------------------
    # AVAILABLE FUNCTIONS
    # ------------------------------------------------------

    print("Các chức năng:")
    print("  1. Tăng 10%")
    print("  2. Giảm 10%")
    print("  3. Đặt 50%")
    print("  4. Đặt 100%")
    print()

    print(
        "Đây chỉ là kiểm tra kết nối Windows Brightness."
    )

    print(
        "Không tự thay đổi độ sáng."
    )

    print()

    print(
        "[TEST] Brightness engine READY."
    )

    print("=" * 60)