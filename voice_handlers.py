from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from transcription_service import AudioTranscriptionService
from file_manager import FileManager

class VoiceHandlers:
    """Handles voice and audio message processing"""
    
    def __init__(self, transcription_service: AudioTranscriptionService):
        self.transcription_service = transcription_service
    
    async def handle_voice(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle voice messages - only in private chats"""
        try:
            if update.message.chat.type in ['group', 'supergroup']:
                return
            
            user_id = update.effective_user.id
            
            # Store voice file info for later processing
            voice_file = await context.bot.get_file(update.message.voice.file_id)
            context.user_data['pending_voice_file'] = voice_file
            context.user_data['pending_file_type'] = 'ogg'
            
            # Ask for language selection
            keyboard = [
                [InlineKeyboardButton("🇺🇸 English", callback_data=f"lang_en_{user_id}")],
                [InlineKeyboardButton("🇮🇷 Persian", callback_data=f"lang_fa_{user_id}")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            lang_msg = await update.message.reply_text(
                "🌍 **Select Language:**",
                reply_markup=reply_markup
            )
            context.user_data['lang_message_id'] = lang_msg.message_id
                
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_audio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle audio files - only in private chats"""
        try:
            if update.message.chat.type in ['group', 'supergroup']:
                return
            
            user_id = update.effective_user.id
            
            # Store audio file info for later processing
            audio_file = await context.bot.get_file(update.message.audio.file_id)
            context.user_data['pending_voice_file'] = audio_file
            context.user_data['pending_file_type'] = 'mp3'
            
            # Ask for language selection
            keyboard = [
                [InlineKeyboardButton("🇺🇸 English", callback_data=f"lang_en_{user_id}")],
                [InlineKeyboardButton("🇮🇷 Persian", callback_data=f"lang_fa_{user_id}")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            lang_msg = await update.message.reply_text(
                "🌍 **Select Language:**",
                reply_markup=reply_markup
            )
            context.user_data['lang_message_id'] = lang_msg.message_id
                
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_transcribe_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Transcribe command - reply to voice/audio messages in groups"""
        try:
            print(f"Transcribe command received from user {update.effective_user.id}")
            
            if not update.message.reply_to_message:
                await update.message.reply_text("Reply to a voice or audio message with /transcribe")
                return
            
            replied_msg = update.message.reply_to_message
            
            if not (replied_msg.voice or replied_msg.audio):
                await update.message.reply_text("Please reply to a voice or audio message")
                return
            
            user_id = update.effective_user.id
            
            # Store file info for later processing
            if replied_msg.voice:
                file_obj = await context.bot.get_file(replied_msg.voice.file_id)
                context.user_data['pending_voice_file'] = file_obj
                context.user_data['pending_file_type'] = 'ogg'
            else:
                file_obj = await context.bot.get_file(replied_msg.audio.file_id)
                context.user_data['pending_voice_file'] = file_obj
                context.user_data['pending_file_type'] = 'mp3'
            
            # Ask for language selection
            keyboard = [
                [InlineKeyboardButton("🇺🇸 English", callback_data=f"lang_en_{user_id}")],
                [InlineKeyboardButton("🇮🇷 Persian", callback_data=f"lang_fa_{user_id}")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            lang_msg = await context.bot.send_message(
                chat_id=update.message.chat_id,
                text="🌍 **Select Language:**",
                reply_markup=reply_markup
            )
            context.user_data['lang_message_id'] = lang_msg.message_id
                
        except Exception as e:
            print(f"Error in transcribe command: {str(e)}")
            try:
                await context.bot.send_message(
                    chat_id=update.message.chat_id,
                    text=f"❌ Transcribe error: {str(e)}"
                )
            except Exception as e2:
                print(f"Failed to send error message: {str(e2)}")
    
    async def _process_audio(self, update: Update, context: ContextTypes.DEFAULT_TYPE, file_path: str, user_id: int, language: str):
        """Common audio processing logic with language selection"""
        # Show transcribing message
        processing_msg = await update.message.reply_text("🎤 Transcribing...")
        
        # Transcribe with selected language
        transcript = await self.transcription_service.transcribe_audio(file_path, language)
        
        # Delete processing message
        try:
            await processing_msg.delete()
        except:
            pass
        
        # Send transcription with buttons
        keyboard = [
            [InlineKeyboardButton("🔧 Refine", callback_data=f"refine_{user_id}")],
            [InlineKeyboardButton("🔍 Analysis", callback_data=f"analysis_{user_id}")],
            [InlineKeyboardButton("🌍 Translate", callback_data=f"translate_{user_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Check if transcript is too long for Telegram message
        if len(transcript) > 4096:
            # Send as .txt file
            import io
            txt_file = io.BytesIO(transcript.encode('utf-8'))
            txt_file.name = f"transcript_{user_id}.txt"
            
            transcription_msg = await update.message.reply_document(
                document=txt_file,
                caption="📄 Transcription (long)",
                reply_markup=reply_markup
            )
        else:
            # Send as regular message
            transcription_msg = await update.message.reply_text(
                f"Transcription:\n\n{transcript}",
                reply_markup=reply_markup
            )
        
        # Store transcript for refinement
        context.user_data['last_transcript'] = transcript
        
        # Clear old message IDs for fresh start
        context.user_data.pop('refine_message_id', None)
        context.user_data.pop('analysis_message_id', None)
        context.user_data.pop('translate_message_id', None)
        
        # Cleanup
        wav_path = FileManager.get_wav_path(file_path)
        FileManager.cleanup_files(file_path, wav_path)
    
    async def _process_audio_from_callback(self, query, context: ContextTypes.DEFAULT_TYPE, file_path: str, user_id: int, language: str):
        """Process audio from callback query (language selection)"""
        chat_id = query.message.chat_id
        is_group = query.message.chat.type in ['group', 'supergroup']
        
        try:
            # Show transcribing message
            processing_msg = await context.bot.send_message(
                chat_id=chat_id,
                text="🎤 Transcribing..."
            )
        except Exception as e:
            print(f"Error sending processing message: {e}")
            return
        
        # Transcribe with selected language
        transcript = await self.transcription_service.transcribe_audio(file_path, language)
        
        # Delete processing message
        try:
            await processing_msg.delete()
        except:
            pass
        
        # Check if transcript is too long for Telegram message
        if len(transcript) > 4096:
            # Send as .txt file
            import io
            txt_file = io.BytesIO(transcript.encode('utf-8'))
            txt_file.name = f"transcript_{user_id}.txt"
            
            transcription_msg = await context.bot.send_document(
                chat_id=chat_id,
                document=txt_file,
                caption="📄 Transcription (long)"
            )
        else:
            # Send as regular message
            transcription_msg = await context.bot.send_message(
                chat_id=chat_id,
                text=f"Transcription:\n\n{transcript}"
            )
        
        # Store transcript - use chat_data for groups, user_data for private
        storage = context.chat_data if is_group else context.user_data
        transcript_key = f"transcript_{transcription_msg.message_id}"
        storage[transcript_key] = transcript
        storage['last_transcript'] = transcript
        
        # Add buttons (no placeholders needed)
        keyboard = [
            [InlineKeyboardButton("🔧 Refine", callback_data=f"refine_{user_id}_{transcription_msg.message_id}")],
            [InlineKeyboardButton("🔍 Analysis", callback_data=f"analysis_{user_id}_{transcription_msg.message_id}")],
            [InlineKeyboardButton("🌍 Translate", callback_data=f"translate_{user_id}_{transcription_msg.message_id}")],
            [InlineKeyboardButton("📄 Summarize", callback_data=f"summarize_{user_id}_{transcription_msg.message_id}")],
            [InlineKeyboardButton("🔊 TTS", callback_data=f"tts_{user_id}_{transcription_msg.message_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await transcription_msg.edit_reply_markup(reply_markup=reply_markup)
        
        # Cleanup old transcripts (keep only last 50)
        transcript_keys = [k for k in storage.keys() if k.startswith('transcript_')]
        if len(transcript_keys) > 50:
            transcript_keys.sort(key=lambda x: int(x.split('_')[1]))
            for old_key in transcript_keys[:-50]:
                storage.pop(old_key, None)
        
        # Cleanup
        wav_path = FileManager.get_wav_path(file_path)
        FileManager.cleanup_files(file_path, wav_path)
