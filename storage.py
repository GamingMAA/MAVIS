# ==========================================================
# MAVIS - STORAGE / LARGE FILE MANAGER
# commands/system/storage.py
# ==========================================================

from __future__ import annotations

import ctypes
import os
import string
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


# ==========================================================
# PROJECT ROOT
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==========================================================
# CACHE
# ==========================================================

try:
    from core.cache import load_cache, save_cache
except ImportError as error:
    raise RuntimeError(
        "Không thể tải core.cache. "
        "Hãy kiểm tra MAVIS/core/cache.py"
    ) from error


# ==========================================================
# CONFIGURATION
# ==========================================================

STORAGE_CACHE = "large_files.json"

# File nhỏ hơn mức này sẽ không được đưa vào danh sách.
# 100 MB là mức mặc định để tránh danh sách quá dài.
MIN_FILE_SIZE = 100 * 1024 * 1024

# Số lượng file tối đa giữ trong danh sách.
MAX_RESULTS = 100

# Các thư mục hệ thống nên bỏ qua.
SKIP_DIRECTORY_NAMES = {
    "$recycle.bin",
    "system volume information",
    "recovery",
    "config.msi",
}

# Các thư mục Windows quan trọng.
SKIP_DIRECTORY_PARTS = {
    "\\windows\\winsxs",
    "\\windows\\servicing",
    "\\windows\\softwaredistribution",
    "\\programdata\\microsoft\\windows defender",
}


# ==========================================================
# WINDOWS RECYCLE BIN
# ==========================================================

class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("wFunc", ctypes.c_uint),
        ("pFrom", ctypes.c_wchar_p),
        ("pTo", ctypes.c_wchar_p),
        ("fFlags", ctypes.c_ushort),
        ("fAnyOperationsAborted", ctypes.c_bool),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", ctypes.c_wchar_p),
    ]


FO_DELETE = 0x0003

FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_NOERRORUI = 0x0400


# ==========================================================
# DATA MODEL
# ==========================================================

@dataclass
class LargeFile:
    """
    Đại diện cho một file trong danh sách file lớn.
    """

    path: str
    size: int
    modified: float = 0.0

    @property
    def name(self) -> str:
        return Path(self.path).name

    @property
    def size_mb(self) -> float:
        return self.size / (
            1024 * 1024
        )

    @property
    def size_gb(self) -> float:
        return self.size / (
            1024 * 1024 * 1024
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "size": self.size,
            "modified": self.modified,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> LargeFile | None:

        if not isinstance(data, dict):
            return None

        path = data.get("path")
        size = data.get("size")

        if not path or size is None:
            return None

        try:
            size_int = int(size)
        except (TypeError, ValueError):
            return None

        try:
            modified = float(
                data.get(
                    "modified",
                    0.0,
                )
            )
        except (TypeError, ValueError):
            modified = 0.0

        return cls(
            path=str(path),
            size=size_int,
            modified=modified,
        )


# ==========================================================
# FORMAT SIZE
# ==========================================================

def format_size(
    size: int | float,
) -> str:
    """
    Chuyển byte thành dạng dễ đọc.

    Ví dụ:

        1024
        1 KB

        1073741824
        1.00 GB
    """

    value = float(size)

    units = (
        "B",
        "KB",
        "MB",
        "GB",
        "TB",
        "PB",
    )

    for unit in units:

        if value < 1024:
            if unit == "B":
                return f"{int(value)} {unit}"

            return f"{value:.2f} {unit}"

        value /= 1024

    return f"{value:.2f} PB"


# ==========================================================
# GET WINDOWS DRIVES
# ==========================================================

def get_windows_drives() -> list[Path]:
    """
    Lấy các ổ đĩa hiện có trên Windows.
    """

    drives: list[Path] = []

    for letter in string.ascii_uppercase:

        drive = Path(
            f"{letter}:\\"
        )

        try:

            if drive.exists():

                drives.append(
                    drive
                )

        except Exception:
            continue

    return drives


# ==========================================================
# DIRECTORY FILTER
# ==========================================================

def should_skip_directory(
    path: Path,
) -> bool:
    """
    Kiểm tra thư mục có nên bỏ qua hay không.
    """

    try:

        path_string = (
            str(path)
            .replace(
                "/",
                "\\",
            )
            .lower()
        )

        name = path.name.lower()

        if name in SKIP_DIRECTORY_NAMES:
            return True

        for part in SKIP_DIRECTORY_PARTS:

            if part in path_string:
                return True

        return False

    except Exception:

        return True


# ==========================================================
# FILE FILTER
# ==========================================================

def should_skip_file(
    path: Path,
) -> bool:
    """
    Kiểm tra file có nên bỏ qua hay không.
    """

    try:

        if not path.is_file():
            return True

        path_string = (
            str(path)
            .replace(
                "/",
                "\\",
            )
            .lower()
        )

        # --------------------------------------------------
        # Bỏ Recycle Bin.
        # --------------------------------------------------

        if "\\$recycle.bin\\" in path_string:
            return True

        # --------------------------------------------------
        # Bỏ System Volume Information.
        # --------------------------------------------------

        if (
            "\\system volume information\\"
            in path_string
        ):
            return True

        return False

    except Exception:

        return True


# ==========================================================
# STORAGE MANAGER
# ==========================================================

class MavisStorage:

    def __init__(self) -> None:

        self.files: list[
            LargeFile
        ] = []

        self.last_scan_time = 0.0

        self.loaded_from_cache = False

        self._load_cache()

    # ======================================================
    # LOAD CACHE
    # ======================================================

    def _load_cache(self) -> None:
        """
        Tải danh sách file lớn từ cache.

        Cache chỉ dùng để phản hồi nhanh.
        Khi quét mới, cache sẽ được cập nhật.
        """

        data = load_cache(
            STORAGE_CACHE,
            default=None,
        )

        if not isinstance(
            data,
            list,
        ):
            return

        result: list[
            LargeFile
        ] = []

        for item in data:

            large_file = (
                LargeFile.from_dict(
                    item
                )
            )

            if large_file is None:
                continue

            # --------------------------------------------------
            # Kiểm tra file còn tồn tại.
            # Không stat lại toàn bộ cache.
            # Chỉ loại file chắc chắn không tồn tại.
            # --------------------------------------------------

            try:

                if not Path(
                    large_file.path
                ).exists():

                    continue

            except Exception:

                continue

            result.append(
                large_file
            )

        result.sort(
            key=lambda item:
            item.size,
            reverse=True,
        )

        self.files = result[
            :MAX_RESULTS
        ]

        self.loaded_from_cache = bool(
            self.files
        )

    # ======================================================
    # SAVE CACHE
    # ======================================================

    def _save_cache(self) -> None:

        save_cache(
            STORAGE_CACHE,
            [
                item.to_dict()
                for item in self.files
            ],
        )

    # ======================================================
    # SCAN ONE DRIVE
    # ======================================================

    def _scan_drive(
        self,
        drive: Path,
        results: list[LargeFile],
    ) -> None:
        """
        Quét một ổ đĩa.

        Dùng os.scandir thay vì glob/rglob để
        giảm overhead khi có rất nhiều file.
        """

        stack: list[Path] = [
            drive
        ]

        while stack:

            current = stack.pop()

            if should_skip_directory(
                current
            ):
                continue

            try:

                with os.scandir(
                    current
                ) as entries:

                    for entry in entries:

                        try:

                            if entry.is_dir(
                                follow_symlinks=False
                            ):

                                directory = Path(
                                    entry.path
                                )

                                if not should_skip_directory(
                                    directory
                                ):

                                    stack.append(
                                        directory
                                    )

                                continue

                            if not entry.is_file(
                                follow_symlinks=False
                            ):
                                continue

                            file_path = Path(
                                entry.path
                            )

                            if should_skip_file(
                                file_path
                            ):
                                continue

                            try:

                                stat = (
                                    entry.stat(
                                        follow_symlinks=False
                                    )
                                )

                            except (
                                OSError,
                                PermissionError,
                            ):
                                continue

                            size = int(
                                stat.st_size
                            )

                            if size < MIN_FILE_SIZE:
                                continue

                            results.append(
                                LargeFile(
                                    path=str(
                                        file_path
                                    ),
                                    size=size,
                                    modified=float(
                                        stat.st_mtime
                                    ),
                                )
                            )

                            # --------------------------------------------------
                            # Giữ danh sách có kích thước hợp lý.
                            # --------------------------------------------------

                            if len(results) > (
                                MAX_RESULTS * 5
                            ):

                                results.sort(
                                    key=lambda item:
                                    item.size,
                                    reverse=True,
                                )

                                del results[
                                    MAX_RESULTS:
                                ]

                        except (
                            OSError,
                            PermissionError,
                            FileNotFoundError,
                        ):
                            continue

            except (
                OSError,
                PermissionError,
                FileNotFoundError,
            ):
                continue

    # ======================================================
    # SCAN
    # ======================================================

    def scan(self) -> list[LargeFile]:
        """
        Quét toàn bộ ổ đĩa và tìm file lớn.

        Kết quả được sắp xếp:
            lớn nhất -> nhỏ nhất
        """

        print(
            "[STORAGE] "
            "Đang phân tích các tệp dung lượng lớn..."
        )

        start = time.perf_counter()

        results: list[
            LargeFile
        ] = []

        drives = get_windows_drives()

        for drive in drives:

            print(
                f"[STORAGE] Đang quét {drive}..."
            )

            self._scan_drive(
                drive,
                results,
            )

        # --------------------------------------------------
        # Sort
        # --------------------------------------------------

        results.sort(
            key=lambda item:
            item.size,
            reverse=True,
        )

        # --------------------------------------------------
        # Remove duplicates
        # --------------------------------------------------

        unique: list[
            LargeFile
        ] = []

        seen: set[str] = set()

        for item in results:

            key = item.path.lower()

            if key in seen:
                continue

            seen.add(key)

            unique.append(
                item
            )

            if len(unique) >= MAX_RESULTS:
                break

        self.files = unique

        self.last_scan_time = time.time()

        self.loaded_from_cache = False

        self._save_cache()

        elapsed = (
            time.perf_counter()
            - start
        )

        print(
            "[STORAGE] "
            f"Tìm thấy {len(self.files)} tệp "
            f"trong {elapsed:.2f}s."
        )

        return list(
            self.files
        )

    # ======================================================
    # ANALYZE
    # ======================================================

    def analyze(
        self,
        force_scan: bool = True,
    ) -> list[LargeFile]:
        """
        Phân tích file lớn.

        Mặc định quét mới để đảm bảo danh sách
        chính xác nhất.
        """

        if force_scan:

            return self.scan()

        if self.files:

            return list(
                self.files
            )

        return self.scan()

    # ======================================================
    # GET FILE BY NUMBER
    # ======================================================

    def get_file(
        self,
        number: int,
    ) -> LargeFile | None:
        """
        Lấy file theo số thứ tự.

        Xóa 1 -> files[0]
        Xóa 2 -> files[1]
        """

        try:

            number = int(number)

        except (
            TypeError,
            ValueError,
        ):

            return None

        if number < 1:
            return None

        index = number - 1

        if index >= len(
            self.files
        ):
            return None

        return self.files[
            index
        ]

    # ======================================================
    # DISPLAY
    # ======================================================

    def display(
        self,
    ) -> None:

        if not self.files:

            print(
                "[STORAGE] "
                "Không có danh sách file."
            )

            return

        print()
        print(
            "=" * 70
        )

        print(
            "MAVIS - CÁC TỆP DUNG LƯỢNG LỚN"
        )

        print(
            "=" * 70
        )

        for index, item in enumerate(
            self.files,
            start=1,
        ):

            print(
                f"{index:>3}. "
                f"{item.name}"
            )

            print(
                f"     {format_size(item.size)}"
            )

            print(
                f"     {item.path}"
            )

        print(
            "=" * 70
        )
        print()

    # ======================================================
    # RECYCLE FILE
    # ======================================================

    @staticmethod
    def recycle_file(
        file_path: str,
    ) -> tuple[bool, str]:
        """
        Đưa file vào Windows Recycle Bin.

        Không xóa vĩnh viễn.

        Returns:

            (True, "success")

            (False, "running")

            (False, "not_found")

            (False, "error")
        """

        path = Path(
            file_path
        )

        # --------------------------------------------------
        # Kiểm tra tồn tại.
        # --------------------------------------------------

        try:

            if not path.exists():

                return (
                    False,
                    "not_found",
                )

        except Exception:

            return (
                False,
                "error",
            )

        # --------------------------------------------------
        # Không cho phép thư mục.
        # --------------------------------------------------

        try:

            if not path.is_file():

                return (
                    False,
                    "not_file",
                )

        except Exception:

            return (
                False,
                "error",
            )

        # --------------------------------------------------
        # SHFileOperation
        # --------------------------------------------------

        try:

            # Windows API yêu cầu chuỗi kết thúc
            # bằng hai null character.
            source = (
                str(path)
                + "\0\0"
            )

            operation = (
                SHFILEOPSTRUCTW()
            )

            operation.hwnd = None

            operation.wFunc = FO_DELETE

            operation.pFrom = source

            operation.pTo = None

            operation.fFlags = (
                FOF_ALLOWUNDO
                | FOF_NOCONFIRMATION
                | FOF_SILENT
                | FOF_NOERRORUI
            )

            operation.fAnyOperationsAborted = False

            operation.hNameMappings = None

            operation.lpszProgressTitle = None

            result = (
                ctypes.windll.shell32
                .SHFileOperationW(
                    ctypes.byref(
                        operation
                    )
                )
            )

            # --------------------------------------------------
            # 0 = success
            # --------------------------------------------------

            if result == 0:

                # --------------------------------------------------
                # Kiểm tra lại.
                # --------------------------------------------------

                try:

                    if not path.exists():

                        return (
                            True,
                            "success",
                        )

                except Exception:
                    pass

                # Một số trường hợp Windows có thể
                # xử lý chậm.
                return (
                    True,
                    "success",
                )

            # --------------------------------------------------
            # Windows error.
            #
            # Nếu file đang được process sử dụng,
            # SHFileOperation có thể thất bại.
            # Ta kiểm tra thêm process.
            # --------------------------------------------------

            if MavisStorage.is_file_running(
                path
            ):

                return (
                    False,
                    "running",
                )

            return (
                False,
                "error",
            )

        except Exception:

            if MavisStorage.is_file_running(
                path
            ):

                return (
                    False,
                    "running",
                )

            return (
                False,
                "error",
            )

    # ======================================================
    # CHECK RUNNING PROCESS
    # ======================================================

    @staticmethod
    def is_file_running(
        file_path: Path,
    ) -> bool:
        """
        Kiểm tra file có đang là executable của
        một process đang chạy hay không.

        Không dùng WMI.

        Phương pháp:

            tasklist
            + tên executable

        Đây là kiểm tra bảo thủ:
        nếu tên .exe đang chạy, coi như đang chạy.
        """

        try:

            if file_path.suffix.lower() != ".exe":
                return False

            executable_name = (
                file_path.name.lower()
            )

            result = subprocess.run(
                [
                    "tasklist",
                    "/FO",
                    "CSV",
                    "/NH",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                creationflags=(
                    subprocess.CREATE_NO_WINDOW
                ),
            )

            if result.returncode != 0:
                return False

            for line in result.stdout.splitlines():

                if not line.strip():
                    continue

                first_field = (
                    line.split(
                        '","',
                        1
                    )[0]
                    .strip()
                    .strip('"')
                    .lower()
                )

                if first_field == executable_name:

                    return True

            return False

        except Exception:

            return False

    # ======================================================
    # DELETE BY NUMBER
    # ======================================================

    def delete_number(
        self,
        number: int,
    ) -> tuple[bool, str, str | None]:
        """
        Đưa file theo số thứ tự vào Thùng rác.

        Returns:

            success:
                (True, "success", filename)

            running:
                (False, "running", filename)

            not found:
                (False, "not_found", None)

            error:
                (False, "error", filename)
        """

        item = self.get_file(
            number
        )

        if item is None:

            return (
                False,
                "not_found",
                None,
            )

        file_path = Path(
            item.path
        )

        filename = item.name

        success, reason = (
            self.recycle_file(
                str(file_path)
            )
        )

        if success:

            # --------------------------------------------------
            # Xóa khỏi danh sách hiện tại.
            # --------------------------------------------------

            self.files = [
                current
                for current in self.files
                if current.path.lower()
                != item.path.lower()
            ]

            self._save_cache()

            return (
                True,
                "success",
                filename,
            )

        if reason == "running":

            return (
                False,
                "running",
                filename,
            )

        if reason == "not_found":

            # File đã biến mất.
            self.files = [
                current
                for current in self.files
                if current.path.lower()
                != item.path.lower()
            ]

            self._save_cache()

            return (
                False,
                "not_found",
                filename,
            )

        return (
            False,
            "error",
            filename,
        )

    # ======================================================
    # REFRESH AFTER DELETE
    # ======================================================

    def refresh_cache_after_delete(
        self,
    ) -> None:

        self.files = [
            item
            for item in self.files
            if Path(
                item.path
            ).exists()
        ]

        self.files.sort(
            key=lambda item:
            item.size,
            reverse=True,
        )

        self._save_cache()


# ==========================================================
# GLOBAL INSTANCE
# ==========================================================

_storage = MavisStorage()


# ==========================================================
# PUBLIC API
# ==========================================================

def analyze_large_files(
    force_scan: bool = True,
) -> list[LargeFile]:

    return _storage.analyze(
        force_scan=force_scan
    )


def get_large_file(
    number: int,
) -> LargeFile | None:

    return _storage.get_file(
        number
    )


def delete_large_file(
    number: int,
) -> tuple[bool, str, str | None]:

    return _storage.delete_number(
        number
    )


def display_large_files() -> None:

    _storage.display()


def format_file_size(
    size: int | float,
) -> str:

    return format_size(size)


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 70)
    print("MAVIS STORAGE TEST")
    print("=" * 70)
    print()

    print(
        f"[TEST] Mức tối thiểu: "
        f"{format_size(MIN_FILE_SIZE)}"
    )

    print(
        f"[TEST] Ổ đĩa: "
        f"{', '.join(str(drive) for drive in get_windows_drives())}"
    )

    print()

    print(
        "[TEST] Đang phân tích file lớn..."
    )

    files = analyze_large_files(
        force_scan=True
    )

    print()

    if not files:

        print(
            "[TEST] Không tìm thấy file."
        )

    else:

        display_large_files()

    print()

    print(
        "[TEST] Không tự xóa file."
    )

    print(
        "[TEST] Không tự đưa file vào Thùng rác."
    )

    print(
        "[TEST] Storage engine READY."
    )

    print("=" * 70)