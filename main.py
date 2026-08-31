# ==========================================================
# MAVIS - MAIN
# main.py
# ==========================================================

import os
import sys
import threading
import time

from core.brain import MavisBrain
from core.presence import MavisPresence
from ai.manager import AIManager
from ai.ollama import OllamaProvider
from ui.orb import MAVISOrb


# ==========================================================
# CONFIG
# ==========================================================

OLLAMA_MODEL = os.getenv(
    "MAVIS_OLLAMA_MODEL",
    "qwen3.5:0.8b"
)

OLLAMA_URL = os.getenv(
    "MAVIS_OLLAMA_URL",
    "http://127.0.0.1:11434"
)

OLLAMA_TIMEOUT = 60


# ==========================================================
# MAVIS
# ==========================================================

class MAVIS:

    def __init__(self):

        self.running = False
        self.orb = None
        self.ai_manager = None
        self.brain = None
        self.presence = None
        self.console_thread = None

        print()
        print("=" * 50)
        print("MAVIS - AI PERSONAL ASSISTANT")
        print("Initializing...")
        print("=" * 50)

        self.initialize_ai()
        self.initialize_brain()
        self.initialize_presence()
        self.initialize_orb()

    # ======================================================
    # AI
    # ======================================================

    def initialize_ai(self):

        print("[AI] Initializing...")

        try:
            try:
                self.ai_manager = AIManager(
                    fallback_enabled=True
                )
            except TypeError:
                self.ai_manager = AIManager()

        except Exception as error:
            print(f"[AI MANAGER ERROR] {error}")
            raise

        try:
            ollama = OllamaProvider(
                model=OLLAMA_MODEL,
                base_url=OLLAMA_URL,
                timeout=OLLAMA_TIMEOUT
            )

            self.register_provider(
                "ollama",
                ollama
            )

            print(
                f"[AI] Ollama: READY ({OLLAMA_MODEL})"
            )

        except Exception as error:
            print(
                f"[AI] Ollama: ERROR - {error}"
            )
            raise

        try:
            if hasattr(
                self.ai_manager,
                "set_active_provider"
            ):
                self.ai_manager.set_active_provider(
                    "ollama"
                )

                print(
                    "[AI MANAGER] Active AI: ollama"
                )

        except Exception as error:
            print(
                f"[AI] Active provider error: {error}"
            )

    # ======================================================
    # REGISTER PROVIDER
    # ======================================================

    def register_provider(
        self,
        name,
        provider
    ):

        manager = self.ai_manager

        if hasattr(manager, "register"):

            manager.register(
                provider,
                name
            )
            return

        if hasattr(manager, "add_provider"):

            manager.add_provider(
                name,
                provider
            )
            return

        if hasattr(manager, "providers"):

            manager.providers[name] = provider
            return

        raise AttributeError(
            "AIManager không hỗ trợ register provider."
        )

    # ======================================================
    # BRAIN
    # ======================================================

    def initialize_brain(self):

        print("[BRAIN] Initializing...")

        try:
            self.brain = MavisBrain(
                ai_manager=self.ai_manager,
                speak=self.speak,
                execute_tool=self.execute_tool,
                on_emotion=self.on_emotion
            )

            print("[BRAIN] READY")

        except Exception as error:
            print(
                f"[BRAIN ERROR] {error}"
            )
            raise

    # ======================================================
    # PRESENCE
    # ======================================================

    def initialize_presence(self):

        print("[PRESENCE] Initializing...")

        try:
            self.presence = MavisPresence(
                ai_manager=self.ai_manager,
                speak=self.speak,
                on_emotion=self.on_emotion
            )

            print("[PRESENCE] READY")

        except Exception as error:
            print(
                f"[PRESENCE ERROR] {error}"
            )

            self.presence = None

    # ======================================================
    # ORB
    # ======================================================

    def initialize_orb(self):

        print("[ORB] Initializing...")

        try:
            self.orb = MAVISOrb()
            print("[ORB] READY")

        except Exception as error:
            print(
                f"[ORB ERROR] {error}"
            )

            self.orb = None

    # ======================================================
    # SPEAK
    # ======================================================

    def speak(self, text):

        if not text:
            return

        text = str(text).strip()

        if not text:
            return

        print()
        print(f"MAVIS: {text}")
        print()

        if self.orb:

            try:
                self.orb.speaking()
            except Exception:
                pass

    # ======================================================
    # EMOTION
    # ======================================================

    def on_emotion(self, emotion):

        emotion = str(
            emotion or "neutral"
        ).lower().strip()

        print(
            f"[EMOTION] {emotion}"
        )

        if not self.orb:
            return

        try:

            if emotion in {
                "thinking",
                "think",
                "working"
            }:
                self.orb.thinking(True)
                return

            if emotion in {
                "listening",
                "listen"
            }:
                self.orb.listening()
                return

            if emotion in {
                "speaking",
                "speak"
            }:
                self.orb.speaking()
                return

            if emotion in {
                "warning",
                "alert",
                "danger"
            }:
                self.orb.warning()
                return

            if emotion in {
                "happy",
                "excited",
                "joy"
            }:
                self.orb.set_state("happy")
                return

            if emotion in {
                "sad",
                "down"
            }:
                self.orb.set_state("sad")
                return

            if emotion in {
                "angry",
                "mad"
            }:
                self.orb.set_state("angry")
                return

            if emotion in {
                "confused",
                "uncertain"
            }:
                self.orb.set_state("confused")
                return

            self.orb.idle()

        except Exception as error:

            print(
                f"[ORB EMOTION ERROR] {error}"
            )

    # ======================================================
    # TOOL
    # ======================================================

    def execute_tool(
        self,
        tool_name,
        arguments=None
    ):

        if arguments is None:
            arguments = {}

        print()
        print(
            f"[TOOL REQUEST] {tool_name}"
        )
        print(
            f"[TOOL ARGUMENTS] {arguments}"
        )

        return {
            "success": False,
            "tool": tool_name,
            "error": (
                "Command Router chưa được kết nối."
            )
        }

    # ======================================================
    # PROCESS INPUT
    # ======================================================

    def process_input(self, text):

        if not text:
            return

        text = str(text).strip()

        if not text:
            return

        print()
        print(f"USER: {text}")

        if self.orb:

            try:
                self.orb.thinking(True)
            except Exception:
                pass

        try:

            if hasattr(
                self.brain,
                "think_async"
            ):

                self.brain.think_async(text)

            else:

                threading.Thread(
                    target=self.brain.think,
                    args=(text,),
                    daemon=True
                ).start()

        except Exception as error:

            print(
                f"[BRAIN ERROR] {error}"
            )

            if self.orb:

                try:
                    self.orb.warning()
                except Exception:
                    pass

    # ======================================================
    # CONSOLE
    # ======================================================

    def console_loop(self):

        print()
        print("MAVIS đang hoạt động.")
        print("Gõ /exit để thoát.")
        print()

        while self.running:

            try:
                text = input("Bạn: ")

            except (
                EOFError,
                KeyboardInterrupt
            ):
                break

            if not text:
                continue

            command = text.strip().lower()

            if command in {
                "/exit",
                "/quit",
                "/q"
            }:
                self.running = False
                break

            self.process_input(text)

    # ======================================================
    # START
    # ======================================================

    def start(self):

        if self.running:
            return

        self.running = True

        print()
        print("=" * 50)
        print("MAVIS IS ONLINE")
        print("=" * 50)
        print()

        if self.presence:

            try:
                self.presence.startup(
                    asynchronous=True
                )

            except Exception as error:

                print(
                    f"[PRESENCE START ERROR] {error}"
                )

        self.console_thread = threading.Thread(
            target=self.console_loop,
            daemon=True
        )

        self.console_thread.start()

    # ======================================================
    # RUN
    # ======================================================

    def run(self):

        self.start()

        if self.orb:

            try:
                self.orb.run()

            except KeyboardInterrupt:
                pass

            except Exception as error:

                print(
                    f"[ORB ERROR] {error}"
                )

        else:

            try:

                while self.running:
                    time.sleep(0.2)

            except KeyboardInterrupt:
                pass

        self.stop()

    # ======================================================
    # STOP
    # ======================================================

    def stop(self):

        if not self.running and not any([
            self.presence,
            self.brain,
            self.orb
        ]):
            return

        print()
        print("Stopping MAVIS...")

        self.running = False

        if self.presence:

            try:
                self.presence.stop()
            except Exception as error:
                print(
                    f"[PRESENCE STOP ERROR] {error}"
                )

        if self.brain:

            try:

                if hasattr(
                    self.brain,
                    "stop"
                ):
                    self.brain.stop()

            except Exception as error:

                print(
                    f"[BRAIN STOP ERROR] {error}"
                )

        if self.orb:

            try:
                self.orb.close()
            except Exception as error:
                print(
                    f"[ORB STOP ERROR] {error}"
                )

        print("MAVIS OFFLINE.")


# ==========================================================
# ENTRY POINT
# ==========================================================

def main():

    mavis = None

    try:

        mavis = MAVIS()
        mavis.run()

    except KeyboardInterrupt:

        print("\nMAVIS stopped.")

        if mavis:
            mavis.stop()

    except Exception as error:

        print()
        print("=" * 50)
        print("MAVIS STARTUP ERROR")
        print("=" * 50)
        print(error)
        print("=" * 50)

        if mavis:
            mavis.stop()

        sys.exit(1)


if __name__ == "__main__":
    main()
