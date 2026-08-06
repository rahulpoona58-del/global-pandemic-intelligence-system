import os
import json
import logging
import time
from typing import Optional, Any
import redis

logger = logging.getLogger("RedisCache")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

class RedisCache:
    """
    High-Performance Redis Cache helper for Global Pandemic Intelligence.
    Ensures absolute system uptime by falling back to database query loops
    if the Redis server goes offline or encounters latency thresholds.
    """
    _client: Optional[redis.Redis] = None
    _offline_warned = False
    _last_connect_fail_time = 0.0
    _cool_down_seconds = 30.0 # Avoid retrying offline connection for 30s to eliminate request latency penalties

    @classmethod
    def get_client(cls) -> Optional[redis.Redis]:
        """Gets or establishes the Redis client connection pool with a connection cool-down."""
        now = time.time()
        
        # If the client is not connected and we failed recently, bypass connection to avoid timeout delay
        if cls._client is None and (now - cls._last_connect_fail_time) < cls._cool_down_seconds:
            return None

        try:
            # We enforce strict 1.0 second socket timeouts to ensure fast failover
            # and prevent FastAPI request threads from hanging.
            client = redis.Redis.from_url(
                REDIS_URL,
                socket_timeout=1.0,
                socket_connect_timeout=1.0,
                decode_responses=True
            )
            client.ping()
            cls._client = client
            cls._offline_warned = False # Reset warning if connection succeeds
            return cls._client
        except Exception as e:
            cls._last_connect_fail_time = now
            if not cls._offline_warned:
                logger.warning(f"[Redis WARNING] Cache server offline or unreachable: {e}. Falling back to PostgreSQL/SQLite.")
                cls._offline_warned = True
            cls._client = None
            return None

    @classmethod
    def get(cls, key: str) -> Optional[Any]:
        """Retrieves and deserializes JSON cache values from Redis."""
        client = cls.get_client()
        if client is None:
            return None
        try:
            val = client.get(key)
            if val:
                return json.loads(val)
        except Exception as e:
            logger.warning(f"[Redis Cache Get Error] {e}")
        return None

    @classmethod
    def set(cls, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        """Serializes and saves a cache key with standard TTL (default 300s)."""
        client = cls.get_client()
        if client is None:
            return False
        try:
            serialized = json.dumps(value)
            client.setex(key, ttl_seconds, serialized)
            return True
        except Exception as e:
            logger.warning(f"[Redis Cache Set Error] {e}")
        return False
