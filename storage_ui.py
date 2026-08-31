# ==========================================================
# MAVIS - STORAGE UI
# ui/storage_ui.py
# ==========================================================

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any


# ==========================================================
# COLORS
# ==========================================================

BG_COLOR = "#000000"
FG_COLOR = "#FFFFFF"
ENTRY_BG = "#111111"
BORDER_COLOR = "#333333"


# ==========================================================
# STORAGE WINDOW
# ==========================================================

class StorageWindow:
    """
    Cửa sổ hiển thị các tệp dung lượng lớn của MAVIS.

    Chức năng:
        - Hiển thị danh sách file
        - Hiển thị số thứ tự
        - Hiển thị tên file
        - Hiển thị dung lượng
        - Hiển thị đường dẫn
        - Hiển thị trạng thái
        - Cập nhật danh sách
        - Không trực tiếp xóa file
    """

    def __init__(
        self,
        parent: tk.Misc | None = None,
    ) -> None:

        self.parent = parent

        self.window: tk.Toplevel | tk.Tk | None = None

        self.tree: ttk.Treeview | None = None

        self.status_label: tk.Label | None = None

        self.files: list[Any] = []

        self._create_window()

    # ======================================================
    # CREATE WINDOW
    # ======================================================

    def _create_window(self) -> None:

        if self.parent is not None:

            self.window = tk.Toplevel(
                self.parent
            )

        else:

            self.window = tk.Tk()

        self.window.title(
            "MAVIS - Tệp dung lượng lớn"
        )

        self.window.configure(
            bg=BG_COLOR
        )

        self.window.geometry(
            "1100x600"
        )

        self.window.minsize(
            800,
            400
        )

        # --------------------------------------------------
        # Không cho cửa sổ nằm ngoài màn hình.
        # --------------------------------------------------

        self.window.protocol(
            "WM_DELETE_WINDOW",
            self.close,
        )

        self._configure_style()

        self._create_widgets()

    # ======================================================
    # STYLE
    # ======================================================

    def _configure_style(self) -> None:

        style = ttk.Style()

        try:
            style.theme_use(
                "clam"
            )
        except tk.TclError:
            pass

        # --------------------------------------------------
        # Treeview
        # --------------------------------------------------

        style.configure(
            "Mavis.Treeview",
            background=ENTRY_BG,
            foreground=FG_COLOR,
            fieldbackground=ENTRY_BG,
            borderwidth=0,
            relief="flat",
            rowheight=30,
            font=(
                "Segoe UI",
                10,
            ),
        )

        style.configure(
            "Mavis.Treeview.Heading",
            background=BG_COLOR,
            foreground=FG_COLOR,
            borderwidth=1,
            relief="solid",
            font=(
                "Segoe UI",
                10,
                "bold",
            ),
        )

        style.map(
            "Mavis.Treeview",
            background=[
                (
                    "selected",
                    "#222222",
                )
            ],
            foreground=[
                (
                    "selected",
                    FG_COLOR,
                )
            ],
        )

    # ======================================================
    # CREATE WIDGETS
    # ======================================================

    def _create_widgets(self) -> None:

        assert self.window is not None

        # --------------------------------------------------
        # Main frame
        # --------------------------------------------------

        main_frame = tk.Frame(
            self.window,
            bg=BG_COLOR,
        )

        main_frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=15,
        )

        # --------------------------------------------------
        # Title
        # --------------------------------------------------

        title = tk.Label(
            main_frame,
            text=(
                "MAVIS - TỆP DUNG LƯỢNG LỚN"
            ),
            bg=BG_COLOR,
            fg=FG_COLOR,
            font=(
                "Segoe UI",
                16,
                "bold",
            ),
            anchor="w",
        )

        title.pack(
            fill="x",
            pady=(
                0,
                12,
            ),
        )

        # --------------------------------------------------
        # Instruction
        # --------------------------------------------------

        instruction = tk.Label(
            main_frame,
            text=(
                'Nói "Xóa 1", "Xóa 2", "Xóa 3"... '
                "để đưa tệp tương ứng vào Thùng rác."
            ),
            bg=BG_COLOR,
            fg=FG_COLOR,
            font=(
                "Segoe UI",
                10,
            ),
            anchor="w",
        )

        instruction.pack(
            fill="x",
            pady=(
                0,
                10,
            ),
        )

        # --------------------------------------------------
        # Table frame
        # --------------------------------------------------

        table_frame = tk.Frame(
            main_frame,
            bg=BG_COLOR,
        )

        table_frame.pack(
            fill="both",
            expand=True,
        )

        # --------------------------------------------------
        # Columns
        # --------------------------------------------------

        columns = (
            "number",
            "name",
            "size",
            "path",
            "status",
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            style="Mavis.Treeview",
            selectmode="browse",
        )

        # --------------------------------------------------
        # Headings
        # --------------------------------------------------

        self.tree.heading(
            "number",
            text="#",
        )

        self.tree.heading(
            "name",
            text="TÊN TỆP",
        )

        self.tree.heading(
            "size",
            text="DUNG LƯỢNG",
        )

        self.tree.heading(
            "path",
            text="ĐƯỜNG DẪN",
        )

        self.tree.heading(
            "status",
            text="TRẠNG THÁI",
        )

        # --------------------------------------------------
        # Column widths
        # --------------------------------------------------

        self.tree.column(
            "number",
            width=50,
            minwidth=50,
            anchor="center",
            stretch=False,
        )

        self.tree.column(
            "name",
            width=250,
            minwidth=150,
            anchor="w",
        )

        self.tree.column(
            "size",
            width=120,
            minwidth=100,
            anchor="center",
            stretch=False,
        )

        self.tree.column(
            "path",
            width=450,
            minwidth=200,
            anchor="w",
        )

        self.tree.column(
            "status",
            width=180,
            minwidth=120,
            anchor="center",
            stretch=False,
        )

        # --------------------------------------------------
        # Scrollbar
        # --------------------------------------------------

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview,
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.tree.pack(
            side="left",
            fill="both",
            expand=True,
        )

        scrollbar.pack(
            side="right",
            fill="y",
        )

        # --------------------------------------------------
        # Bottom status
        # --------------------------------------------------

        self.status_label = tk.Label(
            main_frame,
            text="Chưa có dữ liệu.",
            bg=BG_COLOR,
            fg=FG_COLOR,
            font=(
                "Segoe UI",
                10,
            ),
            anchor="w",
        )

        self.status_label.pack(
            fill="x",
            pady=(
                10,
                0,
            ),
        )

    # ======================================================
    # FORMAT SIZE
    # ======================================================

    @staticmethod
    def format_size(
        size: int | float,
    ) -> str:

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

    # ======================================================
    # GET FILE VALUE
    # ======================================================

    @staticmethod
    def _get_value(
        item: Any,
        name: str,
        default: Any = None,
    ) -> Any:

        if hasattr(
            item,
            name,
        ):

            return getattr(
                item,
                name,
            )

        if isinstance(
            item,
            dict,
        ):

            return item.get(
                name,
                default,
            )

        return default

    # ======================================================
    # SET FILES
    # ======================================================

    def set_files(
        self,
        files: list[Any],
    ) -> None:

        self.files = list(
            files
        )

        self._refresh_table()

    # ======================================================
    # REFRESH TABLE
    # ======================================================

    def _refresh_table(self) -> None:

        if self.tree is None:
            return

        # --------------------------------------------------
        # Xóa dữ liệu cũ
        # --------------------------------------------------

        for item_id in self.tree.get_children():

            self.tree.delete(
                item_id
            )

        # --------------------------------------------------
        # Thêm dữ liệu mới
        # --------------------------------------------------

        for index, file_item in enumerate(
            self.files,
            start=1,
        ):

            name = self._get_value(
                file_item,
                "name",
                "",
            )

            path = self._get_value(
                file_item,
                "path",
                "",
            )

            size = self._get_value(
                file_item,
                "size",
                0,
            )

            status = self._get_value(
                file_item,
                "status",
                "",
            )

            try:

                formatted_size = (
                    self.format_size(
                        size
                    )
                )

            except Exception:

                formatted_size = (
                    str(size)
                )

            self.tree.insert(
                "",
                "end",
                values=(
                    index,
                    name,
                    formatted_size,
                    path,
                    status,
                ),
            )

        # --------------------------------------------------
        # Status
        # --------------------------------------------------

        self._update_count()

    # ======================================================
    # UPDATE COUNT
    # ======================================================

    def _update_count(self) -> None:

        if self.status_label is None:
            return

        count = len(
            self.files
        )

        if count == 0:

            self.status_label.config(
                text=(
                    "Không tìm thấy tệp "
                    "phù hợp."
                )
            )

        else:

            self.status_label.config(
                text=(
                    f"Có {count} tệp "
                    "trong danh sách."
                )
            )

    # ======================================================
    # UPDATE STATUS
    # ======================================================

    def update_status(
        self,
        message: str,
    ) -> None:

        if self.status_label is None:
            return

        self.status_label.config(
            text=str(
                message
            )
        )

        self.window_update()

    # ======================================================
    # DELETE ITEM FROM UI
    # ======================================================

    def remove_number(
        self,
        number: int,
    ) -> None:

        try:

            number = int(
                number
            )

        except (
            TypeError,
            ValueError,
        ):

            return

        if number < 1:
            return

        index = number - 1

        if index >= len(
            self.files
        ):
            return

        del self.files[
            index
        ]

        self._refresh_table()

    # ======================================================
    # SHOW SUCCESS
    # ======================================================

    def show_delete_success(
        self,
        filename: str,
    ) -> None:

        self.update_status(
            f'Đã chuyển "{filename}" vào Thùng rác.'
        )

    # ======================================================
    # SHOW RUNNING ERROR
    # ======================================================

    def show_running_error(
        self,
        filename: str,
    ) -> None:

        self.update_status(
            f'Không thể xóa "{filename}" '
            "vì tệp đang chạy."
        )

    # ======================================================
    # SHOW NOT FOUND
    # ======================================================

    def show_not_found(
        self,
        filename: str | None = None,
    ) -> None:

        if filename:

            message = (
                f'Không tìm thấy tệp "{filename}".'
            )

        else:

            message = (
                "Không tìm thấy tệp."
            )

        self.update_status(
            message
        )

    # ======================================================
    # SHOW ERROR
    # ======================================================

    def show_error(
        self,
        filename: str | None = None,
    ) -> None:

        if filename:

            message = (
                f'Không thể xóa "{filename}".'
            )

        else:

            message = (
                "Không thể thực hiện thao tác."
            )

        self.update_status(
            message
        )

    # ======================================================
    # WINDOW UPDATE
    # ======================================================

    def window_update(self) -> None:

        try:

            if self.window is not None:

                self.window.update_idletasks()

        except (
            tk.TclError,
            RuntimeError,
        ):
            pass

    # ======================================================
    # SHOW
    # ======================================================

    def show(self) -> None:

        if self.window is None:
            return

        try:

            self.window.deiconify()

            self.window.lift()

            self.window.focus_force()

        except (
            tk.TclError,
            RuntimeError,
        ):
            pass

    # ======================================================
    # CLOSE
    # ======================================================

    def close(self) -> None:

        try:

            if self.window is not None:

                self.window.destroy()

        except (
            tk.TclError,
            RuntimeError,
        ):
            pass

        self.window = None


# ==========================================================
# GLOBAL WINDOW
# ==========================================================

_storage_window: StorageWindow | None = None


# ==========================================================
# GET WINDOW
# ==========================================================

def get_storage_window(
    parent: tk.Misc | None = None,
) -> StorageWindow:

    global _storage_window

    if (
        _storage_window is None
        or _storage_window.window is None
    ):

        _storage_window = (
            StorageWindow(
                parent=parent
            )
        )

    return _storage_window


# ==========================================================
# SHOW STORAGE
# ==========================================================

def show_storage_window(
    files: list[Any],
    parent: tk.Misc | None = None,
) -> StorageWindow:

    window = get_storage_window(
        parent=parent
    )

    window.set_files(
        files
    )

    window.show()

    return window


# ==========================================================
# CLOSE STORAGE
# ==========================================================

def close_storage_window() -> None:

    global _storage_window

    if _storage_window is not None:

        _storage_window.close()

    _storage_window = None


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print(
        "=" * 60
    )

    print(
        "MAVIS STORAGE UI TEST"
    )

    print(
        "=" * 60
    )

    test_files = [
        {
            "name": "Game.iso",
            "path": r"D:\Games\Game.iso",
            "size": 42.7 * 1024 * 1024 * 1024,
            "status": "",
        },
        {
            "name": "Video.mp4",
            "path": r"D:\Videos\Video.mp4",
            "size": 18.4 * 1024 * 1024 * 1024,
            "status": "",
        },
        {
            "name": "Backup.zip",
            "path": r"C:\Backup\Backup.zip",
            "size": 12.1 * 1024 * 1024 * 1024,
            "status": "",
        },
        {
            "name": "Windows.iso",
            "path": r"D:\ISO\Windows.iso",
            "size": 7.8 * 1024 * 1024 * 1024,
            "status": "",
        },
    ]

    root = tk.Tk()

    root.withdraw()

    window = StorageWindow(
        parent=root
    )

    window.set_files(
        test_files
    )

    window.show()

    print(
        "[TEST] Storage UI READY."
    )

    root.mainloop()