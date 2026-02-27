import time
from typing import Dict, Optional

class RateLimiter:
    """Handles rate limiting for button presses"""
    
    def __init__(self):
        # All functions have cooldowns
        self.cooldowns = {
            "refine": 120,       # 2 minutes
            "analysis": 120,     # 2 minutes
            "translate": 120,    # 2 minutes
            "summarize": 120,    # 2 minutes
            "tts": 60           # 1 minute (faster since no API call)
        }
        self.user_usage: Dict[int, Dict[str, float]] = {}
    
    def can_use_button(self, user_id: int, button_type: str) -> bool:
        """Check if user can use a specific button type"""
        if user_id not in self.user_usage:
            print(f"User {user_id} not in usage tracking - allowing {button_type}")
            return True
        
        if button_type not in self.user_usage[user_id]:
            print(f"Button {button_type} not used before by user {user_id} - allowing")
            return True
        
        cooldown = self.cooldowns.get(button_type, 120)  # Default 2 minutes
        last_used = self.user_usage[user_id][button_type]
        elapsed = time.time() - last_used
        can_use = elapsed >= cooldown
        print(f"User {user_id}, Button {button_type}: elapsed={elapsed:.1f}s, cooldown={cooldown}s, can_use={can_use}")
        return can_use
    
    def get_remaining_time(self, user_id: int, button_type: str) -> Optional[int]:
        """Get remaining cooldown time in seconds"""
        if self.can_use_button(user_id, button_type):
            return None
        
        cooldown = self.cooldowns.get(button_type, 120)
        last_used = self.user_usage[user_id][button_type]
        elapsed = time.time() - last_used
        remaining = cooldown - elapsed
        return max(0, int(remaining))
    
    def record_usage(self, user_id: int, button_type: str):
        """Record button usage for rate limiting"""
        if user_id not in self.user_usage:
            self.user_usage[user_id] = {}
        
        self.user_usage[user_id][button_type] = time.time()
        print(f"Rate limit recorded: User {user_id}, Button {button_type}, Time {time.time()}")
        print(f"Current usage: {self.user_usage[user_id]}")
    
    def format_remaining_time(self, seconds: int) -> str:
        """Format remaining time as MM:SS"""
        minutes = seconds // 60
        seconds = seconds % 60
        return f"{minutes}:{seconds:02d}"