# ==========================================================
# MAVIS - TTS ENGINE
# voice/tts.py
# ==========================================================

import asyncio
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Optional

import edge_tts


# ==========================================================
# CONFIG
# ==========================================================

VOICE = "vi-VN-HoaiMyNeural"

# Nhanh hơn một chút, nhưng vẫn tự nhiên
RATE = "+5%"

# Cao hơn nhẹ để giọng nữ sáng hơn
PITCH = "+2Hz"

VOLUME = "+0%"


# ==========================================================
# PATH
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CACHE_DIR = BASE_DIR / "cache" / "tts"

CACHE_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================================
# TEXT NORMALIZER
# ==========================================================

def normalize_text(text: str) -> str:
    """
    Chuẩn hóa văn bản trước khi gửi cho Edge TTS.

    Mục tiêu:
    - Không để MAVIS bị đánh vần từng chữ.
    - Xử lý một số từ viết tắt phổ biến.
    - Giữ câu tiếng Việt tự nhiên.
    """

    text = str(text).strip()

    if not text:
        return ""

    # ------------------------------------------------------
    # MAVIS
    # ------------------------------------------------------

    text = re.sub(
        r"\bMAVIS\b",
        "Mavis",
        text,
        flags=re.IGNORECASE
    )

    # ------------------------------------------------------
    # Một số từ viết tắt phổ biến
    # ------------------------------------------------------

    replacements = {
        r"\bAI\b": "AI",
        r"\bTTS\b": "TTS",
        r"\bCPU\b": "CPU",
        r"\bGPU\b": "GPU",
        r"\bRAM\b": "RAM",
        r"\bUSB\b": "USB",
        r"\bPC\b": "PC",
        r"\bWiFi\b": "Wi-Fi",
        r"\bWIFI\b": "Wi-Fi",
        r"\bWindows\b": "Windows",
        r"\bOllama\b": "Ollama",
    }

    for pattern, replacement in replacements.items():

        text = re.sub(
            pattern,
            replacement,
            text,
            flags=re.IGNORECASE
        )

    # ------------------------------------------------------
    # Loại bỏ emoji
    #
    # Edge TTS đôi khi xử lý emoji không đẹp.
    # ------------------------------------------------------

    text = re.sub(
        r"[\U00010000-\U0010ffff]",
        "",
        text
    )

    # ------------------------------------------------------
    # Xóa Markdown cơ bản
    # ------------------------------------------------------

    text = re.sub(
        r"[*_`#]+",
        "",
        text
    )

    # ------------------------------------------------------
    # Chuẩn hóa khoảng trắng
    # ------------------------------------------------------

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    return text


# ==========================================================
# MAVIS TTS
# ==========================================================

class MavisTTS:

    def __init__(
        self,
        voice: str = VOICE,
        rate: str = RATE,
        pitch: str = PITCH,
        volume: str = VOLUME,
    ):

        print("[TTS] Initializing...")

        self.voice = voice
        self.rate = rate
        self.pitch = pitch
        self.volume = volume

        self.running = True

        self.lock = threading.Lock()

        self.current_process: Optional[subprocess.Popen] = None

        print(
            f"[TTS] READY -> {self.voice}"
        )

    # ======================================================
    # GENERATE AUDIO
    # ======================================================

    async def _generate_audio(
        self,
        text: str,
        output_file: Path
    ):

        communicator = edge_tts.Communicate(
            text=text,
            voice=self.voice,
            rate=self.rate,
            pitch=self.pitch,
            volume=self.volume,
        )

        await communicator.save(
            str(output_file)
        )

    # ======================================================
    # CREATE AUDIO
    # ======================================================

    def _create_audio(
        self,
        text: str
    ) -> Optional[Path]:

        filename = (
            f"mavis_{int(time.time() * 1000)}.mp3"
        )

        output_file = CACHE_DIR / filename

        try:

            asyncio.run(
                self._generate_audio(
                    text,
                    output_file
                )
            )

            if not output_file.exists():

                print(
                    "[TTS ERROR] "
                    "Không tạo được file âm thanh."
                )

                return None

            return output_file

        except Exception as error:

            print(
                "[TTS ERROR] "
                f"Không tạo được âm thanh: {error}"
            )

            return None

    # ======================================================
    # PLAY AUDIO
    # ======================================================

    def _play_audio(
        self,
        audio_file: Path
    ):

        if not audio_file.exists():
            return

        process = None

        try:

            # ------------------------------------------------
            # Windows PowerShell MediaPlayer
            #
            # Không cần pygame.
            # ------------------------------------------------

            powershell_command = (
                "Add-Type -AssemblyName presentationCore; "
                "$player = New-Object "
                "System.Windows.Media.MediaPlayer; "
                f"$player.Open([uri]'{audio_file}'); "
                "Start-Sleep -Milliseconds 500; "
                "$player.Play(); "
                "Start-Sleep -Milliseconds 300; "
                "while ($player.Position -lt "
                "$player.NaturalDuration.TimeSpan) "
                "{ "
                "Start-Sleep -Milliseconds 100 "
                "}; "
                "$player.Stop(); "
                "$player.Close();"
            )

            process = subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    powershell_command
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            self.current_process = process

            print(
                "[TTS] Playing..."
            )

            while (
                self.running
                and process.poll() is None
            ):

                time.sleep(
                    0.05
                )

        except Exception as error:

            print(
                "[TTS ERROR] "
                f"Lỗi phát âm thanh: {error}"
            )

        finally:

            if process is not None:

                try:

                    if process.poll() is None:

                        process.terminate()

                except Exception:

                    pass

            self.current_process = None

            # ------------------------------------------------
            # Xóa MP3 tạm
            # ------------------------------------------------

            try:

                if audio_file.exists():

                    audio_file.unlink()

            except Exception:

                pass

    # ======================================================
    # SPEAK INTERNAL
    # ======================================================

    def _speak_internal(
        self,
        text: str
    ):

        text = normalize_text(
            text
        )

        if not text:
            return

        if not self.running:
            return

        with self.lock:

            print(
                f"[TTS] Speaking: {text}"
            )

            audio_file = self._create_audio(
                text
            )

            if not audio_file:
                return

            self._play_audio(
                audio_file
            )

    # ======================================================
    # SPEAK
    # ======================================================

    def speak(
        self,
        text: str,
        asynchronous: bool = True
    ):

        if not self.running:
            return None

        text = str(
            text
        ).strip()

        if not text:
            return None

        # --------------------------------------------------
        # ASYNC
        # --------------------------------------------------

        if asynchronous:

            thread = threading.Thread(
                target=self._speak_internal,
                args=(text,),
                daemon=True
            )

            thread.start()

            return thread

        # --------------------------------------------------
        # SYNC
        # --------------------------------------------------

        self._speak_internal(
            text
        )

        return None

    # ======================================================
    # STOP
    # ======================================================

    def stop(self):

        self.running = False

        print(
            "[TTS] Stopping..."
        )

        process = self.current_process

        if process is not None:

            try:

                if process.poll() is None:

                    process.terminate()

            except Exception:

                pass

        self.current_process = None

        print(
            "[TTS] Stopped."
        )

    # ======================================================
    # START
    # ======================================================

    def start(self):

        self.running = True

        print(
            "[TTS] Started."
        )

    # ======================================================
    # CHANGE VOICE
    # ======================================================

    def set_voice(
        self,
        voice: str
    ):

        self.voice = voice

        print(
            f"[TTS] Voice -> {voice}"
        )

    # ======================================================
    # CHANGE RATE
    # ======================================================

    def set_rate(
        self,
        rate: str
    ):

        self.rate = rate

        print(
            f"[TTS] Rate -> {rate}"
        )

    # ======================================================
    # CHANGE PITCH
    # ======================================================

    def set_pitch(
        self,
        pitch: str
    ):

        self.pitch = pitch

        print(
            f"[TTS] Pitch -> {pitch}"
        )

    # ======================================================
    # CHANGE VOLUME
    # ======================================================

    def set_volume(
        self,
        volume: str
    ):

        self.volume = volume

        print(
            f"[TTS] Volume -> {volume}"
        )

    # ======================================================
    # SHUTDOWN
    # ======================================================

    def shutdown(self):

        self.stop()

        print(
            "[TTS] Shutdown complete."
        )


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS TTS TEST")
    print("=" * 60)

    tts = MavisTTS()

    tts.speak(
        "Chào anh. Em là MAVIS. "
        "Bây giờ em có thể nói chuyện với anh rồi.",
        asynchronous=False
    )

    print()

    tts.speak(
        "MAVIS đang hoạt động. "
        "AI của em đã sẵn sàng.",
        asynchronous=False
    )

    print()

    print(
        "TTS test finished."
    )

    tts.shutdown()
