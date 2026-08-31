# ==========================================================
# MAVIS - VOLUME CONTROL
# commands/system/volume.py
# ==========================================================

from __future__ import annotations

import sys


# ==========================================================
# PYCAW
# ==========================================================

try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
except ImportError:
    print("[VOLUME ERROR] Chưa cài pycaw/comtypes.")
    print()
    print("Cài bằng lệnh:")
    print(
        r"C:\Users\hungr\AppData\Local\Python\pythoncore-3.14-64\python.exe "
        r"-m pip install pycaw comtypes"
    )
    sys.exit(1)


# ==========================================================
# MAVIS VOLUME
# ==========================================================

class MavisVolume:
    """
    Điều khiển âm lượng Windows.

    Hỗ trợ:
        - Đọc âm lượng hiện tại
        - Đặt âm lượng theo %
        - Tăng âm lượng theo %
        - Giảm âm lượng theo %
        - Tắt tiếng
        - Bật lại tiếng
        - Đảo trạng thái mute
    """

    def __init__(self) -> None:
        self.volume = None
        self._connect()

    # ======================================================
    # CONNECT WINDOWS AUDIO
    # ======================================================

    def _connect(self) -> bool:
        """
        Kết nối tới thiết bị phát âm thanh mặc định của Windows.

        Không sử dụng PowerShell.
        """

        try:
            devices = AudioUtilities.GetSpeakers()

            # --------------------------------------------------
            # Cách mới của pycaw
            # --------------------------------------------------
            try:
                self.volume = devices.EndpointVolume

                if self.volume is not None:
                    return True

            except Exception:
                pass

            # --------------------------------------------------
            # Fallback cho các phiên bản pycaw khác
            # --------------------------------------------------
            interface = devices.Activate(
                IAudioEndpointVolume._iid_,
                CLSCTX_ALL,
                None,
            )

            self.volume = interface.QueryInterface(
                IAudioEndpointVolume
            )

            return self.volume is not None

        except Exception as error:
            self.volume = None

            print(
                "[VOLUME ERROR] "
                f"Không kết nối được Windows Audio: {error}"
            )

            return False

    # ======================================================
    # ENSURE CONNECTION
    # ======================================================

    def _ensure_connection(self) -> bool:
        """
        Đảm bảo MAVIS vẫn kết nối được Windows Audio.
        """

        if self.volume is not None:
            return True

        return self._connect()

    # ======================================================
    # GET VOLUME
    # ======================================================

    def get_volume(self) -> int | None:
        """
        Trả về âm lượng hiện tại từ 0 đến 100.
        """

        if not self._ensure_connection():
            return None

        try:
            value = self.volume.GetMasterVolumeLevelScalar()

            percent = round(float(value) * 100)

            return max(0, min(100, percent))

        except Exception as error:
            print(
                "[VOLUME ERROR] "
                f"Không đọc được âm lượng: {error}"
            )

            self.volume = None

            return None

    # ======================================================
    # SET VOLUME
    # ======================================================

    def set_volume(self, percent: int | float) -> bool:
        """
        Đặt âm lượng chính xác theo %.

        Ví dụ:
            set_volume(50)
            set_volume(80)
        """

        if not self._ensure_connection():
            return False

        try:
            percent = float(percent)

            percent = max(
                0.0,
                min(100.0, percent),
            )

            self.volume.SetMasterVolumeLevelScalar(
                percent / 100.0,
                None,
            )

            return True

        except Exception as error:
            print(
                "[VOLUME ERROR] "
                f"Không đặt được âm lượng: {error}"
            )

            return False

    # ======================================================
    # INCREASE
    # ======================================================

    def increase(self, amount: int | float = 10) -> int | None:
        """
        Tăng âm lượng thêm một số %.

        Ví dụ:
            increase(10)
            increase(20)
        """

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            print("[VOLUME ERROR] Giá trị tăng âm lượng không hợp lệ.")
            return None

        current = self.get_volume()

        if current is None:
            return None

        target = min(
            100.0,
            current + amount,
        )

        if self.set_volume(target):
            return round(target)

        return None

    # ======================================================
    # DECREASE
    # ======================================================

    def decrease(self, amount: int | float = 10) -> int | None:
        """
        Giảm âm lượng một số %.

        Ví dụ:
            decrease(10)
            decrease(20)
        """

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            print("[VOLUME ERROR] Giá trị giảm âm lượng không hợp lệ.")
            return None

        current = self.get_volume()

        if current is None:
            return None

        target = max(
            0.0,
            current - amount,
        )

        if self.set_volume(target):
            return round(target)

        return None

    # ======================================================
    # MUTE
    # ======================================================

    def mute(self) -> bool:
        """
        Tắt tiếng Windows.
        """

        if not self._ensure_connection():
            return False

        try:
            self.volume.SetMute(
                1,
                None,
            )

            return True

        except Exception as error:
            print(
                "[VOLUME ERROR] "
                f"Không thể tắt tiếng: {error}"
            )

            return False

    # ======================================================
    # UNMUTE
    # ======================================================

    def unmute(self) -> bool:
        """
        Bật lại tiếng Windows.
        """

        if not self._ensure_connection():
            return False

        try:
            self.volume.SetMute(
                0,
                None,
            )

            return True

        except Exception as error:
            print(
                "[VOLUME ERROR] "
                f"Không thể bật tiếng: {error}"
            )

            return False

    # ======================================================
    # GET MUTE STATE
    # ======================================================

    def is_muted(self) -> bool | None:
        """
        Kiểm tra trạng thái mute.

        Trả về:
            True  = đang tắt tiếng
            False = đang bật tiếng
            None  = không đọc được trạng thái
        """

        if not self._ensure_connection():
            return None

        try:
            return bool(self.volume.GetMute())

        except Exception as error:
            print(
                "[VOLUME ERROR] "
                f"Không đọc được trạng thái mute: {error}"
            )

            self.volume = None

            return None

    # ======================================================
    # TOGGLE MUTE
    # ======================================================

    def toggle_mute(self) -> bool:
        """
        Đảo trạng thái mute.
        """

        if not self._ensure_connection():
            return False

        try:
            muted = bool(self.volume.GetMute())

            self.volume.SetMute(
                0 if muted else 1,
                None,
            )

            return True

        except Exception as error:
            print(
                "[VOLUME ERROR] "
                f"Không thể chuyển trạng thái mute: {error}"
            )

            return False


# ==========================================================
# GLOBAL INSTANCE
# ==========================================================

_volume = MavisVolume()


# ==========================================================
# SIMPLE FUNCTIONS
# ==========================================================

def get_volume() -> int | None:
    """
    Lấy âm lượng hiện tại.
    """
    return _volume.get_volume()


def set_volume(percent: int | float) -> bool:
    """
    Đặt âm lượng theo %.
    """
    return _volume.set_volume(percent)


def increase_volume(amount: int | float = 10) -> int | None:
    """
    Tăng âm lượng.
    """
    return _volume.increase(amount)


def decrease_volume(amount: int | float = 10) -> int | None:
    """
    Giảm âm lượng.
    """
    return _volume.decrease(amount)


def mute() -> bool:
    """
    Tắt tiếng.
    """
    return _volume.mute()


def unmute() -> bool:
    """
    Bật tiếng.
    """
    return _volume.unmute()


def is_muted() -> bool | None:
    """
    Kiểm tra trạng thái mute.
    """
    return _volume.is_muted()


def toggle_mute() -> bool:
    """
    Đảo trạng thái mute.
    """
    return _volume.toggle_mute()


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":
    print("=" * 60)
    print("MAVIS VOLUME TEST")
    print("=" * 60)
    print()

    # ------------------------------------------------------
    # TEST CONNECTION
    # ------------------------------------------------------

    current = get_volume()

    if current is None:
        print("[TEST] Không đọc được âm lượng.")
        print()
        print("[TEST] Volume engine FAILED.")
        print("=" * 60)
        sys.exit(1)

    # ------------------------------------------------------
    # VOLUME
    # ------------------------------------------------------

    print(f"[TEST] Âm lượng hiện tại: {current}%")

    # ------------------------------------------------------
    # MUTE STATE
    # ------------------------------------------------------

    muted = is_muted()

    if muted is True:
        print("[TEST] Trạng thái: MUTED")
    elif muted is False:
        print("[TEST] Trạng thái: UNMUTED")
    else:
        print("[TEST] Không xác định được trạng thái mute.")

    print()

    # ------------------------------------------------------
    # AVAILABLE FUNCTIONS
    # ------------------------------------------------------

    print("Các chức năng:")
    print("  1. Tăng 10%")
    print("  2. Giảm 10%")
    print("  3. Đặt 50%")
    print("  4. Tắt tiếng")
    print("  5. Bật tiếng")
    print("  6. Đảo trạng thái mute")
    print()

    print("Đây chỉ là kiểm tra kết nối Windows Audio.")
    print("Không tự thay đổi âm lượng.")
    print()

    print("[TEST] Volume engine READY.")
    print("=" * 60)
