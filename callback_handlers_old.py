from telegram import Update
from telegram.ext import ContextTypes

from llm_service import LLMService

class CallbackHandlers:
    """Handles callback queries (button presses)"""
    
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
    
    async def handle_refine_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle refine button press"""
        query = update.callback_query
        await query.answer()
        
        transcript = context.user_data.get('last_transcript')
        if not transcript:
            await query.message.reply_text("No transcript found to refine.")
            return
        
        # Send "Refining..." as a new message
        refining_msg = await query.message.reply_text("🔧 Refining...")
        
        refined = await self.llm_service.refine_text(transcript)
        
        # Edit the refining message to show refined text
        await refining_msg.edit_text(
            f"Refined:\n```\n{refined}\n```",
            parse_mode="Markdown"
        )
        
        # Remove the refine buttons from original message
        await query.edit_message_reply_markup(reply_markup=None)
        
    async def handle_refine_plus_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle refine+ button press"""
        query = update.callback_query
        await query.answer()
        
        transcript = context.user_data.get('last_transcript')
        if not transcript:
            await query.message.reply_text("No transcript found to refine.")
            return
        
        # Send "Refining..." as a new message
        refining_msg = await query.message.reply_text("✨ Refining with analysis...")
        
        refined = await self.llm_service.refine_text_plus(transcript)
        
        # Edit the refining message to show refined text
        await refining_msg.edit_text(
            f"Refined+:\n```\n{refined}\n```",
            parse_mode="Markdown"
        )
        
        # Remove the refine buttons from original message
        await query.edit_message_reply_markup(reply_markup=None)