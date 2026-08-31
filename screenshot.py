# ==========================================================
# MAVIS - SCREENSHOT
# commands/system/screenshot.py
# ==========================================================

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os
import sys


# ==========================================================
# PILLOW
# ==========================================================

try:
    from PIL import ImageGrab
except ImportError:
    print("[SCREENSHOT ERROR] Chưa cài Pillow.")
    print()
    print("Cài bằng lệnh:")
    print(
        r"C:\Users\hungr\AppData\Local\Python\pythoncore-3.14-64\python.exe "
        r"-m pip install Pillow"
    )
    sys.exit(1)


# ==========================================================
# MAVIS SCREENSHOT
# ==========================================================

class MavisScreenshot:
    """
    Chức năng chụp màn hình cho MAVIS.

    Ảnh được lưu tại:

        Pictures/
        └── Mavis screenshot/

    Nếu thư mục chưa tồn tại:
        -> tự động tạo.

    Nếu thư mục đã tồn tại:
        -> sử dụng thư mục hiện tại.
    """

    def __init__(self) -> None:
        self.save_directory = self._get_save_directory()

    # ======================================================
    # GET WINDOWS PICTURES DIRECTORY
    # ======================================================

    def _get_pictures_directory(self) -> Path:
        """
        Lấy thư mục Pictures của tài khoản Windows hiện tại.
        """

        user_profile = os.environ.get("USERPROFILE")

        if user_profile:
            return Path(user_profile) / "Pictures"

        return Path.home() / "Pictures"

    # ======================================================
    # GET SAVE DIRECTORY
    # ======================================================

    def _get_save_directory(self) -> Path:
        """
        Lấy thư mục:

            Pictures/Mavis screenshot

        Nếu chưa tồn tại thì tự động tạo.
        """

        pictures_directory = self._get_pictures_directory()

        save_directory = (
            pictures_directory / "Mavis screenshot"
        )

        try:
            save_directory.mkdir(
                parents=True,
                exist_ok=True,
            )

        except Exception as error:
            print(
                "[SCREENSHOT ERROR] "
                f"Không thể tạo thư mục lưu ảnh: {error}"
            )

        return save_directory

    # ======================================================
    # GENERATE FILE PATH
    # ======================================================

    def _generate_file_path(self) -> Path:
        """
        Tạo tên file screenshot.

        Ví dụ:

            MAVIS_Screenshot_2026-08-31_15-30-25.png
        """

        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        file_path = (
            self.save_directory
            / f"MAVIS_Screenshot_{timestamp}.png"
        )

        # --------------------------------------------------
        # Tránh trùng tên nếu chụp nhiều ảnh trong cùng
        # một giây.
        # --------------------------------------------------

        counter = 1

        while file_path.exists():
            file_path = (
                self.save_directory
                / (
                    f"MAVIS_Screenshot_"
                    f"{timestamp}_{counter}.png"
                )
            )

            counter += 1

        return file_path

    # ======================================================
    # TAKE SCREENSHOT
    # ======================================================

    def capture(self) -> Path | None:
        """
        Chụp toàn bộ màn hình và lưu thành PNG.

        Trả về:
            Path của ảnh nếu thành công.
            None nếu thất bại.
        """

        try:
            image = ImageGrab.grab(
                all_screens=True
            )

            file_path = self._generate_file_path()

            image.save(
                file_path,
                format="PNG",
            )

            return file_path

        except Exception as error:
            print(
                "[SCREENSHOT ERROR] "
                f"Không thể chụp màn hình: {error}"
            )

            return None

    # ======================================================
    # GET SAVE DIRECTORY
    # ======================================================

    def get_save_directory(self) -> Path:
        """
        Trả về thư mục lưu screenshot.
        """

        return self.save_directory


# ==========================================================
# GLOBAL INSTANCE
# ==========================================================

_screenshot = MavisScreenshot()


# ==========================================================
# PUBLIC FUNCTIONS
# ==========================================================

def take_screenshot() -> Path | None:
    """
    Chụp màn hình.

    Ảnh được lưu vào:

        Pictures/Mavis screenshot/
    """

    return _screenshot.capture()


def get_screenshot_directory() -> Path:
    """
    Lấy đường dẫn thư mục lưu screenshot.
    """

    return _screenshot.get_save_directory()


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS SCREENSHOT TEST")
    print("=" * 60)
    print()

    # ------------------------------------------------------
    # SHOW SAVE DIRECTORY
    # ------------------------------------------------------

    directory = get_screenshot_directory()

    print("[TEST] Thư mục lưu ảnh:")
    print(f"       {directory}")
    print()

    # ------------------------------------------------------
    # TAKE SCREENSHOT
    # ------------------------------------------------------

    print("[TEST] Đang chụp màn hình...")

    screenshot = take_screenshot()

    print()

    # ------------------------------------------------------
    # RESULT
    # ------------------------------------------------------

    if screenshot is None:
        print("[TEST] Không thể chụp màn hình.")
        print()
        print("[TEST] Screenshot engine FAILED.")
        print("=" * 60)

        sys.exit(1)

    print("[TEST] Chụp màn hình thành công.")
    print()
    print("[TEST] File:")
    print(f"       {screenshot}")
    print()
    print("[TEST] Screenshot engine READY.")
    print("=" * 60)
