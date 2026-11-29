import os
import json
import logging
import time
from typing import Optional, Any, Dict
import redis

logger = logging.getLogger("RedisCache")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


class RedisCache:
    """
    High-Performance Redis Cache helper for Global Pandemic Intelligence.
    Falls back cleanly to database query loops if Redis is offline or unreachable.
    """
    _client: Optional[redis.Redis] = None
    _offline_warned = False
    _last_connect_fail_time = 0.0
    _cool_down_seconds = 30.0  # Avoid retrying offline connection for 30s to eliminate request latency penalties

    @classmethod
    def get_client(cls) -> Optional[redis.Redis]:
        """Gets or establishes the Redis client connection pool with a connection cool-down."""
        now = time.time()

        if cls._client is not None:
            return cls._client

        if (now - cls._last_connect_fail_time) < cls._cool_down_seconds:
            return None

        try:
            client = redis.Redis.from_url(
                REDIS_URL,
                socket_timeout=1.0,
                socket_connect_timeout=1.0,
                decode_responses=True
            )
            client.ping()
            cls._client = client
            cls._offline_warned = False
            return cls._client
        except Exception as e:
            cls._last_connect_fail_time = now
            if not cls._offline_warned:
                logger.warning("Redis cache server offline or unreachable (%s). Falling back to database.", type(e).__name__)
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
            logger.warning("Redis cache get error for key '%s': %s", key, type(e).__name__)
            cls._client = None
            cls._last_connect_fail_time = time.time()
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
            logger.warning("Redis cache set error for key '%s': %s", key, type(e).__name__)
            cls._client = None
            cls._last_connect_fail_time = time.time()
        return False

    @classmethod
    def delete(cls, key: str) -> bool:
        """Deletes a cache key when underlying data changes."""
        client = cls.get_client()
        if client is None:
            return False
        try:
            client.delete(key)
            return True
        except Exception as e:
            logger.warning("Redis cache delete error for key '%s': %s", key, type(e).__name__)
        return False

    @classmethod
    def delete_pattern(cls, prefix: str) -> int:
        """Deletes cache keys matching a prefix using SCAN to avoid blocking Redis."""
        client = cls.get_client()
        if client is None:
            return 0
        deleted = 0
        try:
            keys = list(client.scan_iter(match=f"{prefix}*"))
            if keys:
                deleted = int(client.delete(*keys))
        except Exception as e:
            logger.warning("Redis cache pattern delete error for '%s': %s", prefix, type(e).__name__)
        return deleted

    @classmethod
    def health_check(cls) -> Dict[str, Any]:
        """Reports live Redis ping status without throwing exceptions."""
        started = time.perf_counter()
        try:
            client = redis.Redis.from_url(
                REDIS_URL,
                socket_timeout=0.5,
                socket_connect_timeout=0.5,
                decode_responses=True
            )
            client.ping()
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return {
                "status": "healthy",
                "mode": "redis",
                "latency_ms": latency_ms,
            }
        except Exception as e:
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return {
                "status": "degraded_fallback",
                "mode": "database_fallback",
                "latency_ms": latency_ms,
                "reason": type(e).__name__,
            }
