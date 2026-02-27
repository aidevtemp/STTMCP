# Voice Transcription Telegram Bot (MCP-ready)

Telegram bot for voice/audio transcription and optional LLM post-processing.

## Features

- Voice and audio transcription
- LLM-based refine/analysis/translate/summarize actions
- Per-user model/key settings
- MCP host mode support (bot + MCP server in one process)

## Setup

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Configure env:
   - Copy `.env.example` to `.env`
   - Set `TELEGRAM_BOT_TOKEN`
   - Set `OPENROUTER_API_KEY`

## Run Modes

- MCP mode (default):
  - `RUN_MODE=mcp`
  - Starts Telegram bot in a background worker and serves MCP in foreground.
- Bot-only mode:
  - `RUN_MODE=bot`
  - Runs normal Telegram polling only.

Optional MCP env:

- `MCP_TRANSPORT=stdio` (default)

## Run

- `python main.py`

## MCP Tools Exposed by `main.py`

- `health` - Runtime health summary
- `bot_status` - Bot thread status
- `restart_bot` - Restart bot polling loop

## Commands

- `/start`
- `/model`
- `/setkey`
- `/setgroupkey`
- `/transcribe`

## Environment Variables

- `TELEGRAM_BOT_TOKEN`
- `OPENROUTER_API_KEY`
- `RUN_MODE` (`mcp` or `bot`)
- `MCP_TRANSPORT` (for MCP mode)
- `TEMP_DIR` (optional)
- `DEFAULT_LLM_MODEL` (optional)
