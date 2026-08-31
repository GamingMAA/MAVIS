# ==========================================================
# MAVIS - AI PROVIDER INTERFACE
# ai/provider.py
# ==========================================================
#
# Đây là "hợp đồng" chung cho tất cả AI của MAVIS.
#
# Các provider:
#
#   Ollama
#   OpenAI
#   Gemini
#   Claude
#   OpenRouter
#   ...
#
# đều phải tuân theo giao diện này.
#
# Brain không cần biết AI nào đang chạy.
#
# ==========================================================

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


# ==========================================================
# AI RESPONSE
# ==========================================================

class AIResponse:
    """
    Chuẩn hóa phản hồi từ AI provider.
    """

    def __init__(
        self,
        content: str = "",
        provider: str = "",
        model: str = "",
        success: bool = True,
        error: Optional[str] = None,
        raw: Any = None,
    ):
        self.content = content or ""

        self.provider = provider or ""

        self.model = model or ""

        self.success = success

        self.error = error

        self.raw = raw

    # ======================================================
    # TO DICT
    # ======================================================

    def to_dict(self) -> Dict[str, Any]:

        return {
            "content": self.content,
            "provider": self.provider,
            "model": self.model,
            "success": self.success,
            "error": self.error,
        }

    # ======================================================
    # STRING
    # ======================================================

    def __str__(self):

        return self.content


# ==========================================================
# AI PROVIDER
# ==========================================================

class AIProvider(ABC):
    """
    Interface chung cho mọi AI provider.

    Mọi AI backend của MAVIS phải kế thừa class này.
    """

    # ======================================================
    # INIT
    # ======================================================

    def __init__(
        self,
        name: str,
        model: str = "",
    ):

        self.name = name

        self.model = model

        self.enabled = True

    # ======================================================
    # GENERATE
    # ======================================================

    @abstractmethod
    def generate(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> AIResponse:
        """
        Gửi conversation tới AI.

        Parameters
        ----------
        messages:
            Danh sách message:

            [
                {
                    "role": "system",
                    "content": "..."
                },
                {
                    "role": "user",
                    "content": "..."
                }
            ]

        Returns
        -------
        AIResponse
        """

        raise NotImplementedError

    # ======================================================
    # TEST CONNECTION
    # ======================================================

    @abstractmethod
    def test_connection(self) -> bool:
        """
        Kiểm tra provider có hoạt động hay không.
        """

        raise NotImplementedError

    # ======================================================
    # GET INFO
    # ======================================================

    def get_info(self) -> Dict[str, Any]:
        """
        Thông tin provider.
        """

        return {
            "name": self.name,
            "model": self.model,
            "enabled": self.enabled,
        }

    # ======================================================
    # ENABLE
    # ======================================================

    def enable(self):

        self.enabled = True

    # ======================================================
    # DISABLE
    # ======================================================

    def disable(self):

        self.enabled = False

    # ======================================================
    # SET MODEL
    # ======================================================

    def set_model(
        self,
        model: str
    ):

        if not model:

            return

        self.model = model


# ==========================================================
# PROVIDER ERROR
# ==========================================================

class AIProviderError(Exception):
    """
    Lỗi chung của AI provider.
    """

    pass


# ==========================================================
# CONNECTION ERROR
# ==========================================================

class AIConnectionError(
    AIProviderError
):
    """
    Không thể kết nối tới AI.
    """

    pass


# ==========================================================
# AUTHENTICATION ERROR
# ==========================================================

class AIAuthenticationError(
    AIProviderError
):
    """
    API key hoặc authentication không hợp lệ.
    """

    pass


# ==========================================================
# RATE LIMIT ERROR
# ==========================================================

class AIRateLimitError(
    AIProviderError
):
    """
    API bị giới hạn request.
    """

    pass


# ==========================================================
# MODEL ERROR
# ==========================================================

class AIModelError(
    AIProviderError
):
    """
    Model không tồn tại hoặc không khả dụng.
    """

    pass


# ==========================================================
# HELPER
# ==========================================================

def normalize_messages(
    messages: List[Dict[str, str]]
) -> List[Dict[str, str]]:
    """
    Chuẩn hóa messages trước khi gửi provider.

    Đảm bảo mọi message đều có:

        role
        content
    """

    normalized = []

    for message in messages:

        if not isinstance(
            message,
            dict
        ):
            continue

        role = str(
            message.get(
                "role",
                "user"
            )
        )

        content = str(
            message.get(
                "content",
                ""
            )
        )

        if not content:

            continue

        normalized.append({
            "role": role,
            "content": content,
        })

    return normalized


# ==========================================================
# TEST PROVIDER
# ==========================================================

class TestProvider(
    AIProvider
):
    """
    Provider giả để kiểm tra hệ thống.

    Không cần Internet.
    Không cần API key.
    """

    def __init__(
        self,
        model: str = "test-model"
    ):

        super().__init__(
            name="test",
            model=model
        )

    # ======================================================
    # GENERATE
    # ======================================================

    def generate(
        self,
        messages,
        **kwargs
    ) -> AIResponse:

        messages = normalize_messages(
            messages
        )

        if not messages:

            return AIResponse(
                content="",
                provider=self.name,
                model=self.model,
                success=False,
                error="No messages provided."
            )

        last_message = messages[-1]

        content = last_message.get(
            "content",
            ""
        )

        # --------------------------------------------------
        # TEST RESPONSE
        # --------------------------------------------------

        if "youtube" in content.lower():

            response = """
{
    "type": "tool",
    "emotion": "working",
    "tool": "open_youtube",
    "arguments": {}
}
"""

        else:

            response = """
{
    "type": "response",
    "emotion": "happy",
    "message": "Xin chào! Tôi là MAVIS."
}
"""

        return AIResponse(
            content=response.strip(),
            provider=self.name,
            model=self.model,
            success=True,
        )

    # ======================================================
    # TEST CONNECTION
    # ======================================================

    def test_connection(self) -> bool:

        return True


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("MAVIS AI PROVIDER TEST")
    print("=" * 60)

    provider = TestProvider()

    print(
        "\nProvider:"
    )

    print(
        provider.get_info()
    )

    messages = [
        {
            "role": "system",
            "content": "You are MAVIS."
        },
        {
            "role": "user",
            "content": "Xin chào MAVIS."
        }
    ]

    result = provider.generate(
        messages
    )

    print(
        "\nResponse:"
    )

    print(
        result.content
    )

    print(
        "\nStatus:"
    )

    print(
        result.to_dict()
    )

    print(
        "\nConnection:"
    )

    print(
        provider.test_connection()
    )

    print(
        "\nProvider test finished."
    )