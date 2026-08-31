# ==========================================================
# MAVIS - AI MANAGER
# ai/manager.py
# ==========================================================
#
# Quản lý toàn bộ AI Provider của MAVIS.
#
# Brain chỉ giao tiếp với AIManager.
#
# Brain:
#
#     ai_manager.generate(...)
#
# AIManager:
#
#     Ollama
#     OpenAI
#     Gemini
#     Claude
#     OpenRouter
#     ...
#
# ==========================================================

from typing import Any, Dict, List, Optional

from .provider import (
    AIProvider,
    AIResponse,
)


# ==========================================================
# AI MANAGER
# ==========================================================

class AIManager:
    """
    Quản lý các AI provider của MAVIS.

    Ví dụ:

        manager.register(ollama)
        manager.register(openai)
        manager.register(gemini)

    Sau đó:

        manager.set_active_provider("ollama")

    hoặc:

        manager.generate(messages)
    """

    def __init__(
        self,
        fallback_enabled: bool = True,
    ):

        # --------------------------------------------------
        # PROVIDERS
        # --------------------------------------------------

        self.providers: Dict[
            str,
            AIProvider
        ] = {}

        # --------------------------------------------------
        # ACTIVE PROVIDER
        # --------------------------------------------------

        self.active_provider_name: Optional[
            str
        ] = None

        # --------------------------------------------------
        # FALLBACK
        # --------------------------------------------------

        self.fallback_enabled = (
            fallback_enabled
        )

        # Danh sách thứ tự fallback.
        self.fallback_order: List[
            str
        ] = []

    # ======================================================
    # REGISTER
    # ======================================================

    def register(
        self,
        provider: AIProvider,
        name: Optional[str] = None,
    ) -> bool:
        """
        Đăng ký AI provider.

        Ví dụ:

            manager.register(
                OllamaProvider(...)
            )
        """

        if not isinstance(
            provider,
            AIProvider
        ):

            raise TypeError(
                "provider must inherit from AIProvider."
            )

        provider_name = (
            name
            or provider.name
        )

        provider_name = str(
            provider_name
        ).strip().lower()

        if not provider_name:

            raise ValueError(
                "Provider name cannot be empty."
            )

        self.providers[
            provider_name
        ] = provider

        # Nếu chưa có AI đang active,
        # provider đầu tiên sẽ được chọn.

        if (
            self.active_provider_name
            is None
        ):

            self.active_provider_name = (
                provider_name
            )

        # Tự thêm vào fallback order.

        if provider_name not in (
            self.fallback_order
        ):

            self.fallback_order.append(
                provider_name
            )

        print(
            f"[AI MANAGER] Registered: "
            f"{provider_name}"
        )

        return True

    # ======================================================
    # UNREGISTER
    # ======================================================

    def unregister(
        self,
        name: str
    ) -> bool:
        """
        Xóa provider.
        """

        name = self._normalize_name(
            name
        )

        if name not in self.providers:

            return False

        del self.providers[name]

        if name in self.fallback_order:

            self.fallback_order.remove(
                name
            )

        if (
            self.active_provider_name
            == name
        ):

            self.active_provider_name = None

            # Chọn provider còn lại.

            for provider_name in (
                self.fallback_order
            ):

                if provider_name in (
                    self.providers
                ):

                    self.active_provider_name = (
                        provider_name
                    )

                    break

        print(
            f"[AI MANAGER] Unregistered: "
            f"{name}"
        )

        return True

    # ======================================================
    # SET ACTIVE PROVIDER
    # ======================================================

    def set_active_provider(
        self,
        name: str
    ) -> bool:
        """
        Chuyển AI đang sử dụng.

        Ví dụ:

            manager.set_active_provider(
                "openai"
            )
        """

        name = self._normalize_name(
            name
        )

        if name not in self.providers:

            print(
                f"[AI MANAGER] Provider not found: "
                f"{name}"
            )

            return False

        provider = self.providers[
            name
        ]

        if not provider.enabled:

            print(
                f"[AI MANAGER] Provider disabled: "
                f"{name}"
            )

            return False

        self.active_provider_name = name

        print(
            f"[AI MANAGER] Active AI: "
            f"{name}"
        )

        return True

    # ======================================================
    # ACTIVE PROVIDER
    # ======================================================

    def get_active_provider(
        self
    ) -> Optional[str]:
        """
        Trả về tên AI hiện tại.
        """

        return self.active_provider_name

    # ======================================================
    # ACTIVE OBJECT
    # ======================================================

    def get_active_provider_object(
        self
    ) -> Optional[AIProvider]:
        """
        Trả về object provider hiện tại.
        """

        if not self.active_provider_name:

            return None

        return self.providers.get(
            self.active_provider_name
        )

    # ======================================================
    # GET PROVIDER
    # ======================================================

    def get_provider(
        self,
        name: str
    ) -> Optional[AIProvider]:
        """
        Lấy một provider theo tên.
        """

        name = self._normalize_name(
            name
        )

        return self.providers.get(
            name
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
        Gửi request tới AI đang active.

        Nếu AI lỗi và fallback được bật,
        thử các AI khác theo thứ tự.
        """

        if not self.providers:

            return AIResponse(
                content="",
                provider="",
                model="",
                success=False,
                error=(
                    "No AI providers are registered."
                ),
            )

        # --------------------------------------------------
        # BUILD PROVIDER ORDER
        # --------------------------------------------------

        provider_order = (
            self._build_provider_order()
        )

        if not provider_order:

            return AIResponse(
                content="",
                provider="",
                model="",
                success=False,
                error=(
                    "No enabled AI providers available."
                ),
            )

        # --------------------------------------------------
        # GENERATE
        # --------------------------------------------------

        last_response = None

        for index, provider_name in enumerate(
            provider_order
        ):

            provider = self.providers.get(
                provider_name
            )

            if provider is None:

                continue

            if not provider.enabled:

                continue

            # ----------------------------------------------
            # FALLBACK MESSAGE
            # ----------------------------------------------

            if index > 0:

                print(
                    f"[AI MANAGER] "
                    f"Fallback -> {provider_name}"
                )

            else:

                print(
                    f"[AI MANAGER] "
                    f"Using -> {provider_name}"
                )

            # ----------------------------------------------
            # CALL PROVIDER
            # ----------------------------------------------

            try:

                response = provider.generate(
                    messages,
                    **kwargs
                )

                if response is None:

                    response = AIResponse(
                        content="",
                        provider=provider.name,
                        model=provider.model,
                        success=False,
                        error=(
                            "Provider returned None."
                        ),
                    )

                last_response = response

                # ------------------------------------------
                # SUCCESS
                # ------------------------------------------

                if response.success:

                    # Đảm bảo metadata luôn có.

                    if not response.provider:

                        response.provider = (
                            provider.name
                        )

                    if not response.model:

                        response.model = (
                            provider.model
                        )

                    # Provider thành công sẽ trở thành
                    # active provider.

                    self.active_provider_name = (
                        provider_name
                    )

                    return response

                # ------------------------------------------
                # FAILURE
                # ------------------------------------------

                print(
                    f"[AI MANAGER] "
                    f"{provider_name} failed: "
                    f"{response.error}"
                )

            except Exception as e:

                print(
                    f"[AI MANAGER] "
                    f"{provider_name} exception: "
                    f"{e}"
                )

                last_response = AIResponse(
                    content="",
                    provider=provider.name,
                    model=provider.model,
                    success=False,
                    error=str(e),
                )

            # ----------------------------------------------
            # FALLBACK CHECK
            # ----------------------------------------------

            if not self.fallback_enabled:

                break

        # --------------------------------------------------
        # ALL PROVIDERS FAILED
        # --------------------------------------------------

        if last_response is not None:

            return last_response

        return AIResponse(
            content="",
            provider="",
            model="",
            success=False,
            error=(
                "All AI providers failed."
            ),
        )

    # ======================================================
    # TEST PROVIDER
    # ======================================================

    def test_provider(
        self,
        name: str
    ) -> bool:
        """
        Kiểm tra một AI provider.
        """

        name = self._normalize_name(
            name
        )

        provider = self.providers.get(
            name
        )

        if provider is None:

            return False

        try:

            return bool(
                provider.test_connection()
            )

        except Exception as e:

            print(
                f"[AI TEST ERROR] "
                f"{name}: {e}"
            )

            return False

    # ======================================================
    # TEST ALL
    # ======================================================

    def test_all(
        self
    ) -> Dict[str, bool]:
        """
        Kiểm tra tất cả AI.
        """

        results = {}

        for name in self.providers:

            results[name] = (
                self.test_provider(name)
            )

        return results

    # ======================================================
    # ENABLE
    # ======================================================

    def enable_provider(
        self,
        name: str
    ) -> bool:
        """
        Bật provider.
        """

        name = self._normalize_name(
            name
        )

        provider = self.providers.get(
            name
        )

        if provider is None:

            return False

        provider.enable()

        print(
            f"[AI MANAGER] Enabled: "
            f"{name}"
        )

        return True

    # ======================================================
    # DISABLE
    # ======================================================

    def disable_provider(
        self,
        name: str
    ) -> bool:
        """
        Tắt provider.
        """

        name = self._normalize_name(
            name
        )

        provider = self.providers.get(
            name
        )

        if provider is None:

            return False

        provider.disable()

        print(
            f"[AI MANAGER] Disabled: "
            f"{name}"
        )

        # Nếu provider đang active,
        # chuyển sang provider khác.

        if (
            self.active_provider_name
            == name
        ):

            self._select_next_provider()

        return True

    # ======================================================
    # SET FALLBACK ORDER
    # ======================================================

    def set_fallback_order(
        self,
        providers: List[str]
    ):
        """
        Đặt thứ tự fallback.

        Ví dụ:

            [
                "ollama",
                "openai",
                "gemini",
                "anthropic"
            ]
        """

        new_order = []

        for name in providers:

            name = self._normalize_name(
                name
            )

            if name not in self.providers:

                continue

            if name not in new_order:

                new_order.append(
                    name
                )

        # Thêm provider chưa nằm trong danh sách.

        for name in self.providers:

            if name not in new_order:

                new_order.append(
                    name
                )

        self.fallback_order = new_order

        print(
            "[AI MANAGER] Fallback order:",
            self.fallback_order
        )

    # ======================================================
    # LIST PROVIDERS
    # ======================================================

    def list_providers(
        self
    ) -> List[Dict[str, Any]]:
        """
        Danh sách AI hiện có.
        """

        result = []

        for name, provider in (
            self.providers.items()
        ):

            info = provider.get_info()

            info["name"] = name

            info["active"] = (
                name
                == self.active_provider_name
            )

            result.append(
                info
            )

        return result

    # ======================================================
    # STATUS
    # ======================================================

    def get_status(
        self
    ) -> Dict[str, Any]:
        """
        Trạng thái AI Manager.
        """

        return {
            "active_provider": (
                self.active_provider_name
            ),
            "fallback_enabled": (
                self.fallback_enabled
            ),
            "fallback_order": list(
                self.fallback_order
            ),
            "providers": self.list_providers(),
        }

    # ======================================================
    # BUILD PROVIDER ORDER
    # ======================================================

    def _build_provider_order(
        self
    ) -> List[str]:
        """
        Xây danh sách provider sẽ được thử.
        """

        order = []

        # Active provider luôn thử đầu tiên.

        if self.active_provider_name:

            order.append(
                self.active_provider_name
            )

        # Sau đó là fallback order.

        if self.fallback_enabled:

            for name in self.fallback_order:

                if name not in order:

                    order.append(
                        name
                    )

        return order

    # ======================================================
    # SELECT NEXT
    # ======================================================

    def _select_next_provider(
        self
    ) -> Optional[str]:
        """
        Chọn provider tiếp theo đang enabled.
        """

        current = (
            self.active_provider_name
        )

        started = False

        for name in self.fallback_order:

            if name == current:

                started = True

                continue

            if not started:

                continue

            provider = self.providers.get(
                name
            )

            if provider is None:

                continue

            if not provider.enabled:

                continue

            self.active_provider_name = name

            print(
                f"[AI MANAGER] "
                f"Switched to: {name}"
            )

            return name

        # Nếu không tìm thấy phía sau,
        # tìm bất kỳ provider nào còn hoạt động.

        for name, provider in (
            self.providers.items()
        ):

            if not provider.enabled:

                continue

            self.active_provider_name = name

            print(
                f"[AI MANAGER] "
                f"Switched to: {name}"
            )

            return name

        self.active_provider_name = None

        return None

    # ======================================================
    # NORMALIZE NAME
    # ======================================================

    @staticmethod
    def _normalize_name(
        name: str
    ) -> str:

        if name is None:

            return ""

        return str(
            name
        ).strip().lower()


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    from .provider import TestProvider

    print("=" * 60)
    print("MAVIS AI MANAGER TEST")
    print("=" * 60)

    # ------------------------------------------------------
    # CREATE MANAGER
    # ------------------------------------------------------

    manager = AIManager(
        fallback_enabled=True
    )

    # ------------------------------------------------------
    # REGISTER TEST PROVIDERS
    # ------------------------------------------------------

    test_ai_1 = TestProvider(
        model="test-model-1"
    )

    test_ai_2 = TestProvider(
        model="test-model-2"
    )

    manager.register(
        test_ai_1,
        "test1"
    )

    manager.register(
        test_ai_2,
        "test2"
    )

    # ------------------------------------------------------
    # FALLBACK ORDER
    # ------------------------------------------------------

    manager.set_fallback_order([
        "test1",
        "test2",
    ])

    # ------------------------------------------------------
    # STATUS
    # ------------------------------------------------------

    print(
        "\nSTATUS:"
    )

    print(
        manager.get_status()
    )

    # ------------------------------------------------------
    # ACTIVE
    # ------------------------------------------------------

    print(
        "\nACTIVE:"
    )

    print(
        manager.get_active_provider()
    )

    # ------------------------------------------------------
    # GENERATE
    # ------------------------------------------------------

    messages = [
        {
            "role": "system",
            "content": "You are MAVIS."
        },
        {
            "role": "user",
            "content": "Xin chào MAVIS."
        },
    ]

    response = manager.generate(
        messages
    )

    print(
        "\nRESPONSE:"
    )

    print(
        response.content
    )

    print(
        "\nPROVIDER:"
    )

    print(
        response.provider
    )

    print(
        "\nMODEL:"
    )

    print(
        response.model
    )

    # ------------------------------------------------------
    # TEST ALL
    # ------------------------------------------------------

    print(
        "\nTEST ALL:"
    )

    print(
        manager.test_all()
    )

    print(
        "\nAI Manager test finished."
    )

