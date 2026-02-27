import edge_tts
import asyncio
import os
from file_manager import FileManager

class TTSService:
    """Text-to-Speech service using EdgeTTS"""
    
    def __init__(self):
        self.voices = {
            'en': 'en-US-AriaNeural',  # English voice
            'fa': 'fa-IR-DilaraNeural',  # Persian voice
            'ar': 'ar-SA-ZariyahNeural'  # Arabic voice (fallback)
        }
    
    def detect_language(self, text: str) -> str:
        """Simple language detection based on character patterns"""
        # Count Persian/Arabic characters
        persian_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
        total_chars = len([c for c in text if c.isalpha()])
        
        if total_chars == 0:
            return 'en'  # Default to English
        
        # If more than 30% Persian/Arabic characters, assume Persian
        if persian_chars / total_chars > 0.3:
            return 'fa'
        else:
            return 'en'
    
    async def text_to_speech(self, text: str, user_id: int, language: str = None) -> str:
        """Convert text to speech and return file path"""
        if not language:
            language = self.detect_language(text)
        
        voice = self.voices.get(language, self.voices['en'])
        
        # Create output file path
        output_path = FileManager.get_temp_path(user_id, 'mp3')
        
        # Generate TTS
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_path)
        
        return output_path