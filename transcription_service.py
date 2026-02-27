import os
from pathlib import Path
import speech_recognition as sr
from pydub import AudioSegment
from config import Config

class AudioTranscriptionService:
    """Handles audio transcription using Google Speech Recognition with full format support"""
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
    
    async def transcribe_audio(self, audio_path: str, language: str = None) -> str:
        """Transcribe audio with chunking for long files and specific language"""
        wav_path = None
        try:
            # Convert to WAV format
            audio = AudioSegment.from_file(audio_path)
            wav_path = audio_path.replace(audio_path.split('.')[-1], "wav")
            audio.export(wav_path, format="wav")
            
            # Check audio duration
            duration_seconds = len(audio) / 1000
            
            if duration_seconds > Config.MAX_AUDIO_DURATION_SECONDS:
                minutes = int(duration_seconds // 60)
                return f"⚠️ Audio too long ({minutes} min). Please use files under 10 minutes."
            
            if duration_seconds <= Config.CHUNK_DURATION_SECONDS:
                # Short audio - process normally
                result = await self._transcribe_chunk(wav_path, language)
            else:
                # Long audio - split into chunks
                result = await self._transcribe_long_audio(audio, wav_path, language)
            
            return result
            
        except Exception as e:
            return f"Transcription error: {str(e)}"
        finally:
            # Always cleanup main wav file
            if wav_path and os.path.exists(wav_path):
                os.remove(wav_path)
    
    async def _transcribe_long_audio(self, audio: AudioSegment, wav_path: str, language: str = None) -> str:
        """Handle long audio by splitting into chunks"""
        chunk_duration = Config.CHUNK_DURATION_SECONDS * 1000  # Convert to milliseconds
        chunks = []
        chunk_files = []
        
        for i in range(0, len(audio), chunk_duration):
            chunk = audio[i:i + chunk_duration]
            chunk_path = f"{wav_path}_chunk_{i//chunk_duration}.wav"
            chunk_files.append(chunk_path)
            chunk.export(chunk_path, format="wav")
            
            chunk_text = await self._transcribe_chunk(chunk_path, language)
            if chunk_text and "error" not in chunk_text.lower():
                chunks.append(chunk_text)
        
        # Cleanup all chunk files
        for chunk_file in chunk_files:
            if os.path.exists(chunk_file):
                os.remove(chunk_file)
        
        return " ".join(chunks) if chunks else "Could not transcribe long audio"
    
    async def _transcribe_chunk(self, wav_path: str, language: str = None) -> str:
        """Transcribe a single audio chunk with specific language"""
        try:
            with sr.AudioFile(wav_path) as source:
                audio_data = self.recognizer.record(source)
                
                if language:
                    # Use specific language
                    try:
                        text = self.recognizer.recognize_google(audio_data, language=language)
                        return text
                    except sr.UnknownValueError:
                        return "Could not understand audio in selected language"
                else:
                    # Try auto-detection first, then specific languages
                    try:
                        text = self.recognizer.recognize_google(audio_data)
                        return text
                    except sr.UnknownValueError:
                        # If auto-detection fails, try specific languages
                        for lang in Config.SUPPORTED_LANGUAGES:
                            try:
                                text = self.recognizer.recognize_google(audio_data, language=lang)
                                return text
                            except sr.UnknownValueError:
                                continue
                    
                    return "Could not understand audio"
            
        except sr.RequestError as e:
            return f"Speech recognition error: {str(e)}"
        except Exception as e:
            return f"Chunk transcription error: {str(e)}"