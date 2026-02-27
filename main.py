import os
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple, Type

from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters

from callback_handlers import CallbackHandlers
from command_handlers import CommandHandlers
from config import Config
from llm_service import LLMService
from message_handlers import MessageHandlers
from transcription_service import AudioTranscriptionService
from voice_handlers import VoiceHandlers


def _load_fastmcp_class() -> Tuple[Type, str]:
    """Resolve a FastMCP class from available providers."""
    try:
        from fastmcp import FastMCP

        return FastMCP, "fastmcp"
    except Exception:
        pass

    try:
        from mcp.server.fastmcp import FastMCP

        return FastMCP, "mcp.server.fastmcp"
    except Exception as exc:
        raise RuntimeError(
            "FastMCP is not installed. Install `fastmcp` (preferred) or `mcp`."
        ) from exc


class VoiceTranscriptionBot:
    """Main bot class orchestrating all handlers and services."""

    def __init__(self):
        self.transcription_service = AudioTranscriptionService()
        self.llm_service = LLMService()
        self.voice_handlers = VoiceHandlers(self.transcription_service)
        self.command_handlers = CommandHandlers(self.llm_service)
        self.callback_handlers = CallbackHandlers(self.llm_service, self.voice_handlers)
        self.message_handlers = MessageHandlers()

    def setup_handlers(self, application: Application) -> None:
        """Setup all bot handlers."""
        application.add_handler(CommandHandler("start", self.command_handlers.cmd_start))
        application.add_handler(CommandHandler("model", self.command_handlers.cmd_model))
        application.add_handler(CommandHandler("setkey", self.command_handlers.cmd_setkey))
        application.add_handler(CommandHandler("setgroupkey", self.command_handlers.cmd_setgroupkey))
        application.add_handler(CommandHandler("transcribe", self.voice_handlers.handle_transcribe_command))

        application.add_handler(
            CallbackQueryHandler(self.callback_handlers.handle_refine_button, pattern="^refine_")
        )
        application.add_handler(
            CallbackQueryHandler(self.callback_handlers.handle_analysis_button, pattern="^analysis_")
        )
        application.add_handler(
            CallbackQueryHandler(self.callback_handlers.handle_translate_button, pattern="^translate_")
        )
        application.add_handler(
            CallbackQueryHandler(self.callback_handlers.handle_summarize_button, pattern="^summarize_")
        )
        application.add_handler(
            CallbackQueryHandler(self.callback_handlers.handle_tts_button, pattern="^tts_")
        )
        application.add_handler(
            CallbackQueryHandler(self.callback_handlers.handle_language_selection, pattern="^lang_")
        )

        application.add_handler(MessageHandler(filters.VOICE, self.voice_handlers.handle_voice))
        application.add_handler(MessageHandler(filters.AUDIO, self.voice_handlers.handle_audio))
        application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.message_handlers.handle_text_message)
        )


def _build_application() -> Application:
    bot = VoiceTranscriptionBot()
    application = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()
    bot.setup_handlers(application)
    return application


def run_bot_only() -> None:
    """Run plain Telegram polling mode (without MCP server)."""
    application = _build_application()
    print("Bot mode starting")
    print("Commands registered: /start, /model, /transcribe")
    print(f"Temp directory: {Config.TEMP_DIR}")
    print(f"Default LLM model: {Config.DEFAULT_LLM_MODEL}")
    application.run_polling()


class BotRuntime:
    """Thread-safe bot lifecycle manager for MCP mode."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._application: Optional[Application] = None
        self._started_at: Optional[datetime] = None
        self._last_error: Optional[str] = None
        self._restart_count = 0

    def _run_bot_loop(self) -> None:
        try:
            application = _build_application()
            with self._lock:
                self._application = application
                self._started_at = datetime.now(timezone.utc)
                self._last_error = None
            # Non-main thread: disable signal registration in PTB.
            application.run_polling(stop_signals=None)
        except Exception as exc:
            with self._lock:
                self._last_error = str(exc)
        finally:
            with self._lock:
                self._application = None

    def start(self) -> bool:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return False
            self._thread = threading.Thread(
                target=self._run_bot_loop,
                name="telegram-bot-loop",
                daemon=True,
            )
            self._thread.start()
            return True

    def restart(self) -> Dict[str, Any]:
        with self._lock:
            app = self._application
            thread = self._thread

        if app is not None:
            try:
                app.stop_running()
            except Exception:
                pass

        if thread and thread.is_alive():
            thread.join(timeout=20)

        with self._lock:
            self._restart_count += 1

        started = self.start()
        status = self.status()
        status["restart_requested"] = True
        status["restart_started"] = started
        return status

    def status(self) -> Dict[str, Any]:
        with self._lock:
            running = bool(self._thread and self._thread.is_alive())
            return {
                "running": running,
                "started_at": self._started_at.isoformat() if self._started_at else None,
                "last_error": self._last_error,
                "restart_count": self._restart_count,
            }


def run_mcp_mode() -> None:
    """Run Telegram bot as a background worker + foreground MCP server."""
    FastMCP, provider_name = _load_fastmcp_class()
    runtime = BotRuntime()
    runtime.start()

    mcp = FastMCP("tts-telegram-bot")

    @mcp.tool
    def health() -> Dict[str, Any]:
        """Return bot runtime health."""
        return {
            "ok": True,
            "mode": "mcp",
            "mcp_provider": provider_name,
            **runtime.status(),
        }

    @mcp.tool
    def bot_status() -> Dict[str, Any]:
        """Return bot status fields."""
        return runtime.status()

    @mcp.tool
    def restart_bot() -> Dict[str, Any]:
        """Restart bot polling loop and return new status."""
        return runtime.restart()

    transport = os.getenv("MCP_TRANSPORT", "stdio").strip().lower()
    print("MCP mode starting")
    print(f"MCP provider: {provider_name}")
    print(f"MCP transport: {transport}")
    print("Bot worker launched in background thread")

    if hasattr(mcp, "run"):
        try:
            mcp.run(transport=transport)
            return
        except TypeError:
            # Some FastMCP builds expose run() without transport argument.
            mcp.run()
            return

    raise RuntimeError("FastMCP object has no run() method in this environment.")


def main() -> None:
    """Entrypoint. Modes: RUN_MODE=bot or RUN_MODE=mcp (default)."""
    try:
        Config.validate()
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        return

    run_mode = os.getenv("RUN_MODE", "mcp").strip().lower()
    if run_mode == "bot":
        run_bot_only()
        return
    if run_mode == "mcp":
        run_mcp_mode()
        return
    raise ValueError(f"Invalid RUN_MODE '{run_mode}'. Use 'bot' or 'mcp'.")


if __name__ == "__main__":
    main()
