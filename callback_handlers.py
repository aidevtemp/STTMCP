from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.error import BadRequest
import os

from llm_service import LLMService
from rate_limiter import RateLimiter
from file_manager import FileManager
from tts_service import TTSService

class CallbackHandlers:
    """Handles callback queries (button presses)"""
    
    def __init__(self, llm_service: LLMService, voice_handlers):
        self.llm_service = llm_service
        self.rate_limiter = RateLimiter()
        self.voice_handlers = voice_handlers
        self.tts_service = TTSService()
    
    def _get_storage(self, context, update):
        """Get appropriate storage (chat_data for groups, user_data for private)"""
        is_group = update.callback_query.message.chat.type in ['group', 'supergroup']
        return context.chat_data if is_group else context.user_data
    
    async def handle_refine_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle refine button press"""
        query = update.callback_query
        user_id = update.effective_user.id
        storage = self._get_storage(context, update)
        
        # Extract message ID from callback data
        callback_parts = query.data.split('_')
        if len(callback_parts) >= 3:
            transcription_msg_id = int(callback_parts[2])
            transcript = storage.get(f"transcript_{transcription_msg_id}")
        else:
            transcript = storage.get('last_transcript')
            transcription_msg_id = None
        
        # Check rate limit
        if not self.rate_limiter.can_use_button(user_id, "refine"):
            remaining = self.rate_limiter.get_remaining_time(user_id, "refine")
            time_str = self.rate_limiter.format_remaining_time(remaining)
            await query.answer(f"⏱️ Please wait {time_str} before using Refine again", show_alert=True)
            return
        
        await query.answer()
        
        if not transcript:
            await context.bot.send_message(chat_id=query.message.chat_id, text="No transcript found to refine.")
            return
        
        # Record usage for rate limiting
        self.rate_limiter.record_usage(user_id, "refine")
        
        # Send processing message as reply to transcription
        refining_msg = await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="🔧 Refining...",
            reply_to_message_id=transcription_msg_id if transcription_msg_id else None
        )
        
        try:
            refined = await self.llm_service.refine_text(transcript, query.message.chat_id, user_id)
            
            # Check if result is an error message
            if refined.startswith("❌"):
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=refining_msg.message_id,
                    text=f"🔧 Refine:\n\n{refined}"
                )
                return
            
            # Disable button after successful API call
            current_keyboard = query.message.reply_markup.inline_keyboard
            keyboard = []
            for row in current_keyboard:
                new_row = []
                for button in row:
                    if "refine_" in button.callback_data:
                        new_row.append(InlineKeyboardButton("✅ Refined", callback_data="disabled"))
                    else:
                        new_row.append(button)
                keyboard.append(new_row)
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            try:
                await query.edit_message_reply_markup(reply_markup=reply_markup)
            except:
                pass
            
            # Store refined text for translation use
            if transcription_msg_id:
                storage[f"refined_{transcription_msg_id}"] = refined
            
            # Update message with refined text
            if len(refined) > 4096:
                import io
                txt_file = io.BytesIO(refined.encode('utf-8'))
                txt_file.name = f"refined_{user_id}.txt"
                
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=refining_msg.message_id,
                    text="📄 Refined text (see file below)"
                )
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=txt_file,
                    caption="📄 Refined (long)",
                    reply_to_message_id=transcription_msg_id if transcription_msg_id else None
                )
            else:
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=refining_msg.message_id,
                    text=f"🔧 Refined:\n```\n{refined}\n```",
                    parse_mode="Markdown"
                )
        except Exception as e:
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=refining_msg.message_id,
                text=f"🔧 Refine:\n\n❌ {str(e)}"
            )
        
    async def handle_analysis_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle analysis button press"""
        query = update.callback_query
        user_id = update.effective_user.id
        storage = self._get_storage(context, update)
        
        # Extract message ID from callback data
        callback_parts = query.data.split('_')
        if len(callback_parts) >= 3:
            transcription_msg_id = int(callback_parts[2])
            transcript = storage.get(f"transcript_{transcription_msg_id}")
        else:
            transcript = storage.get('last_transcript')
            transcription_msg_id = None
        
        # Check rate limit
        if not self.rate_limiter.can_use_button(user_id, "analysis"):
            remaining = self.rate_limiter.get_remaining_time(user_id, "analysis")
            time_str = self.rate_limiter.format_remaining_time(remaining)
            await query.answer(f"⏱️ Please wait {time_str} before using Analysis again", show_alert=True)
            return
        
        await query.answer()
        
        if not transcript:
            await context.bot.send_message(chat_id=query.message.chat_id, text="No transcript found to analyze.")
            return
        
        # Record usage for rate limiting
        self.rate_limiter.record_usage(user_id, "analysis")
        
        # Send processing message as reply to transcription
        analyzing_msg = await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="🔍 Analyzing...",
            reply_to_message_id=transcription_msg_id if transcription_msg_id else None
        )
        
        try:
            analysis = await self.llm_service.refine_text_plus(transcript, query.message.chat_id, user_id)
            
            # Check if result is an error message
            if analysis.startswith("❌"):
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=analyzing_msg.message_id,
                    text=f"🔍 Analysis:\n\n{analysis}"
                )
                return
            
            # Disable button after successful API call
            current_keyboard = query.message.reply_markup.inline_keyboard
            keyboard = []
            for row in current_keyboard:
                new_row = []
                for button in row:
                    if "analysis_" in button.callback_data:
                        new_row.append(InlineKeyboardButton("✅ Analyzed", callback_data="disabled"))
                    else:
                        new_row.append(button)
                keyboard.append(new_row)
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            try:
                await query.edit_message_reply_markup(reply_markup=reply_markup)
            except:
                pass
            
            # Update message with analysis
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=analyzing_msg.message_id,
                text=f"🔍 Analysis:\n\n{analysis}"
            )
        except Exception as e:
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=analyzing_msg.message_id,
                text=f"🔍 Analysis:\n\n❌ {str(e)}"
            )
    
    async def handle_translate_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle translate button press"""
        query = update.callback_query
        user_id = update.effective_user.id
        storage = self._get_storage(context, update)
        
        # Extract message ID from callback data
        callback_parts = query.data.split('_')
        if len(callback_parts) >= 3:
            transcription_msg_id = int(callback_parts[2])
            transcript = storage.get(f"transcript_{transcription_msg_id}")
            # Check if refined text exists, use it instead of raw transcript
            refined_text = storage.get(f"refined_{transcription_msg_id}")
            text_to_translate = refined_text if refined_text else transcript
        else:
            transcript = storage.get('last_transcript')
            text_to_translate = transcript
            transcription_msg_id = None
        
        # Check rate limit
        if not self.rate_limiter.can_use_button(user_id, "translate"):
            remaining = self.rate_limiter.get_remaining_time(user_id, "translate")
            time_str = self.rate_limiter.format_remaining_time(remaining)
            await query.answer(f"⏱️ Please wait {time_str} before using Translate again", show_alert=True)
            return
        
        await query.answer()
        
        if not text_to_translate:
            await context.bot.send_message(chat_id=query.message.chat_id, text="No transcript found to translate.")
            return
        
        # Record usage for rate limiting
        self.rate_limiter.record_usage(user_id, "translate")
        
        # Send processing message as reply to transcription
        translating_msg = await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="🌍 Translating...",
            reply_to_message_id=transcription_msg_id if transcription_msg_id else None
        )
        
        try:
            translated = await self.llm_service.translate_text(text_to_translate, query.message.chat_id, user_id)
            
            # Check if result is an error message
            if translated.startswith("❌"):
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=translating_msg.message_id,
                    text=f"🌍 Translate:\n\n{translated}"
                )
                return
            
            # Store translated text for TTS
            if transcription_msg_id:
                storage[f"translated_{transcription_msg_id}"] = translated
            
            # Disable button after successful API call
            current_keyboard = query.message.reply_markup.inline_keyboard
            keyboard = []
            for row in current_keyboard:
                new_row = []
                for button in row:
                    if "translate_" in button.callback_data:
                        new_row.append(InlineKeyboardButton("✅ Translated", callback_data="disabled"))
                    else:
                        new_row.append(button)
                keyboard.append(new_row)
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            try:
                await query.edit_message_reply_markup(reply_markup=reply_markup)
            except:
                pass
            
            # Update message with translated text
            if len(translated) > 4096:
                import io
                txt_file = io.BytesIO(translated.encode('utf-8'))
                txt_file.name = f"translated_{user_id}.txt"
                
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=translating_msg.message_id,
                    text="📄 Translated text (see file below)"
                )
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=txt_file,
                    caption="📄 Translated (long)",
                    reply_to_message_id=transcription_msg_id if transcription_msg_id else None
                )
            else:
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=translating_msg.message_id,
                    text=f"🌍 Translated:\n```\n{translated}\n```",
                    parse_mode="Markdown"
                )
        except Exception as e:
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=translating_msg.message_id,
                text=f"🌍 Translate:\n\n❌ {str(e)}"
            )
    
    async def handle_summarize_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle summarize button press"""
        query = update.callback_query
        user_id = update.effective_user.id
        storage = self._get_storage(context, update)
        
        # Extract message ID from callback data
        callback_parts = query.data.split('_')
        if len(callback_parts) >= 3:
            transcription_msg_id = int(callback_parts[2])
            transcript = storage.get(f"transcript_{transcription_msg_id}")
        else:
            transcript = storage.get('last_transcript')
            transcription_msg_id = None
        
        # Check rate limit
        if not self.rate_limiter.can_use_button(user_id, "summarize"):
            remaining = self.rate_limiter.get_remaining_time(user_id, "summarize")
            time_str = self.rate_limiter.format_remaining_time(remaining)
            await query.answer(f"⏱️ Please wait {time_str} before using Summarize again", show_alert=True)
            return
        
        await query.answer()
        
        if not transcript:
            await context.bot.send_message(chat_id=query.message.chat_id, text="No transcript found to summarize.")
            return
        
        # Record usage for rate limiting
        self.rate_limiter.record_usage(user_id, "summarize")
        
        # Send processing message as reply to transcription
        summarizing_msg = await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="📄 Summarizing...",
            reply_to_message_id=transcription_msg_id if transcription_msg_id else None
        )
        
        try:
            summary = await self.llm_service.summarize_text(transcript, query.message.chat_id, user_id)
            
            # Check if result is an error message
            if summary.startswith("❌"):
                await context.bot.edit_message_text(
                    chat_id=query.message.chat_id,
                    message_id=summarizing_msg.message_id,
                    text=f"📄 Summarize:\n\n{summary}"
                )
                return
            
            # Disable button after successful API call
            current_keyboard = query.message.reply_markup.inline_keyboard
            keyboard = []
            for row in current_keyboard:
                new_row = []
                for button in row:
                    if "summarize_" in button.callback_data:
                        new_row.append(InlineKeyboardButton("✅ Summarized", callback_data="disabled"))
                    else:
                        new_row.append(button)
                keyboard.append(new_row)
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            try:
                await query.edit_message_reply_markup(reply_markup=reply_markup)
            except:
                pass
            
            # Update message with summary
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=summarizing_msg.message_id,
                text=f"📄 Summary:\n\n{summary}"
            )
        except Exception as e:
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=summarizing_msg.message_id,
                text=f"📄 Summarize:\n\n❌ {str(e)}"
            )
    
    async def handle_tts_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle TTS button press"""
        query = update.callback_query
        user_id = update.effective_user.id
        storage = self._get_storage(context, update)
        
        # Extract message ID from callback data
        callback_parts = query.data.split('_')
        if len(callback_parts) >= 3:
            transcription_msg_id = int(callback_parts[2])
            translated_text = storage.get(f"translated_{transcription_msg_id}")
        else:
            translated_text = None
            transcription_msg_id = None
        
        # Check rate limit
        if not self.rate_limiter.can_use_button(user_id, "tts"):
            remaining = self.rate_limiter.get_remaining_time(user_id, "tts")
            time_str = self.rate_limiter.format_remaining_time(remaining)
            await query.answer(f"⏱️ Please wait {time_str} before using TTS again", show_alert=True)
            return
        
        if not translated_text:
            await query.answer("❌ Please translate the text first before using TTS", show_alert=True)
            return
        
        await query.answer()
        
        # Record usage for rate limiting
        self.rate_limiter.record_usage(user_id, "tts")
        
        # Send processing message as reply to transcription
        tts_msg = await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="🔊 Generating speech...",
            reply_to_message_id=transcription_msg_id if transcription_msg_id else None
        )
        
        try:
            # Generate TTS audio
            audio_path = await self.tts_service.text_to_speech(translated_text, user_id)
            
            # Disable button after successful TTS generation
            current_keyboard = query.message.reply_markup.inline_keyboard
            keyboard = []
            for row in current_keyboard:
                new_row = []
                for button in row:
                    if "tts_" in button.callback_data:
                        new_row.append(InlineKeyboardButton("✅ TTS Generated", callback_data="disabled"))
                    else:
                        new_row.append(button)
                keyboard.append(new_row)
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            try:
                await query.edit_message_reply_markup(reply_markup=reply_markup)
            except:
                pass
            
            # Send audio file as reply to transcription
            with open(audio_path, 'rb') as audio_file:
                try:
                    await context.bot.send_voice(
                        chat_id=query.message.chat_id,
                        voice=audio_file,
                        caption="🔊 TTS Audio",
                        reply_to_message_id=transcription_msg_id if transcription_msg_id else None
                    )
                except (BadRequest, Exception) as e:
                    print(f"TTS reply failed: {e}")
                    audio_file.seek(0)
                    await context.bot.send_voice(
                        chat_id=query.message.chat_id,
                        voice=audio_file,
                        caption="🔊 TTS Audio"
                    )
            
            # Update processing message
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=tts_msg.message_id,
                text="🔊 TTS: ✅ Audio generated"
            )
            
            # Cleanup audio file
            try:
                os.remove(audio_path)
            except:
                pass
                
        except Exception as e:
            await context.bot.edit_message_text(
                chat_id=query.message.chat_id,
                message_id=tts_msg.message_id,
                text=f"🔊 TTS:\n\n❌ {str(e)}"
            )
    
    async def handle_language_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle language selection for transcription"""
        query = update.callback_query
        user_id = update.effective_user.id
        
        # Extract language from callback data
        if "lang_en_" in query.data:
            language = "en-US"
            lang_name = "English"
        elif "lang_fa_" in query.data:
            language = "fa-IR"
            lang_name = "Persian"
        else:
            await query.answer("Invalid language selection", show_alert=True)
            return
        
        # CRITICAL: Answer callback IMMEDIATELY to prevent timeout
        await query.answer(f"Selected: {lang_name}")
        
        # Delete the language selection message
        try:
            await query.message.delete()
        except:
            pass
        
        # Get stored file info
        voice_file = context.user_data.get('pending_voice_file')
        file_type = context.user_data.get('pending_file_type')
        
        if not voice_file or not file_type:
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text="❌ File information not found. Please try again."
            )
            return
        
        # Download file
        file_path = FileManager.get_temp_path(user_id, file_type)
        await voice_file.download_to_drive(file_path)
        
        # Clean up stored data immediately
        context.user_data.pop('pending_voice_file', None)
        context.user_data.pop('pending_file_type', None)
        context.user_data.pop('lang_message_id', None)
        
        # Process audio in background (non-blocking)
        import asyncio
        asyncio.create_task(
            self.voice_handlers._process_audio_from_callback(query, context, file_path, user_id, language)
        )
