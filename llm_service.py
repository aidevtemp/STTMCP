from openai import OpenAI
from config import Config
from database import Database

class LLMService:
    """Handles LLM operations for text refinement"""
    
    def __init__(self):
        self.db = Database()
    
    def get_api_key(self, user_id: int, chat_id: int) -> str:
        """Get API key with priority: user key > group key > none"""
        # Try user's personal key first
        user_key = self.db.get_user_key(user_id)
        if user_key:
            return user_key
        
        # Try group key if in group
        if chat_id < 0:  # Negative chat_id means group
            group_key = self.db.get_group_key(chat_id)
            if group_key:
                return group_key
        
        return None
    
    def set_model(self, model: str, chat_id: int):
        """Change the LLM model for a specific chat"""
        old_model = self.db.get_model(chat_id)
        self.db.set_model(chat_id, model)
        return old_model or "None", model
    
    def get_model(self, chat_id: int) -> str:
        """Get current LLM model for a specific chat"""
        return self.db.get_model(chat_id)
    
    async def refine_text(self, text: str, chat_id: int, user_id: int) -> str:
        """Refine transcribed text with LLM - basic cleaning only"""
        model = self.get_model(chat_id)
        if not model:
            return "❌ No LLM model set. Use /model <model> command first."
        
        api_key = self.get_api_key(user_id, chat_id)
        if not api_key:
            return "❌ No API key set. Use /setkey <key> or /setgroupkey <key> first."
        
        try:
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key
            )
            
            system_prompt = "You are a text refinement assistant. Clean and punctuate transcribed text while preserving the original language and meaning. Fix grammar, add proper punctuation, and make it readable. Only return the cleaned text, nothing else."
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Clean this transcribed text: {text}"}
                ],
                max_tokens=4000
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"❌ Refinement error: {str(e)}"
    
    async def refine_text_plus(self, text: str, chat_id: int, user_id: int) -> str:
        """Analyze text for emotion, keywords and named entities in original language"""
        model = self.get_model(chat_id)
        if not model:
            return "❌ No LLM model set. Use /model <model> command first."
        
        api_key = self.get_api_key(user_id, chat_id)
        if not api_key:
            return "❌ No API key set. Use /setkey <key> or /setgroupkey <key> first."
        
        try:
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key
            )
            
            system_prompt = """You are a text analysis assistant. You MUST analyze text and respond in the EXACT SAME LANGUAGE as the input.

CRITICAL RULES:
- If input is Persian/Farsi, ALL responses MUST be in Persian/Farsi
- If input is English, ALL responses MUST be in English  
- NEVER translate keywords or emotions
- Extract keywords FROM the original text, don't translate them
- Keep the same script (Persian script for Persian, Latin script for English)
- Emotion must be an ACTUAL FEELING/MOOD, not a topic or word from text

ALWAYS respond in this exact format:

Emotion: [actual emotion/feeling like happy, sad, angry, neutral - in same language as input]

Keywords: [5 most important words DIRECTLY FROM the text, same language as input]

Named Entities: [people, places, organizations, dates mentioned in the text, same language as input]

Examples:
Input: "سلام من امروز خوشحال هستم" → Output:
Emotion: خوشحالی
Keywords: سلام، امروز، خوشحال، هستم
Named Entities: هیچ

Input: "I think we need a meeting about techniques" → Output:
Emotion: خنثی (بی‌طرف)
Keywords: think, meeting, techniques, need
Named Entities: none

Remember: Emotion = feeling/mood, Keywords = important words from text, NEVER translate!"""
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Analyze this text: {text}"}
                ],
                max_tokens=4000
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"❌ Analysis error: {str(e)}"
    
    async def translate_text(self, text: str, chat_id: int, user_id: int) -> str:
        """Translate text between Persian and English"""
        model = self.get_model(chat_id)
        if not model:
            return "❌ No LLM model set. Use /model <model> command first."
        
        api_key = self.get_api_key(user_id, chat_id)
        if not api_key:
            return "❌ No API key set. Use /setkey <key> or /setgroupkey <key> first."
        
        try:
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key
            )
            
            system_prompt = """You are a translation assistant. Detect the language and translate accordingly:

- If text is in Persian/Farsi, translate to English
- If text is in English, translate to Persian/Farsi

Examples:
Input: "سلام چطوری؟" → Output: "Hello, how are you?"
Input: "Hello, how are you?" → Output: "سلام چطوری؟"
Input: "This is a test" → Output: "این یک تست است"

Only return the translation, nothing else."""
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text}
                ],
                max_tokens=4000
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"❌ Translation error: {str(e)}"
    
    async def summarize_text(self, text: str, chat_id: int, user_id: int) -> str:
        """Summarize text in the same language as input"""
        model = self.get_model(chat_id)
        if not model:
            return "❌ No LLM model set. Use /model <model> command first."
        
        api_key = self.get_api_key(user_id, chat_id)
        if not api_key:
            return "❌ No API key set. Use /setkey <key> or /setgroupkey <key> first."
        
        try:
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key
            )
            
            system_prompt = """You are a text summarization assistant. YOU MUST NEVER CHANGE THE LANGUAGE OF THE INPUT TEXT.

ABSOLUTE LANGUAGE RULES - FAILURE TO FOLLOW IS AN ERROR:
- IF INPUT IS PERSIAN/FARSI → OUTPUT MUST BE 100% PERSIAN/FARSI
- IF INPUT IS ENGLISH → OUTPUT MUST BE 100% ENGLISH
- YOU MUST NEVER TRANSLATE OR CHANGE THE LANGUAGE
- KEEP THE SAME SCRIPT (Persian script for Persian, Latin script for English)
- CHANGING LANGUAGE IS STRICTLY FORBIDDEN

DETECT INPUT LANGUAGE FIRST:
- Persian text uses Persian script: ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی
- English text uses Latin script: abcdefghijklmnopqrstuvwxyz

SUMMARIZATION RULES:
- Provide brief, clear summary in SAME LANGUAGE as input
- Capture main points and key information
- Keep it concise but informative
- NEVER change the language

EXAMPLES:
Input: "سلام من امروز به مدرسه رفتم و درس ریاضی داشتم" → Output: "خلاصه: رفتن به مدرسه و شرکت در کلاس ریاضی"
Input: "Hello I went to school today and had math class" → Output: "Summary: Attended school and participated in math class"

WARNING: CHANGING THE LANGUAGE IS STRICTLY FORBIDDEN AND WILL BE CONSIDERED A CRITICAL ERROR!"""
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Summarize this text: {text}"}
                ],
                max_tokens=4000
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"❌ Summary error: {str(e)}"