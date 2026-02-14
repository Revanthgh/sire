"""
Cache Service for Entity Extraction
Provides in-memory and optional Redis caching.
"""

import time
import logging
import hashlib

logger = logging.getLogger(__name__)


class CacheService:
    """Simple caching service with TTL support."""

    TTL_COMPONENT_CACHE = 3600  # 1 hour for component-level cache
    TTL_GLOBAL_CACHE = 7200     # 2 hours for global cache

    def __init__(self, redis_url=None):
        self.cache = {}
        self.redis_client = None

        if redis_url:
            try:
                import redis
                self.redis_client = redis.from_url(redis_url)
                self.redis_client.ping()
                logger.info("Redis cache connected: %s", redis_url)
            except Exception as e:
                logger.warning("Redis not available, using in-memory cache: %s", e)

    def _make_key(self, text):
        return hashlib.md5(text.encode()).hexdigest()

    def get(self, text):
        """Get cached result for text."""
        key = self._make_key(text)

        # Try Redis first
        if self.redis_client:
            try:
                import json
                data = self.redis_client.get(f"entity:{key}")
                if data:
                    return json.loads(data)
            except Exception:
                pass

        # Fallback to in-memory
        entry = self.cache.get(key)
        if entry:
            if time.time() - entry["timestamp"] < self.TTL_COMPONENT_CACHE:
                return entry["data"]
            else:
                del self.cache[key]

        return None

    def set(self, text, data):
        """Cache result for text."""
        key = self._make_key(text)

        # Store in Redis if available
        if self.redis_client:
            try:
                import json
                self.redis_client.setex(
                    f"entity:{key}",
                    self.TTL_COMPONENT_CACHE,
                    json.dumps(data),
                )
            except Exception:
                pass

        # Always store in memory
        self.cache[key] = {"data": data, "timestamp": time.time()}

    @property
    def store(self):
        """Compatibility property for accessing the internal cache dict."""
        return self.cache
