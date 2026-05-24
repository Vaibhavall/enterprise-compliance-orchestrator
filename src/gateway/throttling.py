import asyncio
import time
import logging
from functools import wraps
from typing import Dict, Tuple

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ThrottlingEngine")

# ==========================================
# LAYER 1: GATEWAY INGRESS RATE LIMITER
# ==========================================
class IngressRateLimiter:
    def __init__(self, requests_limit: int = 5, window_seconds: int = 10):
        """
        Simple Sliding Window Rate Limiter.
        Defaults to allowing 5 requests every 10 seconds per session_id.
        """
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds
        # Stores history: { session_id: [timestamp1, timestamp2, ...] }
        self.history: Dict[str, list] = {}

    def is_allowed(self, session_id: str) -> bool:
        current_time = time.time()
        
        if session_id not in self.history:
            self.history[session_id] = [current_time]
            return True
            
        # Filter out timestamps that fall outside the active sliding window
        expiry_limit = current_time - self.window_seconds
        self.history[session_id] = [t for t in self.history[session_id] if t > expiry_limit]
        
        if len(self.history[session_id]) < self.requests_limit:
            self.history[session_id].append(current_time)
            return True
            
        return False

# Instantiate a global rate limiter for the gateway instance
gateway_limiter = IngressRateLimiter(requests_limit=5, window_seconds=10)


# ==========================================
# LAYER 3: EXPONENTIAL BACKOFF DECORATOR
# ==========================================
def retry_with_backoff(max_retries: int = 3, initial_delay: float = 1.0, backoff_factor: float = 2.0):
    """
    An asynchronous decorator that catches simulated 429 errors 
    and applies exponential backoff with a progressive time delay.
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            delay = initial_delay
            for attempt in range(1, max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    # Capture specific rate limits or our simulated exception strings
                    if "429" in str(exc) or "RateLimitError" in type(exc).__name__:
                        if attempt == max_retries:
                            logger.error(f"Layer 3 Fail: Max retries ({max_retries}) reached. Raising error.")
                            raise exc
                        
                        logger.warning(
                            f"Layer 3 Alert: HTTP 429 Rate Limit hit during '{func.__name__}'. "
                            f"Attempt {attempt}/{max_retries}. Retrying in {delay}s..."
                        )
                        await asyncio.sleep(delay)
                        delay *= backoff_factor
                    else:
                        # If it's a completely different error, raise it immediately without retrying
                        raise exc
        return wrapper
    return decorator