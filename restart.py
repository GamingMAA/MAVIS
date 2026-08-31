
# ==========================================================
# MAVIS - LỆNH KHỞI ĐỘNG LẠI
# commands/system/restart.py
# ==========================================================

import subprocess
import tkinter as tk
import winsound


# ==========================================================
# CẤU HÌNH
# ==========================================================

COUNTDOWN = 10

WIDTH = 620
HEIGHT = 300

BG = "#06131F"
PANEL = "#081D2C"
BLUE = "#087EA4"
BRIGHT_BLUE = "#12B8E6"
TEXT = "#E8F8FF"
MUTED = "#6F9AAA"
BORDER = "#0C6B8A"


# ==========================================================
# TRẠNG THÁI
# ==========================================================

_window = None
_timer = None
_count = COUNTDOWN


# ==========================================================
# ÂM THANH
# ==========================================================

def beep():

    try:
        winsound.Beep(
            850,
            100
        )
    except Exception:
        pass


def warning_beep():

    try:
        winsound.Beep(
            1250,
            160
        )
    except Exception:
        pass


def final_beep():

    try:
        winsound.Beep(
            1600,
            400
        )
    except Exception:
        pass


def cancel_beep():

    try:
        winsound.Beep(
            450,
            180
        )
    except Exception:
        pass


# ==========================================================
# KHỞI ĐỘNG LẠI WINDOWS
# ==========================================================

def _execute_restart():

    global _window

    try:

        final_beep()

        subprocess.Popen(
            [
                "shutdown",
                "/r",
                "/t",
                "0"
            ],
            creationflags=subprocess.CREATE_NO_WINDOW
        )

    except Exception as error:

        print(
            f"[RESTART ERROR] {error}"
        )

    finally:

        if _window is not None:

            try:
                _window.destroy()
            except Exception:
                pass

            _window = None


# ==========================================================
# HỦY
# ==========================================================

def cancel_restart():

    global _window
    global _timer

    if _window is None:
        return

    if _timer is not None:

        try:
            _window.after_cancel(
                _timer
            )
        except Exception:
            pass

        _timer = None

    cancel_beep()

    print(
        "[RESTART] Đã hủy khởi động lại."
    )

    try:
        _window.destroy()
    except Exception:
        pass

    _window = None


# ==========================================================
# HIỂN THỊ THÔNG BÁO
# ==========================================================

def restart():

    global _window
    global _timer
    global _count

    # Không mở nhiều thông báo
    if _window is not None:
        return

    _count = COUNTDOWN

    # ------------------------------------------------------
    # WINDOW
    # ------------------------------------------------------

    root = tk.Tk()

    _window = root

    # Không title bar
    root.overrideredirect(True)

    # Luôn nằm trên cùng
    root.attributes(
        "-topmost",
        True
    )

    root.configure(
        bg=BG
    )

    # ------------------------------------------------------
    # ĐẶT GIỮA MÀN HÌNH
    # ------------------------------------------------------

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    x = (screen_width - WIDTH) // 2
    y = (screen_height - HEIGHT) // 2

    root.geometry(
        f"{WIDTH}x{HEIGHT}+{x}+{y}"
    )

    # ------------------------------------------------------
    # VIỀN
    # ------------------------------------------------------

    outer = tk.Frame(
        root,
        bg=BORDER,
        padx=2,
        pady=2
    )

    outer.pack(
        fill="both",
        expand=True
    )

    # ------------------------------------------------------
    # PANEL
    # ------------------------------------------------------

    panel = tk.Frame(
        outer,
        bg=PANEL
    )

    panel.pack(
        fill="both",
        expand=True
    )

    # ------------------------------------------------------
    # THANH TRÊN
    # ------------------------------------------------------

    header = tk.Frame(
        panel,
        bg=BLUE,
        height=5
    )

    header.pack(
        fill="x"
    )

    header.pack_propagate(
        False
    )

    # ------------------------------------------------------
    # TIÊU ĐỀ
    # ------------------------------------------------------

    title = tk.Label(
        panel,
        text="⚠  CẢNH BÁO HỆ THỐNG",
        font=(
            "Segoe UI",
            13,
            "bold"
        ),
        fg=BRIGHT_BLUE,
        bg=PANEL
    )

    title.pack(
        pady=(15, 2)
    )

    # ------------------------------------------------------
    # DÒNG PHỤ
    # ------------------------------------------------------

    subtitle = tk.Label(
        panel,
        text="MAVIS chuẩn bị khởi động lại máy tính",
        font=(
            "Segoe UI",
            10
        ),
        fg=MUTED,
        bg=PANEL
    )

    subtitle.pack()

    # ------------------------------------------------------
    # ĐẾM NGƯỢC
    # ------------------------------------------------------

    countdown_label = tk.Label(
        panel,
        text=str(_count),
        font=(
            "Segoe UI",
            46,
            "bold"
        ),
        fg=TEXT,
        bg=PANEL
    )

    countdown_label.pack(
        pady=(3, 0)
    )

    # ------------------------------------------------------
    # GIÂY
    # ------------------------------------------------------

    seconds_label = tk.Label(
        panel,
        text="giây",
        font=(
            "Segoe UI",
            10
        ),
        fg=MUTED,
        bg=PANEL
    )

    seconds_label.pack()

    # ------------------------------------------------------
    # NÚT HỦY
    # ------------------------------------------------------

    cancel_button = tk.Button(
        panel,
        text="HỦY KHỞI ĐỘNG LẠI",
        command=cancel_restart,
        font=(
            "Segoe UI",
            11,
            "bold"
        ),
        fg=TEXT,
        bg=BLUE,
        activeforeground=TEXT,
        activebackground=BRIGHT_BLUE,
        relief="flat",
        bd=0,
        width=25,
        height=2,
        cursor="hand2"
    )

    cancel_button.pack(
        pady=(10, 12)
    )

    # ------------------------------------------------------
    # ESC = HỦY
    # ------------------------------------------------------

    root.bind(
        "<Escape>",
        lambda event: cancel_restart()
    )

    # ------------------------------------------------------
    # ĐẾM NGƯỢC
    # ------------------------------------------------------

    def tick():

        global _count
        global _timer

        if _window is None:
            return

        # ----------------------------------------------
        # HIỂN THỊ
        # ----------------------------------------------

        countdown_label.config(
            text=str(_count)
        )

        # ----------------------------------------------
        # ÂM THANH
        # ----------------------------------------------

        if _count <= 3:
            warning_beep()
        else:
            beep()

        # ----------------------------------------------
        # HẾT THỜI GIAN
        # ----------------------------------------------

        if _count <= 0:

            _timer = None

            _execute_restart()

            return

        _count -= 1

        _timer = root.after(
            1000,
            tick
        )

    # Bắt đầu đếm
    tick()

    # ------------------------------------------------------
    # CHẠY
    # ------------------------------------------------------

    root.mainloop()


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS - KIỂM TRA LỆNH KHỞI ĐỘNG LẠI")
    print("=" * 60)

    print()
    print("Thông báo sẽ xuất hiện giữa màn hình.")
    print("Nhấn nút 'HỦY KHỞI ĐỘNG LẠI' hoặc ESC để hủy.")
    print()

    restart()
