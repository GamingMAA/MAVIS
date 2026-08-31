# ==========================================================
# MAVIS - PRESENCE
# core/presence.py
# ==========================================================

import json
import threading
import time
from typing import Any, Callable, Optional


# ==========================================================
# CONFIG
# ==========================================================

MAX_THOUGHT_LENGTH = 120
DEFAULT_DELAY = 3.0


# ==========================================================
# MAVIS PRESENCE
# ==========================================================

class MavisPresence:

    def __init__(
        self,
        ai_manager: Any,
        speak: Optional[Callable[[str], None]] = None,
        on_emotion: Optional[Callable[[str], None]] = None,
        delay: float = DEFAULT_DELAY,
    ):
        self.ai_manager = ai_manager
        self.speak_callback = speak
        self.emotion_callback = on_emotion

        self.running = True

        self.lock = threading.Lock()

        self.last_thought = ""

        self.delay = max(0.0, float(delay))

        print("[PRESENCE] READY")

    # ======================================================
    # PROMPT
    # ======================================================

    def _build_prompt(self, event: str) -> str:

        contexts = {
            "startup": (
                "MAVIS vừa khởi động và đang sẵn sàng."
            ),

            "wake": (
                "MAVIS vừa được đánh thức."
            ),

            "task_complete": (
                "MAVIS vừa hoàn thành một tác vụ."
            ),

            "idle": (
                "MAVIS đang chờ người dùng."
            ),
        }

        context = contexts.get(
            event,
            "MAVIS vừa trải qua một sự kiện."
        )

        previous = self.last_thought

        previous_hint = ""

        if previous:
            previous_hint = (
                f'\nCâu trước đó của MAVIS là: "{previous}"'
                "\nKhông được lặp lại câu này."
            )

        return f"""
Bạn là MAVIS, một trợ lý AI cá nhân.

Tình huống:
{context}
{previous_hint}

Hãy tạo đúng MỘT câu nói ngắn, tự nhiên.

Quy tắc:
- Tiếng Việt.
- Khoảng 5 đến 15 từ.
- Không emoji.
- Không Markdown.
- Không JSON.
- Không giới thiệu bản thân.
- Không nói "người dùng".
- Không nói "hệ thống".
- Không nói về prompt.
- Không phân tích.
- Không giải thích dài.
- Không tự tạo nhân vật khác.
- Không bịa ra tình huống.
- Không hỏi những điều không liên quan.
- Không lặp câu trước.
- Giọng tự nhiên, thân mật.
- Có thể hơi tò mò hoặc tinh nghịch.
- Câu phải giống một suy nghĩ ngắn mà MAVIS tự nói ra.

Chỉ trả về một câu.
""".strip()

    # ======================================================
    # GENERATE
    # ======================================================

    def generate_thought(
        self,
        event: str = "startup",
    ) -> Optional[str]:

        if not self.running:
            return None

        if not hasattr(self.ai_manager, "generate"):
            print(
                "[PRESENCE ERROR] "
                "AI Manager không có generate()."
            )
            return None

        prompt = self._build_prompt(event)

        messages = [
            {
                "role": "system",
                "content": prompt,
            }
        ]

        try:
            result = self.ai_manager.generate(
                messages=messages
            )

            text = self._extract_text(result)

            if not text:
                print(
                    "[PRESENCE] AI không trả về nội dung."
                )
                return None

            text = self._clean_text(text)

            if not text:
                return None

            # Không cho phép lặp lại câu trước.
            if self.last_thought:
                if text.casefold() == self.last_thought.casefold():
                    print(
                        "[PRESENCE] Bỏ qua câu bị lặp."
                    )
                    return None

            self.last_thought = text

            return text

        except Exception as error:
            print(
                "[PRESENCE ERROR]",
                error,
            )
            return None

    # ======================================================
    # EXTRACT TEXT
    # ======================================================

    def _extract_text(
        self,
        result: Any,
    ) -> Optional[str]:

        if result is None:
            return None

        # --------------------------------------------------
        # AIResponse
        # --------------------------------------------------

        content = getattr(
            result,
            "content",
            None,
        )

        if content:
            return str(content).strip()

        # --------------------------------------------------
        # STRING
        # --------------------------------------------------

        if isinstance(result, str):
            return result.strip()

        # --------------------------------------------------
        # DICT
        # --------------------------------------------------

        if isinstance(result, dict):

            for key in (
                "content",
                "text",
                "response",
            ):
                value = result.get(key)

                if value:
                    return str(value).strip()

            message = result.get("message")

            if isinstance(message, str):
                return message.strip()

            if isinstance(message, dict):

                content = message.get("content")

                if content:
                    return str(content).strip()

        return None

    # ======================================================
    # CLEAN TEXT
    # ======================================================

    def _clean_text(
        self,
        text: str,
    ) -> str:

        text = str(text or "").strip()

        if not text:
            return ""

        # --------------------------------------------------
        # CODE BLOCK
        # --------------------------------------------------

        if text.startswith("```"):

            lines = text.splitlines()

            if lines:
                lines = lines[1:]

            if (
                lines
                and lines[-1].strip() == "```"
            ):
                lines = lines[:-1]

            text = "\n".join(lines).strip()

        # --------------------------------------------------
        # JSON
        # --------------------------------------------------

        if text.startswith("{"):

            try:
                data = json.loads(text)

                if isinstance(data, dict):

                    for key in (
                        "message",
                        "content",
                        "text",
                        "response",
                    ):
                        value = data.get(key)

                        if value:
                            text = str(value).strip()
                            break

            except Exception:
                pass

        # --------------------------------------------------
        # REMOVE QUOTES
        # --------------------------------------------------

        if len(text) >= 2:

            if (
                text.startswith('"')
                and text.endswith('"')
            ):
                text = text[1:-1].strip()

            elif (
                text.startswith("'")
                and text.endswith("'")
            ):
                text = text[1:-1].strip()

        # --------------------------------------------------
        # REMOVE NEWLINES
        # --------------------------------------------------

        text = " ".join(
            text.split()
        ).strip()

        if not text:
            return ""

        # --------------------------------------------------
        # LIMIT
        # --------------------------------------------------

        if len(text) > MAX_THOUGHT_LENGTH:

            text = text[:MAX_THOUGHT_LENGTH]

            if " " in text:
                text = text.rsplit(
                    " ",
                    1,
                )[0]

        return text.strip()

    # ======================================================
    # TRIGGER
    # ======================================================

    def trigger(
        self,
        event: str,
        asynchronous: bool = True,
        delay: Optional[float] = None,
    ):

        if not self.running:
            return None

        if asynchronous:

            thread = threading.Thread(
                target=self._run,
                args=(
                    event,
                    delay,
                ),
                daemon=True,
            )

            thread.start()

            return thread

        return self._run(
            event,
            delay,
        )

    # ======================================================
    # RUN
    # ======================================================

    def _run(
        self,
        event: str,
        delay: Optional[float] = None,
    ):

        wait_time = (
            self.delay
            if delay is None
            else max(0.0, float(delay))
        )

        # --------------------------------------------------
        # CHỜ BRAIN NÓI XONG / TRÁNH CHEN NGANG
        # --------------------------------------------------

        if wait_time > 0:

            end_time = time.monotonic() + wait_time

            while self.running:

                remaining = (
                    end_time
                    - time.monotonic()
                )

                if remaining <= 0:
                    break

                time.sleep(
                    min(0.1, remaining)
                )

        if not self.running:
            return None

        # --------------------------------------------------
        # GENERATE
        # --------------------------------------------------

        with self.lock:

            if not self.running:
                return None

            thought = self.generate_thought(
                event
            )

            if not thought:

                print(
                    "[PRESENCE] "
                    "No thought generated."
                )

                return None

            print()
            print(
                f"[MAVIS PRESENCE] {thought}"
            )
            print()

            # ------------------------------------------------
            # EMOTION
            # ------------------------------------------------

            emotion = self._emotion_for_event(
                event
            )

            self._set_emotion(
                emotion
            )

            # ------------------------------------------------
            # SPEAK
            # ------------------------------------------------

            self._speak(
                thought
            )

            return thought

    # ======================================================
    # STARTUP
    # ======================================================

    def startup(
        self,
        asynchronous: bool = True,
        delay: Optional[float] = None,
    ):

        return self.trigger(
            "startup",
            asynchronous,
            delay,
        )

    # ======================================================
    # WAKE
    # ======================================================

    def wake(
        self,
        asynchronous: bool = True,
        delay: Optional[float] = None,
    ):

        return self.trigger(
            "wake",
            asynchronous,
            delay,
        )

    # ======================================================
    # TASK COMPLETE
    # ======================================================

    def task_complete(
        self,
        asynchronous: bool = True,
        delay: Optional[float] = None,
    ):

        return self.trigger(
            "task_complete",
            asynchronous,
            delay,
        )

    # ======================================================
    # IDLE
    # ======================================================

    def idle(
        self,
        asynchronous: bool = True,
        delay: Optional[float] = None,
    ):

        return self.trigger(
            "idle",
            asynchronous,
            delay,
        )

    # ======================================================
    # EMOTION
    # ======================================================

    def _emotion_for_event(
        self,
        event: str,
    ) -> str:

        if event == "startup":
            return "curious"

        if event == "wake":
            return "curious"

        if event == "task_complete":
            return "happy"

        if event == "idle":
            return "neutral"

        return "neutral"

    # ======================================================
    # SPEAK
    # ======================================================

    def _speak(
        self,
        text: str,
    ):

        if not text:
            return

        if not self.speak_callback:
            return

        try:

            self.speak_callback(
                text
            )

        except Exception as error:

            print(
                "[PRESENCE SPEAK ERROR]",
                error,
            )

    # ======================================================
    # EMOTION CALLBACK
    # ======================================================

    def _set_emotion(
        self,
        emotion: str,
    ):

        if not self.emotion_callback:
            return

        try:

            self.emotion_callback(
                emotion
            )

        except Exception as error:

            print(
                "[PRESENCE EMOTION ERROR]",
                error,
            )

    # ======================================================
    # CLEAR LAST THOUGHT
    # ======================================================

    def clear_last_thought(self):

        self.last_thought = ""

    # ======================================================
    # STOP
    # ======================================================

    def stop(self):

        self.running = False

        print(
            "[PRESENCE] Stopped."
        )

    # ======================================================
    # START
    # ======================================================

    def start(self):

        self.running = True

        print(
            "[PRESENCE] Started."
        )

    # ======================================================
    # STATUS
    # ======================================================

    def get_status(self) -> dict:

        return {
            "running": self.running,
            "last_thought": self.last_thought,
            "delay": self.delay,
        }


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS PRESENCE TEST")
    print("=" * 60)

    # ------------------------------------------------------
    # TEST AI RESPONSE
    # ------------------------------------------------------

    class TestAIResponse:

        def __init__(self):

            self.content = (
                "Hôm nay yên tĩnh thật đấy."
            )

            self.provider = "test"

            self.model = "test-model"

            self.success = True

    class TestAIManager:

        def generate(
            self,
            messages,
        ):

            return TestAIResponse()

    # ------------------------------------------------------
    # TEST SPEAK
    # ------------------------------------------------------

    def test_speak(text):

        print(
            "[TEST SPEAK]",
            text,
        )

    # ------------------------------------------------------
    # TEST EMOTION
    # ------------------------------------------------------

    def test_emotion(emotion):

        print(
            "[TEST EMOTION]",
            emotion,
        )

    # ------------------------------------------------------
    # CREATE
    # ------------------------------------------------------

    presence = MavisPresence(
        ai_manager=TestAIManager(),
        speak=test_speak,
        on_emotion=test_emotion,
        delay=0,
    )

    # ------------------------------------------------------
    # RUN
    # ------------------------------------------------------

    presence.startup(
        asynchronous=False,
    )

    print()
    print(
        "STATUS:"
    )

    print(
        json.dumps(
            presence.get_status(),
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print(
        "Presence test finished."
    )
