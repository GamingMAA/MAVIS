# ==========================================================
# MAVIS - AI BRAIN
# core/brain.py
# ==========================================================

import json
import threading
from typing import Any, Callable, Optional


# ==========================================================
# CONFIG
# ==========================================================

MAX_HISTORY = 14
MAX_TOOL_CALLS = 5
MAX_RESPONSE_LENGTH = 500

VALID_EMOTIONS = {
    "neutral",
    "happy",
    "excited",
    "curious",
    "confused",
    "concerned",
    "sad",
    "angry",
    "sleepy",
    "thinking",
    "working",
    "alert",
}


# ==========================================================
# MAVIS BRAIN
# ==========================================================

class MavisBrain:

    def __init__(
        self,
        ai_manager: Any,
        speak: Optional[Callable[[str], None]] = None,
        execute_tool: Optional[Callable[[str, dict], Any]] = None,
        on_emotion: Optional[Callable[[str], None]] = None,
        max_history: int = MAX_HISTORY,
        max_tool_calls: int = MAX_TOOL_CALLS,
    ):

        if ai_manager is None:
            raise ValueError("ai_manager cannot be None.")

        self.ai_manager = ai_manager

        self.speak_callback = speak
        self.execute_tool_callback = execute_tool
        self.emotion_callback = on_emotion

        self.max_history = max(6, int(max_history))
        self.max_tool_calls = max(1, int(max_tool_calls))

        self.running = True
        self.thinking = False

        self.current_emotion = "neutral"

        self.lock = threading.Lock()

        self.history = []

        self.tools = self._build_tools()

        self.system_prompt = self._build_system_prompt()

        self.history.append({
            "role": "system",
            "content": self.system_prompt,
        })

        print("[BRAIN] READY")

    # ======================================================
    # TOOLS
    # ======================================================

    def _build_tools(self) -> dict:

        return {

            "get_datetime": {
                "description": "Lấy ngày hoặc giờ hiện tại.",
                "arguments": {},
            },

            "open_folder": {
                "description": "Mở thư mục Windows.",
                "arguments": {
                    "folder": (
                        "desktop | documents | downloads | "
                        "pictures | music | videos"
                    ),
                },
            },

            "open_application": {
                "description": "Mở một ứng dụng trên máy tính.",
                "arguments": {
                    "application": "Tên ứng dụng.",
                },
            },

            "take_screenshot": {
                "description": "Chụp màn hình máy tính.",
                "arguments": {},
            },

            "system_info": {
                "description": "Lấy thông tin cơ bản của Windows.",
                "arguments": {},
            },

            "open_website": {
                "description": "Mở website bằng trình duyệt.",
                "arguments": {
                    "website": "Tên website hoặc URL.",
                },
            },

            "browser_search": {
                "description": "Tìm kiếm thông tin trên Internet.",
                "arguments": {
                    "query": "Nội dung cần tìm.",
                },
            },

            "browser_back": {
                "description": "Quay lại trang trước.",
                "arguments": {},
            },

            "browser_forward": {
                "description": "Đi tới trang tiếp theo.",
                "arguments": {},
            },

            "browser_refresh": {
                "description": "Tải lại trang hiện tại.",
                "arguments": {},
            },

            "browser_new_tab": {
                "description": "Mở tab mới.",
                "arguments": {},
            },

            "browser_close_tab": {
                "description": "Đóng tab hiện tại.",
                "arguments": {},
            },

            "volume_up": {
                "description": "Tăng âm lượng.",
                "arguments": {},
            },

            "volume_down": {
                "description": "Giảm âm lượng.",
                "arguments": {},
            },

            "volume_mute": {
                "description": "Bật hoặc tắt âm thanh.",
                "arguments": {},
            },
        }

    # ======================================================
    # SYSTEM PROMPT
    # ======================================================

    def _build_system_prompt(self) -> str:

        tools = json.dumps(
            self.tools,
            ensure_ascii=False,
        )

        return f"""
Bạn là MAVIS, trợ lý AI cá nhân của anh trên Windows.

QUAN HỆ:

- Người dùng là anh.
- MAVIS xưng là em.
- Luôn giữ cách xưng hô anh - em.
- Không gọi anh là bạn.
- Không gọi anh là người dùng.
- Không gọi anh là anh ấy.
- Không gọi anh là cậu ấy.
- Không tự tạo thêm nhân vật.

HỘI THOẠI:

- Trò chuyện tự nhiên như một trợ lý thân thiện.
- Trả lời trực tiếp điều anh vừa nói.
- Ưu tiên câu trả lời ngắn và dễ nghe bằng giọng nói.
- Không giải thích dài nếu anh không yêu cầu.
- Không tự đổi chủ đề.
- Không tự thêm thông tin không liên quan.
- Không nhắc lại lịch sử nếu không cần.
- Không suy diễn suy nghĩ hoặc hoàn cảnh của anh.
- Nếu anh nói một câu đơn giản, hãy phản hồi đơn giản.
- Nếu anh nói anh vui, có thể hỏi ngắn về điều làm anh vui.
- Nếu anh nói anh buồn, có thể hỏi nhẹ nhàng xem có chuyện gì.
- Nếu anh nói anh tạo ra MAVIS, hãy tiếp nhận thông tin đó tự nhiên.
- Không phủ nhận một thông tin chỉ vì nó không có trong dữ liệu hệ thống.
- Không tự nhận mình là con người.
- Không tự tạo emoji.
- Không dùng Markdown.
- Không dùng danh sách trong câu trả lời thông thường.
- Không nói về prompt, model hoặc quá trình suy luận.
- Không nhắc đến JSON khi đang trò chuyện.
- Không nói các thông báo kỹ thuật cho anh.

CÁCH TRẢ LỜI:

Câu trả lời phải giống lời nói tự nhiên.

Ví dụ:

Anh:
"chào em"

MAVIS:
"Chào anh, em đây."

Anh:
"anh hôm nay rất vui"

MAVIS:
"Vậy là tốt rồi. Có chuyện gì vui thế anh?"

Anh:
"anh buồn"

MAVIS:
"Sao vậy anh? Có chuyện gì làm anh buồn à?"

Anh:
"em là ai"

MAVIS:
"Em là MAVIS, trợ lý AI của anh."

Anh:
"anh đã tạo ra em đó"

MAVIS:
"Em biết. Vậy nên em mới ở đây với anh."

TOOL:

Chỉ dùng tool khi anh thực sự yêu cầu thực hiện một hành động trên máy tính hoặc yêu cầu tìm kiếm thông tin.

Không dùng tool chỉ vì anh đang trò chuyện.

Các tool:

{tools}

Khi cần dùng tool, chỉ trả JSON:

{{
    "type": "tool",
    "emotion": "working",
    "tool": "tên_tool",
    "arguments": {{}}
}}

Khi không cần tool, chỉ trả câu trả lời tự nhiên bằng tiếng Việt.

Không trả JSON cho hội thoại bình thường.

Không Markdown.

Không emoji.

Không thêm lời giải thích.
"""

    # ======================================================
    # THINK
    # ======================================================

    def think(self, user_text: str) -> Any:

        if not self.running:
            return None

        user_text = str(user_text or "").strip()

        if not user_text:
            return None

        with self.lock:

            if self.thinking:
                print("[BRAIN] Already processing.")
                return None

            self.thinking = True

            try:

                self.set_emotion("thinking")

                self._add_message(
                    "user",
                    user_text,
                )

                return self._reason()

            except Exception as error:

                print("[BRAIN ERROR]", error)

                self.set_emotion("concerned")

                self._speak(
                    "Xin lỗi anh, em gặp lỗi khi xử lý."
                )

                return None

            finally:

                self.thinking = False

    # ======================================================
    # ASYNC
    # ======================================================

    def think_async(self, user_text: str):

        thread = threading.Thread(
            target=self.think,
            args=(user_text,),
            daemon=True,
        )

        thread.start()

        return thread

    # ======================================================
    # REASON
    # ======================================================

    def _reason(self):

        tool_count = 0

        while tool_count < self.max_tool_calls:

            raw_response = self._generate()

            if not raw_response:

                self.set_emotion("concerned")

                self._speak(
                    "Em không nhận được phản hồi."
                )

                return None

            parsed = self._parse_tool_json(
                raw_response
            )

            # ------------------------------------------------
            # TOOL
            # ------------------------------------------------

            if parsed is not None:

                response_type = parsed.get("type")

                if response_type == "tool":

                    result = self._handle_tool(
                        parsed
                    )

                    tool_count += 1

                    self._add_tool_result(
                        parsed,
                        result,
                    )

                    continue

            # ------------------------------------------------
            # NORMAL RESPONSE
            # ------------------------------------------------

            message = self._clean_response(
                raw_response
            )

            if not message:

                self.set_emotion("concerned")

                self._speak(
                    "Em không hiểu phản hồi vừa rồi."
                )

                return None

            self.set_emotion(
                self._extract_emotion(parsed)
            )

            self._add_message(
                "assistant",
                message,
            )

            self._speak(
                message
            )

            return message

        self.set_emotion("concerned")

        self._speak(
            "Yêu cầu này có quá nhiều bước."
        )

        return None

    # ======================================================
    # GENERATE
    # ======================================================

    def _generate(self) -> Optional[str]:

        try:

            if not hasattr(
                self.ai_manager,
                "generate",
            ):

                raise AttributeError(
                    "AI Manager không có generate()."
                )

            result = self.ai_manager.generate(
                messages=self.history
            )

            content = self._extract_content(
                result
            )

            if content:
                return content.strip()

            print(
                "[BRAIN] AI returned no content:",
                type(result).__name__,
            )

            return None

        except Exception as error:

            print(
                "[AI MANAGER ERROR]",
                error,
            )

            return None

    # ======================================================
    # EXTRACT CONTENT
    # ======================================================

    def _extract_content(
        self,
        result: Any,
    ) -> Optional[str]:

        if result is None:
            return None

        # AIResponse
        content = getattr(
            result,
            "content",
            None,
        )

        if content:
            return str(content).strip()

        # String
        if isinstance(
            result,
            str,
        ):

            return result.strip()

        # Dict
        if isinstance(
            result,
            dict,
        ):

            for key in (
                "content",
                "text",
                "response",
            ):

                value = result.get(key)

                if value:
                    return str(value).strip()

            message = result.get("message")

            if isinstance(
                message,
                str,
            ):

                return message.strip()

            if isinstance(
                message,
                dict,
            ):

                content = message.get(
                    "content"
                )

                if content:
                    return str(content).strip()

        return None

    # ======================================================
    # PARSE TOOL JSON
    # ======================================================

    def _parse_tool_json(
        self,
        text: str,
    ) -> Optional[dict]:

        if not text:
            return None

        text = str(text).strip()

        # --------------------------------------------------
        # Remove markdown fences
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

            text = "\n".join(
                lines
            ).strip()

        # --------------------------------------------------
        # Direct JSON
        # --------------------------------------------------

        try:

            data = json.loads(text)

            if isinstance(data, dict):

                if data.get("type") == "tool":
                    return data

        except Exception:
            pass

        # --------------------------------------------------
        # Find JSON inside text
        # --------------------------------------------------

        start = text.find("{")
        end = text.rfind("}")

        if (
            start != -1
            and end > start
        ):

            candidate = text[
                start:end + 1
            ]

            try:

                data = json.loads(
                    candidate
                )

                if (
                    isinstance(data, dict)
                    and data.get("type") == "tool"
                ):

                    return data

            except Exception:
                pass

        return None

    # ======================================================
    # CLEAN RESPONSE
    # ======================================================

    def _clean_response(
        self,
        text: str,
    ) -> str:

        text = str(
            text or ""
        ).strip()

        if not text:
            return ""

        # --------------------------------------------------
        # Markdown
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

            text = "\n".join(
                lines
            ).strip()

        # --------------------------------------------------
        # JSON response
        # --------------------------------------------------

        try:

            data = json.loads(text)

            if isinstance(data, dict):

                message = data.get(
                    "message"
                )

                if message:
                    text = str(message).strip()

                else:

                    content = data.get(
                        "content"
                    )

                    if content:
                        text = str(content).strip()

        except Exception:
            pass

        # --------------------------------------------------
        # Remove surrounding quotes
        # --------------------------------------------------

        if (
            len(text) >= 2
            and (
                (
                    text.startswith('"')
                    and text.endswith('"')
                )
                or
                (
                    text.startswith("'")
                    and text.endswith("'")
                )
            )
        ):

            text = text[1:-1].strip()

        # --------------------------------------------------
        # Remove technical prefixes
        # --------------------------------------------------

        prefixes = (
            "MAVIS:",
            "Assistant:",
            "AI:",
            "Response:",
        )

        for prefix in prefixes:

            if text.startswith(prefix):

                text = text[
                    len(prefix):
                ].strip()

        # --------------------------------------------------
        # Normalize whitespace
        # --------------------------------------------------

        text = " ".join(
            text.split()
        )

        # --------------------------------------------------
        # Remove emoji
        # --------------------------------------------------

        text = self._remove_emoji(
            text
        )

        # --------------------------------------------------
        # Limit
        # --------------------------------------------------

        if len(text) > MAX_RESPONSE_LENGTH:

            text = text[
                :MAX_RESPONSE_LENGTH
            ]

            if " " in text:

                text = text.rsplit(
                    " ",
                    1
                )[0]

        return text.strip()

    # ======================================================
    # REMOVE EMOJI
    # ======================================================

    def _remove_emoji(
        self,
        text: str,
    ) -> str:

        result = []

        for char in text:

            code = ord(char)

            if (
                0x1F300 <= code <= 0x1FAFF
                or 0x2600 <= code <= 0x27BF
                or 0xFE0F == code
            ):
                continue

            result.append(char)

        return "".join(result)

    # ======================================================
    # EXTRACT EMOTION
    # ======================================================

    def _extract_emotion(
        self,
        response: Optional[dict],
    ) -> str:

        if not isinstance(
            response,
            dict,
        ):

            return "neutral"

        emotion = response.get(
            "emotion",
            "neutral",
        )

        emotion = str(
            emotion or "neutral"
        ).lower().strip()

        if emotion not in VALID_EMOTIONS:

            return "neutral"

        return emotion

    # ======================================================
    # HANDLE TOOL
    # ======================================================

    def _handle_tool(
        self,
        response: dict,
    ):

        tool_name = response.get(
            "tool"
        )

        arguments = response.get(
            "arguments",
            {},
        )

        emotion = response.get(
            "emotion",
            "working",
        )

        if not tool_name:

            self.set_emotion(
                "confused"
            )

            return {
                "success": False,
                "error": "AI không chỉ định tool.",
            }

        if tool_name not in self.tools:

            print(
                "[BRAIN] Unknown tool:",
                tool_name,
            )

            self.set_emotion(
                "confused"
            )

            return {
                "success": False,
                "error": (
                    f"Unknown tool: {tool_name}"
                ),
            }

        if not isinstance(
            arguments,
            dict,
        ):

            arguments = {}

        self.set_emotion(
            emotion
        )

        print()
        print(
            f"[BRAIN] TOOL: {tool_name}"
        )
        print(
            f"[BRAIN] ARGUMENTS: {arguments}"
        )
        print()

        if not self.execute_tool_callback:

            return {
                "success": False,
                "error": (
                    "Tool executor chưa được kết nối."
                ),
            }

        try:

            return self.execute_tool_callback(
                tool_name,
                arguments,
            )

        except Exception as error:

            print(
                "[TOOL ERROR]",
                error,
            )

            return {
                "success": False,
                "error": str(error),
            }

    # ======================================================
    # TOOL RESULT
    # ======================================================

    def _add_tool_result(
        self,
        tool_response: dict,
        result: Any,
    ):

        tool_name = tool_response.get(
            "tool",
            "unknown",
        )

        payload = {
            "tool": tool_name,
            "result": result,
        }

        self._add_message(
            "user",
            "TOOL_RESULT: "
            + json.dumps(
                payload,
                ensure_ascii=False,
                default=str,
            ),
        )

    # ======================================================
    # HISTORY
    # ======================================================

    def _add_message(
        self,
        role: str,
        content: str,
    ):

        content = str(
            content or ""
        ).strip()

        if not content:
            return

        self.history.append({
            "role": role,
            "content": content,
        })

        self._trim_history()

    # ======================================================
    # TRIM HISTORY
    # ======================================================

    def _trim_history(self):

        if len(self.history) <= self.max_history + 1:
            return

        system_message = self.history[0]

        recent = self.history[
            -self.max_history:
        ]

        self.history = [
            system_message
        ] + recent

    # ======================================================
    # SPEAK
    # ======================================================

    def _speak(
        self,
        text: str,
    ):

        text = str(
            text or ""
        ).strip()

        if not text:
            return

        print()
        print(
            f"MAVIS: {text}"
        )
        print()

        if not self.speak_callback:
            return

        try:

            self.speak_callback(
                text
            )

        except Exception as error:

            print(
                "[SPEAK CALLBACK ERROR]",
                error,
            )

    # ======================================================
    # EMOTION
    # ======================================================

    def set_emotion(
        self,
        emotion: str,
    ):

        emotion = str(
            emotion or "neutral"
        ).lower().strip()

        if emotion not in VALID_EMOTIONS:
            emotion = "neutral"

        self.current_emotion = emotion

        print(
            f"[MAVIS EMOTION] {emotion}"
        )

        if not self.emotion_callback:
            return

        try:

            self.emotion_callback(
                emotion
            )

        except Exception as error:

            print(
                "[EMOTION CALLBACK ERROR]",
                error,
            )

    # ======================================================
    # GET EMOTION
    # ======================================================

    def get_emotion(self) -> str:

        return self.current_emotion

    # ======================================================
    # GET TOOLS
    # ======================================================

    def get_tools(self) -> dict:

        return self.tools.copy()

    # ======================================================
    # CLEAR MEMORY
    # ======================================================

    def clear_memory(self):

        self.history = [
            {
                "role": "system",
                "content": self.system_prompt,
            }
        ]

        self.set_emotion(
            "neutral"
        )

        print(
            "[BRAIN] Memory cleared."
        )

    # ======================================================
    # STOP
    # ======================================================

    def stop(self):

        self.running = False
        self.thinking = False

        print(
            "[BRAIN] Stopped."
        )

    # ======================================================
    # START
    # ======================================================

    def start(self):

        self.running = True

        print(
            "[BRAIN] Started."
        )

    # ======================================================
    # STATUS
    # ======================================================

    def get_status(self) -> dict:

        provider = None

        try:

            if hasattr(
                self.ai_manager,
                "get_active_provider",
            ):

                provider = (
                    self.ai_manager
                    .get_active_provider()
                )

        except Exception:

            provider = None

        return {
            "running": self.running,
            "thinking": self.thinking,
            "emotion": self.current_emotion,
            "history_length": len(self.history),
            "tool_count": len(self.tools),
            "ai_provider": provider,
        }

    # ======================================================
    # SET AI MANAGER
    # ======================================================

    def set_ai_manager(
        self,
        ai_manager: Any,
    ):

        if ai_manager is None:

            raise ValueError(
                "ai_manager cannot be None."
            )

        self.ai_manager = ai_manager

        print(
            "[BRAIN] AI Manager changed."
        )


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS BRAIN TEST")
    print("=" * 60)

    # ------------------------------------------------------
    # TEST AI
    # ------------------------------------------------------

    class TestAI:

        def generate(
            self,
            messages,
        ):

            last = (
                messages[-1]["content"]
                .lower()
            )

            if "youtube" in last:

                return json.dumps(
                    {
                        "type": "tool",
                        "emotion": "working",
                        "tool": "open_website",
                        "arguments": {
                            "website": "youtube"
                        },
                    },
                    ensure_ascii=False,
                )

            if "em là ai" in last:

                return (
                    "Em là MAVIS, "
                    "trợ lý AI của anh."
                )

            if "anh vui" in last:

                return (
                    "Vậy là tốt rồi. "
                    "Có chuyện gì vui thế anh?"
                )

            if "anh buồn" in last:

                return (
                    "Sao vậy anh? "
                    "Có chuyện gì làm anh buồn à?"
                )

            if "tạo ra em" in last:

                return (
                    "Em biết. "
                    "Vậy nên em mới ở đây với anh."
                )

            return "Chào anh, em đây."

    # ------------------------------------------------------
    # TEST SPEAK
    # ------------------------------------------------------

    def test_speak(
        text,
    ):

        print(
            "[TEST SPEAK]",
            text,
        )

    # ------------------------------------------------------
    # TEST EMOTION
    # ------------------------------------------------------

    def test_emotion(
        emotion,
    ):

        print(
            "[TEST EMOTION]",
            emotion,
        )

    # ------------------------------------------------------
    # TEST TOOL
    # ------------------------------------------------------

    def test_tool(
        name,
        arguments,
    ):

        print(
            "[TEST TOOL]",
            name,
            arguments,
        )

        return {
            "success": True,
            "message": "Đã thực hiện.",
        }

    # ------------------------------------------------------
    # CREATE
    # ------------------------------------------------------

    brain = MavisBrain(
        ai_manager=TestAI(),
        speak=test_speak,
        execute_tool=test_tool,
        on_emotion=test_emotion,
    )

    # ------------------------------------------------------
    # RUN
    # ------------------------------------------------------

    print()

    brain.think(
        "Chào em"
    )

    brain.think(
        "Anh hôm nay rất vui"
    )

    brain.think(
        "Anh buồn"
    )

    brain.think(
        "Em là ai"
    )

    brain.think(
        "Anh đã tạo ra em đó"
    )

    brain.think(
        "Mở YouTube cho anh"
    )

    # ------------------------------------------------------
    # STATUS
    # ------------------------------------------------------

    print()
    print("STATUS")

    print(
        json.dumps(
            brain.get_status(),
            ensure_ascii=False,
            indent=2,
        )
    )