# ==========================================================
# MAVIS - VOICE LISTENER
# voice/listener.py
# ==========================================================
#
# MAVIS Voice Listener
#
# Chức năng:
#   - Luôn sẵn sàng nghe microphone
#   - Phát hiện giọng nói bằng RMS
#   - Pre-roll để không mất từ đầu câu
#   - Phát hiện kết thúc câu bằng im lặng
#   - Nhận diện tiếng Việt
#   - Chống nhận lại câu giống nhau
#   - Không dùng PyAudio
#   - Không dùng pygame
#   - Tương thích kiến trúc MAVIS
#
# Luồng:
#
#   Microphone
#       ↓
#   sounddevice
#       ↓
#   VAD
#       ↓
#   SpeechRecognition
#       ↓
#   Text
#
# ==========================================================

from __future__ import annotations

import collections
import threading
import time
from typing import Callable, Optional

import sounddevice as sd
import speech_recognition as sr


# ==========================================================
# CONFIG
# ==========================================================

LANGUAGE = "vi-VN"

# Microphone device.
# None = dùng microphone mặc định của Windows.
DEVICE = None

# Sample rate.
# 16000 phù hợp cho speech recognition.
SAMPLE_RATE = 16000

# Mono.
CHANNELS = 1

# Mỗi block khoảng 40ms.
BLOCK_DURATION = 0.04

BLOCK_SIZE = int(
    SAMPLE_RATE * BLOCK_DURATION
)

# ==========================================================
# VAD
# ==========================================================

# RMS tối thiểu để bắt đầu xem là có tiếng nói.
START_THRESHOLD = 650

# Khi đang nói, dùng ngưỡng thấp hơn để tránh cắt giữa câu.
END_THRESHOLD = 450

# Cần liên tục vượt threshold trong khoảng này
# trước khi xác nhận bắt đầu nói.
START_CONFIRMATION = 0.12

# Im lặng trong khoảng này thì kết thúc câu.
END_SILENCE = 0.55

# Không cho một câu quá dài.
MAX_SPEECH_DURATION = 15.0

# Không nhận những đoạn cực ngắn.
MIN_SPEECH_DURATION = 0.28

# ==========================================================
# PRE-ROLL
# ==========================================================

# Giữ âm thanh trước khi VAD phát hiện giọng nói.
#
# Mục đích:
# Nếu người dùng nói:
#
#   "Mở YouTube"
#
# nhưng VAD chỉ phát hiện từ "YouTube",
# pre-roll sẽ giữ lại phần "Mở".
#
PRE_ROLL_DURATION = 0.32

PRE_ROLL_BLOCKS = max(
    1,
    int(
        PRE_ROLL_DURATION
        / BLOCK_DURATION
    )
)

# ==========================================================
# DUPLICATE
# ==========================================================

DUPLICATE_TIMEOUT = 2.5

# ==========================================================
# RECOGNITION
# ==========================================================

# Google STT có thể phản hồi chậm hoặc lỗi mạng.
RECOGNITION_TIMEOUT = 8

# ==========================================================
# DEBUG
# ==========================================================

DEBUG = True


# ==========================================================
# MAVIS LISTENER
# ==========================================================

class MavisListener:

    def __init__(
        self,
        device: Optional[int] = DEVICE,
        sample_rate: int = SAMPLE_RATE,
        language: str = LANGUAGE,
        on_text: Optional[
            Callable[[str], None]
        ] = None,
    ):

        print(
            "[LISTENER] Initializing..."
        )

        self.device = device

        self.sample_rate = sample_rate

        self.language = language

        self.on_text = on_text

        self.running = False

        self.listening = False

        self.processing = False

        self.lock = threading.Lock()

        self.stop_event = threading.Event()

        self.stream = None

        self.recognizer = sr.Recognizer()

        # --------------------------------------------------
        # SpeechRecognition settings
        # --------------------------------------------------

        self.recognizer.energy_threshold = 180

        self.recognizer.dynamic_energy_threshold = False

        self.recognizer.pause_threshold = 0.35

        self.recognizer.non_speaking_duration = 0.12

        # --------------------------------------------------
        # Duplicate protection
        # --------------------------------------------------

        self.last_text = ""

        self.last_text_time = 0.0

        # --------------------------------------------------
        # Current audio
        # --------------------------------------------------

        self.audio_buffer = bytearray()

        self.pre_roll = collections.deque(
            maxlen=PRE_ROLL_BLOCKS
        )

        self.speech_started_at = 0.0

        self.last_voice_at = 0.0

        self.voice_confirmation_started = 0.0

        # --------------------------------------------------
        # Thread
        # --------------------------------------------------

        self.worker_thread = None

        # --------------------------------------------------
        # Device information
        # --------------------------------------------------

        self._print_device()

        print(
            "[LISTENER] READY"
        )


    # ======================================================
    # DEVICE
    # ======================================================

    def _print_device(self):

        try:

            device_info = sd.query_devices(
                self.device,
                "input"
            )

            name = device_info.get(
                "name",
                "Unknown"
            )

            default_rate = device_info.get(
                "default_samplerate",
                self.sample_rate
            )

            print(
                f"[LISTENER] Microphone -> {name}"
            )

            print(
                f"[LISTENER] Sample rate -> "
                f"{self.sample_rate}"
            )

            print(
                f"[LISTENER] Device rate -> "
                f"{default_rate}"
            )

        except Exception as error:

            print(
                "[LISTENER] Device check warning:",
                error
            )


    # ======================================================
    # RMS
    # ======================================================

    @staticmethod
    def _calculate_rms(
        audio_bytes: bytes
    ) -> float:

        if not audio_bytes:

            return 0.0

        try:

            # int16 little-endian PCM.
            sample_count = (
                len(audio_bytes) // 2
            )

            if sample_count <= 0:

                return 0.0

            total = 0.0

            for index in range(
                0,
                len(audio_bytes) - 1,
                2
            ):

                value = int.from_bytes(
                    audio_bytes[
                        index:index + 2
                    ],
                    byteorder="little",
                    signed=True
                )

                total += value * value

            return (
                total / sample_count
            ) ** 0.5

        except Exception:

            return 0.0


    # ======================================================
    # START
    # ======================================================

    def start(self):

        if self.running:

            print(
                "[LISTENER] Already running."
            )

            return

        print(
            "[LISTENER] Starting..."
        )

        self.running = True

        self.stop_event.clear()

        self.worker_thread = threading.Thread(
            target=self._listen_loop,
            daemon=True,
            name="MAVIS-VoiceListener"
        )

        self.worker_thread.start()

        print(
            "[LISTENER] Started."
        )


    # ======================================================
    # STOP
    # ======================================================

    def stop(self):

        if not self.running:

            return

        print(
            "[LISTENER] Stopping..."
        )

        self.running = False

        self.stop_event.set()

        try:

            if self.stream is not None:

                self.stream.stop()

                self.stream.close()

        except Exception:

            pass

        self.stream = None

        self.listening = False

        self.processing = False

        print(
            "[LISTENER] Stopped."
        )


    # ======================================================
    # SHUTDOWN
    # ======================================================

    def shutdown(self):

        self.stop()

        print(
            "[LISTENER] Shutdown complete."
        )


    # ======================================================
    # PAUSE
    # ======================================================

    def pause(self):

        self.listening = False

        print(
            "[LISTENER] Paused."
        )


    # ======================================================
    # RESUME
    # ======================================================

    def resume(self):

        if not self.running:

            self.start()

            return

        self.listening = True

        print(
            "[LISTENER] Resumed."
        )


    # ======================================================
    # LISTEN LOOP
    # ======================================================

    def _listen_loop(self):

        print(
            "[LISTENER] Listening..."
        )

        self.listening = True

        try:

            with sd.RawInputStream(
                samplerate=self.sample_rate,
                blocksize=BLOCK_SIZE,
                device=self.device,
                channels=CHANNELS,
                dtype="int16",
                callback=self._audio_callback,
            ) as stream:

                self.stream = stream

                while (
                    self.running
                    and not self.stop_event.is_set()
                ):

                    self._process_audio()

                    time.sleep(
                        0.005
                    )

        except Exception as error:

            print(
                "[LISTENER ERROR]",
                error
            )

        finally:

            self.stream = None

            self.listening = False

            print(
                "[LISTENER] Listening loop ended."
            )


    # ======================================================
    # AUDIO CALLBACK
    # ======================================================

    def _audio_callback(
        self,
        indata,
        frames,
        time_info,
        status
    ):

        if status and DEBUG:

            print(
                "[LISTENER AUDIO]",
                status
            )

        if not self.running:

            return

        try:

            audio_bytes = bytes(
                indata
            )

            with self.lock:

                self.pre_roll.append(
                    audio_bytes
                )

                # Chỉ lưu audio vào buffer
                # khi đang xử lý một câu.
                if self.listening:

                    self._incoming_audio = audio_bytes

        except Exception as error:

            if DEBUG:

                print(
                    "[LISTENER CALLBACK ERROR]",
                    error
                )


    # ======================================================
    # PROCESS AUDIO
    # ======================================================

    def _process_audio(self):

        if self.processing:

            return

        audio_bytes = getattr(
            self,
            "_incoming_audio",
            None
        )

        if not audio_bytes:

            return

        self._incoming_audio = None

        rms = self._calculate_rms(
            audio_bytes
        )

        now = time.monotonic()

        # --------------------------------------------------
        # CHƯA BẮT ĐẦU NÓI
        # --------------------------------------------------

        if not self.audio_buffer:

            if rms >= START_THRESHOLD:

                if (
                    self.voice_confirmation_started
                    == 0.0
                ):

                    self.voice_confirmation_started = now

                elif (
                    now
                    - self.voice_confirmation_started
                    >= START_CONFIRMATION
                ):

                    self._start_speech(
                        audio_bytes
                    )

            else:

                self.voice_confirmation_started = 0.0

            return

        # --------------------------------------------------
        # ĐANG NÓI
        # --------------------------------------------------

        self.audio_buffer.extend(
            audio_bytes
        )

        speech_duration = (
            now
            - self.speech_started_at
        )

        if rms >= END_THRESHOLD:

            self.last_voice_at = now

        # --------------------------------------------------
        # MAX DURATION
        # --------------------------------------------------

        if (
            speech_duration
            >= MAX_SPEECH_DURATION
        ):

            self._finish_speech()

            return

        # --------------------------------------------------
        # SILENCE
        # --------------------------------------------------

        silence_duration = (
            now
            - self.last_voice_at
        )

        if (
            silence_duration
            >= END_SILENCE
        ):

            self._finish_speech()


    # ======================================================
    # START SPEECH
    # ======================================================

    def _start_speech(
        self,
        first_audio: bytes
    ):

        self.voice_confirmation_started = 0.0

        self.speech_started_at = (
            time.monotonic()
        )

        self.last_voice_at = (
            self.speech_started_at
        )

        # --------------------------------------------------
        # PRE-ROLL
        # --------------------------------------------------

        pre_audio = b"".join(
            self.pre_roll
        )

        self.audio_buffer = bytearray()

        if pre_audio:

            self.audio_buffer.extend(
                pre_audio
            )

        # Đảm bảo block hiện tại cũng có mặt.
        if first_audio:

            self.audio_buffer.extend(
                first_audio
            )

        if DEBUG:

            print(
                "[LISTENER] Speech detected."
            )


    # ======================================================
    # FINISH SPEECH
    # ======================================================

    def _finish_speech(self):

        if self.processing:

            return

        audio_bytes = bytes(
            self.audio_buffer
        )

        duration = (
            time.monotonic()
            - self.speech_started_at
        )

        self.audio_buffer = bytearray()

        self.voice_confirmation_started = 0.0

        # --------------------------------------------------
        # Too short
        # --------------------------------------------------

        if duration < MIN_SPEECH_DURATION:

            if DEBUG:

                print(
                    "[LISTENER] Speech too short."
                )

            return

        if DEBUG:

            print(
                f"[LISTENER] Speech finished "
                f"({duration:.2f}s)"
            )

        self.processing = True

        thread = threading.Thread(
            target=self._recognize_audio,
            args=(audio_bytes,),
            daemon=True,
            name="MAVIS-STT"
        )

        thread.start()


    # ======================================================
    # RECOGNIZE
    # ======================================================

    def _recognize_audio(
        self,
        audio_bytes: bytes
    ):

        try:

            print(
                "[LISTENER] Recognizing..."
            )

            audio_data = sr.AudioData(
                audio_bytes,
                self.sample_rate,
                2
            )

            text = self.recognizer.recognize_google(
                audio_data,
                language=self.language
            )

            text = str(
                text
            ).strip()

            if not text:

                print(
                    "[LISTENER] No speech recognized."
                )

                return

            # ------------------------------------------------
            # CLEAN
            # ------------------------------------------------

            text = self._clean_text(
                text
            )

            if not text:

                return

            # ------------------------------------------------
            # DUPLICATE
            # ------------------------------------------------

            if self._is_duplicate(
                text
            ):

                print(
                    "[LISTENER] Duplicate ignored:",
                    text
                )

                return

            print()
            print(
                f"[LISTENER] Heard: {text}"
            )
            print()

            # ------------------------------------------------
            # CALLBACK
            # ------------------------------------------------

            if self.on_text:

                try:

                    self.on_text(
                        text
                    )

                except Exception as error:

                    print(
                        "[LISTENER CALLBACK ERROR]",
                        error
                    )

        except sr.UnknownValueError:

            print(
                "[LISTENER] Không nhận diện được giọng nói."
            )

        except sr.RequestError as error:

            print(
                "[LISTENER NETWORK ERROR]",
                error
            )

        except Exception as error:

            print(
                "[LISTENER STT ERROR]",
                error
            )

        finally:

            self.processing = False


    # ======================================================
    # CLEAN TEXT
    # ======================================================

    @staticmethod
    def _clean_text(
        text: str
    ) -> str:

        text = str(
            text
        ).strip()

        if not text:

            return ""

        # Xóa khoảng trắng thừa.
        text = " ".join(
            text.split()
        )

        return text


    # ======================================================
    # DUPLICATE CHECK
    # ======================================================

    def _is_duplicate(
        self,
        text: str
    ) -> bool:

        normalized = (
            text.strip().lower()
        )

        now = time.monotonic()

        if (
            normalized
            == self.last_text
            and (
                now
                - self.last_text_time
                < DUPLICATE_TIMEOUT
            )
        ):

            return True

        self.last_text = normalized

        self.last_text_time = now

        return False


    # ======================================================
    # SIMPLE LISTEN
    # ======================================================

    def listen(
        self,
        timeout: Optional[float] = None
    ) -> Optional[str]:

        """
        Chờ một câu nói và trả về text.

        Hàm này phù hợp khi main.py muốn gọi:

            text = listener.listen()

        """

        result = {
            "text": None
        }

        event = threading.Event()

        old_callback = self.on_text

        def callback(text: str):

            result["text"] = text

            event.set()

        self.on_text = callback

        if not self.running:

            self.start()

        started = time.monotonic()

        try:

            while self.running:

                if timeout is not None:

                    elapsed = (
                        time.monotonic()
                        - started
                    )

                    remaining = (
                        timeout
                        - elapsed
                    )

                    if remaining <= 0:

                        break

                else:

                    remaining = 0.1

                event.wait(
                    min(
                        remaining,
                        0.1
                    )
                )

                if event.is_set():

                    break

        finally:

            self.on_text = old_callback

        return result["text"]


    # ======================================================
    # DEVICE LIST
    # ======================================================

    @staticmethod
    def list_devices():

        print()
        print(
            "=" * 60
        )
        print(
            "MAVIS MICROPHONE DEVICES"
        )
        print(
            "=" * 60
        )

        try:

            devices = sd.query_devices()

            for index, device in enumerate(
                devices
            ):

                if device.get(
                    "max_input_channels",
                    0
                ) > 0:

                    print(
                        f"[{index}] "
                        f"{device.get('name', 'Unknown')}"
                    )

        except Exception as error:

            print(
                "[LISTENER DEVICE ERROR]",
                error
            )


# ==========================================================
# DEFAULT CALLBACK
# ==========================================================

def on_text(
    text: str
):

    print(
        f"[MAVIS HEARD] {text}"
    )


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print(
        "=" * 60
    )

    print(
        "MAVIS VOICE LISTENER TEST"
    )

    print(
        "=" * 60
    )

    print()

    # ------------------------------------------------------
    # SHOW DEVICES
    # ------------------------------------------------------

    MavisListener.list_devices()

    print()

    print(
        "=" * 60
    )

    print(
        "Starting microphone..."
    )

    print(
        "Hãy nói một câu bằng tiếng Việt."
    )

    print(
        "Nhấn Ctrl+C để thoát."
    )

    print(
        "=" * 60
    )

    print()

    # ------------------------------------------------------
    # CREATE
    # ------------------------------------------------------

    listener = MavisListener(
        on_text=on_text
    )

    # ------------------------------------------------------
    # START
    # ------------------------------------------------------

    listener.start()

    # ------------------------------------------------------
    # KEEP ALIVE
    # ------------------------------------------------------

    try:

        while True:

            time.sleep(
                1
            )

    except KeyboardInterrupt:

        print()

        print(
            "[TEST] Stopping..."
        )

    finally:

        listener.shutdown()

        print()

        print(
            "Listener test finished."
        )
