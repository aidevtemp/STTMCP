import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Centralized configuration management"""
    
    # Bot settings
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    
    # File settings
    TEMP_DIR = os.getenv("TEMP_DIR", "/tmp")
    
    # LLM settings
    DEFAULT_LLM_MODEL = os.getenv("DEFAULT_LLM_MODEL", None)  # No default - user must set
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "500"))  # Increased for full refinement
    
    # Audio settings
    CHUNK_DURATION_SECONDS = int(os.getenv("CHUNK_DURATION_SECONDS", "60"))
    MAX_AUDIO_DURATION_SECONDS = int(os.getenv("MAX_AUDIO_DURATION_SECONDS", "600"))  # 10 minutes
    SUPPORTED_LANGUAGES = ["en-US", "fa-IR"]
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")
        if not cls.OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY is required")
        
        # Create temp directory
        os.makedirs(cls.TEMP_DIR, exist_ok=True)