from telegram import Update
from telegram.ext import ContextTypes

from llm_service import LLMService

class CommandHandlers:
    """Handles bot commands"""
    
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start command"""
        print(f"Start command received from user {update.effective_user.id}")
        await update.message.reply_text(
            "🎤 **Voice AI Assistant**\n\n"
            "**Private:** Send voice/audio for transcription\n"
            "**Groups:** Use /transcribe (reply to voice/audio)\n\n"
            "**Setup Commands:**\n"
            "/model <model> - Set LLM model\n"
            "/setkey <key> - Set your API key\n"
            "/setgroupkey <key> - Set group API key\n\n"
            "**Must set both model and API key before use!**\n\n"
            "Supports Persian and English",
            parse_mode="Markdown"
        )
    
    async def cmd_model(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Change LLM model"""
        print(f"Model command received from user {update.effective_user.id}")
        print(f"Args: {context.args}")
        
        chat_id = update.message.chat_id
        
        if not context.args:
            current_model = self.llm_service.get_model(chat_id)
            await update.message.reply_text(
                f"**Current LLM Model:**\n`{current_model or 'None set'}`\n\n"
                "**Usage:** `/model <model_name>`\n\n",
                parse_mode="Markdown"
            )
            return
        
        new_model = " ".join(context.args)
        old_model, _ = self.llm_service.set_model(new_model, chat_id)
        
        print(f"Model changed from {old_model} to {new_model} for chat {chat_id}")
        
        chat_type = "group" if update.message.chat.type in ['group', 'supergroup'] else "private chat"
        
        await update.message.reply_text(
            f"✅ **LLM Model Changed for {chat_type}**\n\n"
            f"**From:** `{old_model or 'None'}`\n"
            f"**To:** `{new_model}`\n\n"
            f"New model will be used for all users in this {chat_type}.",
            parse_mode="Markdown"
        )
    
    async def cmd_setkey(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Set personal OpenRouter API key"""
        user_id = update.effective_user.id
        
        if not context.args:
            await update.message.reply_text(
                "**Usage:** `/setkey <your_openrouter_api_key>`\n\n"
                "This sets your personal API key for LLM usage.",
                parse_mode="Markdown"
            )
            return
        
        api_key = " ".join(context.args)
        self.llm_service.db.set_user_key(user_id, api_key)
        
        # Delete the command message to hide API key
        try:
            await update.message.delete()
        except:
            pass
        
        # Send private confirmation
        await context.bot.send_message(
            chat_id=user_id,
            text="✅ **Personal API Key Set**\n\n"
                 "Your personal OpenRouter API key has been saved.",
            parse_mode="Markdown"
        )
    
    async def cmd_setgroupkey(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Set group OpenRouter API key"""
        chat_id = update.message.chat_id
        
        if update.message.chat.type not in ['group', 'supergroup']:
            await update.message.reply_text("❌ This command only works in groups.")
            return
        
        if not context.args:
            await update.message.reply_text(
                "**Usage:** `/setgroupkey <openrouter_api_key>`\n\n"
                "This sets the API key for all group members.",
                parse_mode="Markdown"
            )
            return
        
        api_key = " ".join(context.args)
        self.llm_service.db.set_group_key(chat_id, api_key)
        
        # Delete the command message to hide API key
        try:
            await update.message.delete()
        except:
            pass
        
        # Send confirmation in group (without showing key)
        await context.bot.send_message(
            chat_id=chat_id,
            text="✅ **Group API Key Set**\n\n"
                 "Group OpenRouter API key has been saved for all members.",
            parse_mode="Markdown"
        )