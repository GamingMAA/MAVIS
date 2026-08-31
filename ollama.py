# ==========================================================
# MAVIS - OLLAMA PROVIDER
# ai/ollama.py
# ==========================================================
#
# Kết nối MAVIS với Ollama chạy local.
#
# Brain
#   ↓
# AIManager
#   ↓
# OllamaProvider
#   ↓
# Ollama API
#
# Mục tiêu:
#
# - Qwen3.5 0.8B
# - Chạy nhẹ
# - Phản hồi nhanh
# - Không hiển thị Thinking
# - Trả lời ngắn gọn
# - Hoạt động ổn định với MAVIS
#
# ==========================================================

import json
import urllib.error
import urllib.request
from typing import Any, Dict, List

from .provider import (
    AIConnectionError,
    AIModelError,
    AIProvider,
    AIResponse,
    normalize_messages,
)


# ==========================================================
# CONFIG
# ==========================================================

DEFAULT_OLLAMA_URL = (
    "http://127.0.0.1:11434"
)

DEFAULT_OLLAMA_MODEL = (
    "qwen3.5:0.8b"
)

DEFAULT_TIMEOUT = 60


# ==========================================================
# OLLAMA PROVIDER
# ==========================================================

class OllamaProvider(AIProvider):
    """
    Provider Ollama dành cho MAVIS.

    Mặc định sử dụng:

        qwen3.5:0.8b

    Thinking được tắt để MAVIS nhận trực tiếp
    câu trả lời thay vì phần suy luận dài.
    """

    def __init__(
        self,
        model: str = DEFAULT_OLLAMA_MODEL,
        base_url: str = DEFAULT_OLLAMA_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ):

        super().__init__(
            name="ollama",
            model=model,
        )

        self.base_url = (
            str(base_url)
            .strip()
            .rstrip("/")
        )

        self.timeout = max(
            1,
            int(timeout)
        )

    # ======================================================
    # GENERATE
    # ======================================================

    def generate(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any,
    ) -> AIResponse:
        """
        Gửi conversation tới Ollama.

        Ollama API:

            POST /api/chat
        """

        messages = normalize_messages(
            messages
        )

        if not messages:

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error="No messages provided.",
            )

        # --------------------------------------------------
        # OPTIONS
        # --------------------------------------------------

        temperature = kwargs.get(
            "temperature",
            0.7,
        )

        stream = kwargs.get(
            "stream",
            False,
        )

        # Số token tối đa cho câu trả lời.
        #
        # MAVIS là trợ lý nói chuyện,
        # không cần câu trả lời quá dài.
        #
        max_tokens = kwargs.get(
            "max_tokens",
            256,
        )

        # Context vừa phải để tiết kiệm RAM.
        #
        # Có thể tăng sau nếu cần.
        num_ctx = kwargs.get(
            "num_ctx",
            4096,
        )

        options = kwargs.get(
            "options",
            {},
        )

        if not isinstance(
            options,
            dict
        ):

            options = {}

        # --------------------------------------------------
        # DEFAULT OPTIONS
        # --------------------------------------------------

        options.setdefault(
            "temperature",
            temperature,
        )

        options.setdefault(
            "num_predict",
            max_tokens,
        )

        options.setdefault(
            "num_ctx",
            num_ctx,
        )

        # --------------------------------------------------
        # PAYLOAD
        # --------------------------------------------------
        #
        # think=False rất quan trọng.
        #
        # MAVIS không cần nhận:
        #
        # Thinking Process:
        # 1...
        # 2...
        # 3...
        #
        # mà chỉ cần câu trả lời cuối.
        #
        # Ollama hỗ trợ tham số think=false
        # cho Chat API.
        # --------------------------------------------------

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "think": False,
            "options": options,
        }

        # --------------------------------------------------
        # URL
        # --------------------------------------------------

        url = (
            f"{self.base_url}/api/chat"
        )

        # --------------------------------------------------
        # ENCODE
        # --------------------------------------------------

        try:

            data = json.dumps(
                payload,
                ensure_ascii=False,
            ).encode("utf-8")

        except Exception as error:

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=(
                    "Failed to encode request: "
                    f"{error}"
                ),
            )

        # --------------------------------------------------
        # REQUEST
        # --------------------------------------------------

        request = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": (
                    "application/json"
                ),
                "Accept": (
                    "application/json"
                ),
            },
            method="POST",
        )

        # --------------------------------------------------
        # SEND
        # --------------------------------------------------

        try:

            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
            ) as response:

                raw_data = (
                    response.read()
                    .decode("utf-8")
                )

        except urllib.error.HTTPError as error:

            try:

                error_body = (
                    error.read()
                    .decode("utf-8")
                )

            except Exception:

                error_body = ""

            error_message = (
                f"HTTP {error.code}"
            )

            if error_body:

                error_message += (
                    f": {error_body}"
                )

            print(
                "[OLLAMA HTTP ERROR]",
                error_message,
            )

            # --------------------------------------------------
            # MODEL NOT FOUND
            # --------------------------------------------------

            if error.code == 404:

                raise AIModelError(
                    error_message
                )

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=error_message,
            )

        except urllib.error.URLError as error:

            print(
                "[OLLAMA CONNECTION ERROR]",
                error,
            )

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=(
                    "Cannot connect to Ollama: "
                    f"{error}"
                ),
            )

        except TimeoutError as error:

            print(
                "[OLLAMA TIMEOUT]",
                error,
            )

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=(
                    "Ollama request timed out."
                ),
            )

        except Exception as error:

            print(
                "[OLLAMA ERROR]",
                error,
            )

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=str(error),
            )

        # ==================================================
        # STREAM RESPONSE
        # ==================================================
        #
        # Streaming response của Ollama là nhiều JSON
        # object nối tiếp nhau.
        #
        # Vì vậy phải parse stream trước khi json.loads()
        # toàn bộ raw_data.
        # ==================================================

        if stream:

            return self._parse_stream_response(
                raw_data
            )

        # ==================================================
        # NORMAL RESPONSE
        # ==================================================

        try:

            result = json.loads(
                raw_data
            )

        except json.JSONDecodeError as error:

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=(
                    "Invalid JSON returned by Ollama: "
                    f"{error}"
                ),
                raw=raw_data,
            )

        # --------------------------------------------------
        # API ERROR
        # --------------------------------------------------

        if result.get("error"):

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=str(
                    result["error"]
                ),
                raw=result,
            )

        # --------------------------------------------------
        # MESSAGE
        # --------------------------------------------------

        message = result.get(
            "message"
        )

        if not isinstance(
            message,
            dict
        ):

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error=(
                    "Ollama response does not "
                    "contain a valid message."
                ),
                raw=result,
            )

        # --------------------------------------------------
        # CONTENT
        # --------------------------------------------------

        content = message.get(
            "content",
            ""
        )

        if content is None:

            content = ""

        content = str(
            content
        ).strip()

        # --------------------------------------------------
        # THINKING SAFETY
        # --------------------------------------------------
        #
        # Trong trường hợp một phiên bản Ollama/model
        # vẫn trả thinking, MAVIS chỉ lấy content.
        #
        # Không đưa message["thinking"] ra ngoài.
        # --------------------------------------------------

        return AIResponse(
            content=content,
            provider=self.name,
            model=self.model,
            success=True,
            raw=result,
        )

    # ======================================================
    # STREAM PARSER
    # ======================================================

    def _parse_stream_response(
        self,
        raw_data: str
    ) -> AIResponse:
        """
        Parse Ollama streaming response.

        Mỗi dòng thường là một JSON object.
        """

        chunks = []

        last_raw = None

        for line in raw_data.splitlines():

            line = line.strip()

            if not line:
                continue

            try:

                data = json.loads(
                    line
                )

            except json.JSONDecodeError:

                continue

            last_raw = data

            # ----------------------------------------------
            # ERROR
            # ----------------------------------------------

            if data.get("error"):

                return AIResponse(
                    content="",
                    provider=self.name,
                    model=self.model,
                    success=False,
                    error=str(
                        data["error"]
                    ),
                    raw=data,
                )

            # ----------------------------------------------
            # MESSAGE
            # ----------------------------------------------

            message = data.get(
                "message",
                {}
            )

            if not isinstance(
                message,
                dict
            ):

                continue

            # ----------------------------------------------
            # CONTENT
            # ----------------------------------------------

            content = message.get(
                "content",
                ""
            )

            if content:

                chunks.append(
                    str(content)
                )

            # --------------------------------------------------
            # CỐ Ý KHÔNG LẤY:
            #
            # message["thinking"]
            #
            # MAVIS chỉ cần content.
            # --------------------------------------------------

        final_content = "".join(
            chunks
        ).strip()

        return AIResponse(
            content=final_content,
            provider=self.name,
            model=self.model,
            success=True,
            raw=(
                last_raw
                if last_raw is not None
                else raw_data
            ),
        )

    # ======================================================
    # TEST CONNECTION
    # ======================================================

    def test_connection(
        self
    ) -> bool:
        """
        Kiểm tra Ollama có đang chạy hay không.
        """

        url = (
            f"{self.base_url}/api/tags"
        )

        request = urllib.request.Request(
            url,
            headers={
                "Accept": (
                    "application/json"
                )
            },
            method="GET",
        )

        try:

            with urllib.request.urlopen(
                request,
                timeout=5,
            ) as response:

                status = response.status

                return (
                    200 <= status < 300
                )

        except Exception as error:

            print(
                "[OLLAMA TEST ERROR]",
                error,
            )

            return False

    # ======================================================
    # CHECK MODEL
    # ======================================================

    def model_exists(
        self
    ) -> bool:
        """
        Kiểm tra model hiện tại có được
        cài trong Ollama hay không.
        """

        models = self.list_models()

        return self.model in models

    # ======================================================
    # LIST MODELS
    # ======================================================

    def list_models(
        self
    ) -> List[str]:
        """
        Lấy danh sách model Ollama
        đang cài trên máy.
        """

        url = (
            f"{self.base_url}/api/tags"
        )

        request = urllib.request.Request(
            url,
            headers={
                "Accept": (
                    "application/json"
                )
            },
            method="GET",
        )

        try:

            with urllib.request.urlopen(
                request,
                timeout=5,
            ) as response:

                raw_data = (
                    response.read()
                    .decode("utf-8")
                )

            data = json.loads(
                raw_data
            )

            models = data.get(
                "models",
                []
            )

            result = []

            for item in models:

                if not isinstance(
                    item,
                    dict
                ):

                    continue

                name = item.get(
                    "name"
                )

                if name:

                    result.append(
                        str(name)
                    )

            return result

        except Exception as error:

            print(
                "[OLLAMA LIST MODELS ERROR]",
                error,
            )

            return []

    # ======================================================
    # SET MODEL
    # ======================================================

    def set_model(
        self,
        model: str
    ):

        if not model:

            return

        self.model = str(
            model
        ).strip()

        print(
            f"[OLLAMA] Model: "
            f"{self.model}"
        )

    # ======================================================
    # SET BASE URL
    # ======================================================

    def set_base_url(
        self,
        base_url: str
    ):

        if not base_url:

            return

        self.base_url = (
            str(base_url)
            .strip()
            .rstrip("/")
        )

        print(
            f"[OLLAMA] URL: "
            f"{self.base_url}"
        )

    # ======================================================
    # INFO
    # ======================================================

    def get_info(
        self
    ) -> Dict[str, Any]:

        info = super().get_info()

        info.update({
            "base_url": self.base_url,
            "timeout": self.timeout,
            "thinking": False,
        })

        return info


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS OLLAMA PROVIDER TEST")
    print("=" * 60)

    # ------------------------------------------------------
    # CREATE PROVIDER
    # ------------------------------------------------------

    ollama = OllamaProvider(
        model=DEFAULT_OLLAMA_MODEL
    )

    print(
        "\nProvider:"
    )

    print(
        ollama.get_info()
    )

    # ------------------------------------------------------
    # CONNECTION
    # ------------------------------------------------------

    print(
        "\nChecking Ollama..."
    )

    connected = (
        ollama.test_connection()
    )

    print(
        "Connected:",
        connected
    )

    if not connected:

        print(
            "\nOllama is not available."
        )

        print(
            "Make sure Ollama is running."
        )

    else:

        # --------------------------------------------------
        # MODELS
        # --------------------------------------------------

        print(
            "\nInstalled models:"
        )

        models = (
            ollama.list_models()
        )

        for model in models:

            print(
                " -",
                model
            )

        # --------------------------------------------------
        # MODEL
        # --------------------------------------------------

        print(
            "\nCurrent model:",
            ollama.model
        )

        print(
            "Model exists:",
            ollama.model_exists()
        )

        # --------------------------------------------------
        # CHAT
        # --------------------------------------------------

        messages = [
            {
                "role": "system",
                "content": (
                    "Bạn là MAVIS, một trợ lý AI "
                    "thân thiện và ngắn gọn. "
                    "Hãy trả lời trực tiếp bằng tiếng Việt. "
                    "Không cần trình bày quá trình suy luận."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Tại sao bầu trời có màu xanh? "
                    "Hãy trả lời ngắn gọn và dễ hiểu."
                ),
            },
        ]

        print(
            "\nSending test message..."
        )

        response = ollama.generate(
            messages
        )

        print(
            "\nResponse:"
        )

        print(
            response.content
        )

        print(
            "\nProvider:",
            response.provider
        )

        print(
            "Model:",
            response.model
        )

        print(
            "Success:",
            response.success
        )

        if response.error:

            print(
                "Error:",
                response.error
            )

    print(
        "\nOllama provider test finished."
    )
