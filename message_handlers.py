from telegram import Update
from telegram.ext import ContextTypes

class MessageHandlers:
    """Handles regular text messages for translation corrections"""
    
    def __init__(self):
        pass
    
    async def handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages - check if it's a reply to translation for correction"""
        if not update.message:
            return  # No message (edited message or channel post)
        
        if not update.message.reply_to_message:
            return  # Not a reply, ignore
        
        user_id = update.effective_user.id
        replied_msg_id = update.message.reply_to_message.message_id
        correction_text = update.message.text
        
        # Check if this is a reply to a translation placeholder
        for key, placeholder_id in context.user_data.items():
            if key.startswith("translate_placeholder_") and int(placeholder_id) == replied_msg_id:
                # Extract message ID from key
                message_id = key.split("_")[-1]
                
                # Update stored translation
                context.user_data[f"translated_{message_id}"] = correction_text
                
                # Update the placeholder message to show corrected translation
                try:
                    await context.bot.edit_message_text(
                        chat_id=update.message.chat_id,
                        message_id=replied_msg_id,
                        text=f"🌍 Translated:\n```\n{correction_text}\n```\n\n✅ Corrected by user",
                        parse_mode="Markdown"
                    )
                    
                    # Send confirmation
                    await update.message.reply_text("✅ Translation updated! TTS will use the corrected version.")
                    
                    # Delete user's correction message to keep chat clean
                    try:
                        await update.message.delete()
                    except:
                        pass
                        
                except Exception as e:
                    await update.message.reply_text(f"❌ Error updating translation: {str(e)}")
                
                break
