# ==========================================================
# MAVIS - APPLICATION CONTROL
# commands/system/applications.py
# ==========================================================

from __future__ import annotations

import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


# ==========================================================
# PROJECT ROOT / CACHE
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in os.sys.path:
    os.sys.path.insert(0, str(PROJECT_ROOT))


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

APPLICATION_CACHE = "applications.json"

SCAN_EXTENSIONS = {
    ".lnk",
    ".url",
    ".exe",
}

MAX_SCAN_DEPTH = 4

PROCESS_CACHE_SECONDS = 2.0


# ==========================================================
# WINDOWS SYSTEM APPLICATIONS
# ==========================================================

SYSTEM_APPLICATIONS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "paint": "mspaint.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "settings": "ms-settings:",
    "control panel": "control.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "powershell": "powershell.exe",
    "windows powershell": "powershell.exe",
    "terminal": "wt.exe",
    "windows terminal": "wt.exe",
    "registry": "regedit.exe",
    "registry editor": "regedit.exe",
    "snipping tool": "snippingtool.exe",
    "services": "services.msc",
    "device manager": "devmgmt.msc",
    "task scheduler": "taskschd.msc",
}


# ==========================================================
# APPLICATION
# ==========================================================

@dataclass
class Application:
    name: str
    path: str
    source: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "path": self.path,
            "source": self.source,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> Application | None:

        if not isinstance(data, dict):
            return None

        name = data.get("name")
        path = data.get("path")

        if not name or not path:
            return None

        return cls(
            name=str(name),
            path=str(path),
            source=str(data.get("source", "")),
        )


# ==========================================================
# NORMALIZE
# ==========================================================

def normalize_name(text: str) -> str:
    """
    Chuẩn hóa tên ứng dụng.

    Ví dụ:

        Google Chrome
        google-chrome
        GOOGLE CHROME.EXE

    đều có thể quy về dạng tìm kiếm tương tự nhau.
    """

    text = str(text).strip().lower()

    for extension in (
        ".lnk",
        ".url",
        ".exe",
    ):
        if text.endswith(extension):
            text = text[:-len(extension)]

    text = re.sub(
        r"[^a-z0-9à-ỹ]+",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


# ==========================================================
# APPLICATION MANAGER
# ==========================================================

class MavisApplications:

    def __init__(self) -> None:

        self.applications: list[Application] = []

        self._application_map: dict[
            str,
            Application,
        ] = {}

        self.loaded_from_cache = False

        self._load_cache()

    # ======================================================
    # CACHE
    # ======================================================

    def _load_cache(self) -> None:

        data = load_cache(
            APPLICATION_CACHE,
            default=None,
        )

        if not isinstance(data, list):
            return

        applications: list[Application] = []

        for item in data:

            application = (
                Application.from_dict(item)
            )

            if application is not None:
                applications.append(application)

        if not applications:
            return

        self.applications = applications

        self._rebuild_map()

        self.loaded_from_cache = True

    # ======================================================

    def _save_cache(self) -> None:

        save_cache(
            APPLICATION_CACHE,
            [
                application.to_dict()
                for application in self.applications
            ],
        )

    # ======================================================

    def _rebuild_map(self) -> None:

        self._application_map = {}

        for application in self.applications:

            key = normalize_name(
                application.name
            )

            if not key:
                continue

            if key not in self._application_map:

                self._application_map[key] = (
                    application
                )

    # ======================================================
    # DIRECTORIES
    # ======================================================

    def _get_scan_directories(self) -> list[Path]:

        directories: list[Path] = []

        user_profile = os.environ.get(
            "USERPROFILE"
        )

        app_data = os.environ.get(
            "APPDATA"
        )

        program_data = os.environ.get(
            "PROGRAMDATA"
        )

        public = os.environ.get(
            "PUBLIC"
        )

        if user_profile:

            profile = Path(
                user_profile
            )

            directories.append(
                profile / "Desktop"
            )

            directories.append(
                profile
                / "OneDrive"
                / "Desktop"
            )

        if public:

            directories.append(
                Path(public)
                / "Desktop"
            )

        if app_data:

            directories.append(
                Path(app_data)
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
            )

        if program_data:

            directories.append(
                Path(program_data)
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
            )

        result: list[Path] = []

        seen: set[str] = set()

        for directory in directories:

            key = str(
                directory
            ).lower()

            if key in seen:
                continue

            seen.add(key)

            if directory.exists():
                result.append(directory)

        return result

    # ======================================================
    # ADD APPLICATION
    # ======================================================

    def _add_application(
        self,
        name: str,
        path: str,
        source: str,
    ) -> None:

        name = str(name).strip()
        path = str(path).strip()

        if not name or not path:
            return

        normalized = normalize_name(
            name
        )

        if not normalized:
            return

        for application in self.applications:

            if (
                normalize_name(
                    application.name
                )
                == normalized
                and application.path.lower()
                == path.lower()
            ):
                return

        self.applications.append(
            Application(
                name=name,
                path=path,
                source=source,
            )
        )

    # ======================================================
    # SCAN DIRECTORY
    # ======================================================

    def _scan_directory(
        self,
        directory: Path,
    ) -> None:

        try:

            for root, dirs, files in os.walk(
                directory
            ):

                root_path = Path(root)

                try:

                    relative = (
                        root_path.relative_to(
                            directory
                        )
                    )

                    depth = len(
                        relative.parts
                    )

                except ValueError:

                    depth = 0

                if depth >= MAX_SCAN_DEPTH:
                    dirs[:] = []

                for filename in files:

                    extension = (
                        Path(filename)
                        .suffix
                        .lower()
                    )

                    if extension not in SCAN_EXTENSIONS:
                        continue

                    path = (
                        root_path
                        / filename
                    )

                    name = Path(
                        filename
                    ).stem

                    self._add_application(
                        name=name,
                        path=str(path),
                        source=str(directory),
                    )

        except Exception:
            pass

    # ======================================================
    # SYSTEM APPLICATIONS
    # ======================================================

    def _add_system_applications(self) -> None:

        for name, command in (
            SYSTEM_APPLICATIONS.items()
        ):

            self._add_application(
                name=name,
                path=command,
                source="Windows System",
            )

    # ======================================================
    # REFRESH
    # ======================================================

    def refresh(self) -> int:

        self.applications = []

        self._application_map = {}

        start = time.perf_counter()

        for directory in (
            self._get_scan_directories()
        ):
            self._scan_directory(
                directory
            )

        self._add_system_applications()

        self.applications.sort(
            key=lambda app:
            normalize_name(
                app.name
            )
        )

        self._rebuild_map()

        self._save_cache()

        elapsed = (
            time.perf_counter()
            - start
        )

        print(
            "[APPLICATIONS] "
            f"Đã quét {len(self.applications)} "
            f"ứng dụng trong {elapsed:.2f}s."
        )

        self.loaded_from_cache = False

        return len(
            self.applications
        )

    # ======================================================
    # FIND
    # ======================================================

    def find(
        self,
        name: str,
    ) -> Application | None:

        query = normalize_name(
            name
        )

        if not query:
            return None

        # --------------------------------------------------
        # Exact
        # --------------------------------------------------

        application = (
            self._application_map.get(
                query
            )
        )

        if application is not None:
            return application

        # --------------------------------------------------
        # Starts with
        # --------------------------------------------------

        for application in self.applications:

            app_name = normalize_name(
                application.name
            )

            if app_name.startswith(query):
                return application

        # --------------------------------------------------
        # Contains
        # --------------------------------------------------

        for application in self.applications:

            app_name = normalize_name(
                application.name
            )

            if query in app_name:
                return application

        return None

    # ======================================================
    # FIND WITH REFRESH
    # ======================================================

    def find_with_refresh(
        self,
        name: str,
    ) -> Application | None:

        application = self.find(
            name
        )

        if application is not None:
            return application

        # --------------------------------------------------
        # Không có trong cache:
        # quét lại toàn bộ.
        # --------------------------------------------------

        self.refresh()

        return self.find(
            name
        )

    # ======================================================
    # OPEN
    # ======================================================

    def open(
        self,
        name: str,
    ) -> bool:

        application = (
            self.find_with_refresh(
                name
            )
        )

        if application is None:

            print(
                "[APPLICATIONS] "
                f"Không tìm thấy: {name}"
            )

            return False

        path = application.path

        try:

            # --------------------------------------------------
            # Windows URI
            # --------------------------------------------------

            if path.startswith("ms-"):

                os.startfile(path)

                return True

            # --------------------------------------------------
            # MSC
            # --------------------------------------------------

            if path.lower().endswith(
                ".msc"
            ):

                subprocess.Popen(
                    [
                        "mmc.exe",
                        path,
                    ],
                    creationflags=(
                        subprocess.CREATE_NEW_PROCESS_GROUP
                    ),
                )

                return True

            # --------------------------------------------------
            # Normal app / shortcut
            # --------------------------------------------------

            os.startfile(
                path
            )

            return True

        except Exception as error:

            print(
                "[APPLICATIONS] "
                f"Không mở được {name}: {error}"
            )

            return False

    # ======================================================
    # GET RUNNING PROCESSES
    # ======================================================

    @staticmethod
    def _get_running_processes() -> list[dict[str, str]]:
        """
        Lấy danh sách process đang chạy bằng tasklist.

        Không cần WMI.
        Không cần thư viện ngoài.
        """

        try:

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
                return []

            processes: list[
                dict[str, str]
            ] = []

            for line in result.stdout.splitlines():

                line = line.strip()

                if not line:
                    continue

                # CSV đơn giản:
                # "chrome.exe","1234","Console","1","..."
                parts = [
                    item.strip().strip('"')
                    for item in line.split('","')
                ]

                if len(parts) < 2:
                    continue

                image_name = (
                    parts[0]
                    .strip('"')
                    .lower()
                )

                pid = (
                    parts[1]
                    .strip('"')
                )

                if not image_name:
                    continue

                processes.append(
                    {
                        "name": image_name,
                        "pid": pid,
                    }
                )

            return processes

        except Exception:
            return []

    # ======================================================
    # PROCESS NAME FROM APPLICATION
    # ======================================================

    def _get_candidate_process_names(
        self,
        application: Application,
    ) -> set[str]:
        """
        Tạo danh sách process có khả năng thuộc ứng dụng.

        Với file .exe:
            lấy trực tiếp tên exe.

        Với shortcut .lnk:
            cố gắng dùng PowerShell để đọc TargetPath.

        Với system app:
            dùng path trực tiếp.
        """

        candidates: set[str] = set()

        path = application.path

        # --------------------------------------------------
        # Direct executable
        # --------------------------------------------------

        if path.lower().endswith(
            ".exe"
        ):

            candidates.add(
                Path(path).name.lower()
            )

        # --------------------------------------------------
        # Shortcut
        # --------------------------------------------------

        elif path.lower().endswith(
            ".lnk"
        ):

            target = self._resolve_shortcut(
                path
            )

            if target:

                target_name = Path(
                    target
                ).name

                if target_name.lower().endswith(
                    ".exe"
                ):

                    candidates.add(
                        target_name.lower()
                    )

        # --------------------------------------------------
        # URL
        # --------------------------------------------------

        elif path.lower().endswith(
            ".url"
        ):
            pass

        # --------------------------------------------------
        # Other
        # --------------------------------------------------

        else:

            name = Path(
                path
            ).name

            if name.lower().endswith(
                ".exe"
            ):

                candidates.add(
                    name.lower()
                )

        return candidates

    # ======================================================
    # RESOLVE SHORTCUT
    # ======================================================

    @staticmethod
    def _resolve_shortcut(
        shortcut: str,
    ) -> str | None:
        """
        Lấy TargetPath của .lnk.

        Không dùng WMI.
        Dùng PowerShell của Windows.
        """

        script = (
            "$s=(New-Object -ComObject "
            "WScript.Shell).CreateShortcut("
            f"'{shortcut.replace(chr(39), chr(39) * 2)}'"
            "); "
            "$s.TargetPath"
        )

        try:

            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    script,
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
                return None

            target = (
                result.stdout.strip()
            )

            if not target:
                return None

            return target

        except Exception:
            return None

    # ======================================================
    # CLOSE
    # ======================================================

    def close(
        self,
        name: str,
    ) -> bool:
        """
        Đóng ứng dụng đang mở.

        Quy trình:

            1. Tìm tên ứng dụng trong cache.
            2. Lấy executable thật.
            3. Kiểm tra process đang chạy.
            4. Chỉ đóng process tương ứng.
        """

        application = (
            self.find_with_refresh(
                name
            )
        )

        if application is None:

            print(
                "[APPLICATIONS] "
                f"Không tìm thấy ứng dụng: {name}"
            )

            return False

        candidates = (
            self._get_candidate_process_names(
                application
            )
        )

        if not candidates:

            print(
                "[APPLICATIONS] "
                f"Không xác định được process của {name}."
            )

            return False

        processes = (
            self._get_running_processes()
        )

        matched_processes = [
            process
            for process in processes
            if process["name"].lower()
            in candidates
        ]

        if not matched_processes:

            print(
                "[APPLICATIONS] "
                f"{application.name} hiện không chạy."
            )

            return False

        success = False

        for process in matched_processes:

            pid = process["pid"]

            try:

                result = subprocess.run(
                    [
                        "taskkill",
                        "/PID",
                        pid,
                        "/T",
                        "/F",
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

                if result.returncode == 0:

                    success = True

                    print(
                        "[APPLICATIONS] "
                        f"Đã đóng {application.name} "
                        f"(PID {pid})."
                    )

            except Exception as error:

                print(
                    "[APPLICATIONS] "
                    f"Lỗi đóng {application.name}: "
                    f"{error}"
                )

        return success


# ==========================================================
# GLOBAL INSTANCE
# ==========================================================

_applications = MavisApplications()


# ==========================================================
# PUBLIC API
# ==========================================================

def open_application(
    name: str,
) -> bool:

    return _applications.open(
        name
    )


def close_application(
    name: str,
) -> bool:

    return _applications.close(
        name
    )


def find_application(
    name: str,
) -> Application | None:

    return _applications.find(
        name
    )


def refresh_applications() -> int:

    return _applications.refresh()


def list_applications() -> list[Application]:

    return _applications.list_applications()


def application_count() -> int:

    return _applications.count()


# ==========================================================
# ADD MISSING PUBLIC METHODS
# ==========================================================

def _list_applications(
    self,
) -> list[Application]:

    return list(
        self.applications
    )


def _application_count(
    self,
) -> int:

    return len(
        self.applications
    )


MavisApplications.list_applications = (
    _list_applications
)

MavisApplications.count = (
    _application_count
)


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS APPLICATION CONTROL TEST")
    print("=" * 60)
    print()

    if _applications.loaded_from_cache:

        print(
            "[TEST] Đã tải danh sách từ cache."
        )

    else:

        print(
            "[TEST] Chưa có cache."
        )

    print(
        f"[TEST] Số ứng dụng hiện có: "
        f"{_applications.count()}"
    )

    print()

    # ------------------------------------------------------
    # TEST FIND
    # ------------------------------------------------------

    print(
        "[TEST] Kiểm tra tìm ứng dụng..."
    )

    for query in (
        "notepad",
        "calculator",
        "explorer",
        "settings",
    ):

        application = (
            _applications.find_with_refresh(
                query
            )
        )

        if application is None:

            print(
                f"  [NOT FOUND] {query}"
            )

        else:

            print(
                f"  [FOUND] {query}"
            )

            print(
                f"          App: {application.name}"
            )

            print(
                f"          Path: {application.path}"
            )

    print()

    # ------------------------------------------------------
    # TEST PROCESS
    # ------------------------------------------------------

    print(
        "[TEST] Đang đọc process Windows..."
    )

    processes = (
        _applications._get_running_processes()
    )

    print(
        f"[TEST] Process đang chạy: "
        f"{len(processes)}"
    )

    print()

    # ------------------------------------------------------
    # NO AUTOMATIC OPEN/CLOSE
    # ------------------------------------------------------

    print(
        "[TEST] Không tự mở hoặc đóng ứng dụng."
    )

    print(
        "[TEST] Application engine READY."
    )

    print("=" * 60)