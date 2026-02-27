import os
from config import Config

class FileManager:
    """Handles file operations and cleanup"""
    
    @staticmethod
    def get_temp_path(user_id: int, extension: str) -> str:
        """Generate temp file path"""
        filename = f"temp_audio_{user_id}.{extension}"
        return os.path.join(Config.TEMP_DIR, filename)
    
    @staticmethod
    def cleanup_file(file_path: str):
        """Remove a single file if it exists"""
        if os.path.exists(file_path):
            os.remove(file_path)
    
    @staticmethod
    def cleanup_files(*file_paths: str):
        """Remove multiple files if they exist"""
        for file_path in file_paths:
            FileManager.cleanup_file(file_path)
    
    @staticmethod
    def get_wav_path(original_path: str) -> str:
        """Get corresponding WAV file path"""
        return original_path.replace(original_path.split('.')[-1], "wav")