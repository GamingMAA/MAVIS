# ==========================================================
# MAVIS - CACHE MANAGER
# core/cache.py
# ==========================================================

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


# ==========================================================
# MAVIS ROOT
# ==========================================================

MAVIS_ROOT = Path(__file__).resolve().parent.parent

CACHE_DIRECTORY = MAVIS_ROOT / "cache"


# ==========================================================
# CACHE MANAGER
# ==========================================================

class MavisCache:
    """
    Bộ quản lý cache chung của MAVIS.

    Dữ liệu cache được lưu tại:

        MAVIS/cache/

    Ví dụ:

        MAVIS/cache/applications.json
    """

    def __init__(
        self,
        cache_directory: Path | None = None,
    ) -> None:

        self.cache_directory = (
            cache_directory
            if cache_directory is not None
            else CACHE_DIRECTORY
        )

        self._ensure_directory()

    # ======================================================
    # ENSURE DIRECTORY
    # ======================================================

    def _ensure_directory(self) -> None:
        """
        Tạo thư mục cache nếu chưa tồn tại.
        """

        try:
            self.cache_directory.mkdir(
                parents=True,
                exist_ok=True,
            )

        except Exception as error:
            print(
                "[CACHE ERROR] "
                f"Không thể tạo thư mục cache: {error}"
            )

    # ======================================================
    # GET FILE
    # ======================================================

    def get_file(
        self,
        name: str,
    ) -> Path:
        """
        Trả về đường dẫn file cache.

        Ví dụ:

            get_file("applications.json")

        -> MAVIS/cache/applications.json
        """

        filename = Path(name).name

        if not filename:
            raise ValueError(
                "Tên cache không được để trống."
            )

        return self.cache_directory / filename

    # ======================================================
    # EXISTS
    # ======================================================

    def exists(
        self,
        name: str,
    ) -> bool:
        """
        Kiểm tra cache có tồn tại hay không.
        """

        return self.get_file(name).is_file()

    # ======================================================
    # LOAD
    # ======================================================

    def load(
        self,
        name: str,
        default: Any = None,
    ) -> Any:
        """
        Đọc dữ liệu JSON từ cache.

        Nếu file không tồn tại hoặc lỗi:
            -> trả về default.
        """

        file_path = self.get_file(name)

        if not file_path.exists():
            return default

        try:

            with file_path.open(
                "r",
                encoding="utf-8",
            ) as file:

                return json.load(file)

        except Exception as error:

            print(
                "[CACHE WARNING] "
                f"Không đọc được {file_path.name}: {error}"
            )

            return default

    # ======================================================
    # SAVE
    # ======================================================

    def save(
        self,
        name: str,
        data: Any,
    ) -> bool:
        """
        Lưu dữ liệu vào JSON cache.
        """

        file_path = self.get_file(name)

        try:

            self._ensure_directory()

            # --------------------------------------------------
            # Ghi file tạm trước.
            #
            # Tránh trường hợp MAVIS đang ghi mà bị crash,
            # khiến file cache bị hỏng.
            # --------------------------------------------------

            temporary_file = file_path.with_suffix(
                ".tmp"
            )

            with temporary_file.open(
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    data,
                    file,
                    ensure_ascii=False,
                    indent=2,
                )

            temporary_file.replace(
                file_path
            )

            return True

        except Exception as error:

            print(
                "[CACHE ERROR] "
                f"Không thể lưu {file_path.name}: {error}"
            )

            return False

    # ======================================================
    # DELETE
    # ======================================================

    def delete(
        self,
        name: str,
    ) -> bool:
        """
        Xóa một cache.
        """

        file_path = self.get_file(name)

        if not file_path.exists():
            return True

        try:

            file_path.unlink()

            return True

        except Exception as error:

            print(
                "[CACHE ERROR] "
                f"Không thể xóa {file_path.name}: {error}"
            )

            return False

    # ======================================================
    # CLEAR
    # ======================================================

    def clear(self) -> bool:
        """
        Xóa toàn bộ file JSON trong thư mục cache.
        """

        if not self.cache_directory.exists():
            return True

        success = True

        try:

            for file_path in self.cache_directory.glob(
                "*.json"
            ):

                try:
                    file_path.unlink()

                except Exception:
                    success = False

        except Exception as error:

            print(
                "[CACHE ERROR] "
                f"Không thể xóa cache: {error}"
            )

            return False

        return success

    # ======================================================
    # DIRECTORY
    # ======================================================

    def get_directory(self) -> Path:
        """
        Trả về thư mục cache.
        """

        return self.cache_directory


# ==========================================================
# GLOBAL CACHE
# ==========================================================

cache = MavisCache()


# ==========================================================
# SIMPLE FUNCTIONS
# ==========================================================

def load_cache(
    name: str,
    default: Any = None,
) -> Any:
    return cache.load(
        name,
        default,
    )


def save_cache(
    name: str,
    data: Any,
) -> bool:
    return cache.save(
        name,
        data,
    )


def cache_exists(
    name: str,
) -> bool:
    return cache.exists(name)


def delete_cache(
    name: str,
) -> bool:
    return cache.delete(name)


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS CACHE TEST")
    print("=" * 60)
    print()

    print(
        f"[TEST] Cache directory:"
    )

    print(
        f"       {cache.get_directory()}"
    )

    print()

    test_file = "mavis_test.json"

    test_data = {
        "status": "OK",
        "message": "MAVIS cache is working.",
    }

    print(
        "[TEST] Đang ghi cache..."
    )

    if save_cache(
        test_file,
        test_data,
    ):

        print(
            "[TEST] Ghi cache thành công."
        )

    else:

        print(
            "[TEST] Ghi cache thất bại."
        )

    print()

    print(
        "[TEST] Đang đọc cache..."
    )

    loaded = load_cache(
        test_file
    )

    print(
        f"[TEST] Dữ liệu: {loaded}"
    )

    print()

    print(
        "[TEST] Đang xóa cache test..."
    )

    delete_cache(
        test_file
    )

    print(
        "[TEST] Cache Manager READY."
    )

    print("=" * 60)