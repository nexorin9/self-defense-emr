"""LLM response caching to reduce redundant API calls."""

import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, Any


@dataclass
class CacheEntry:
    """A cached LLM response entry."""
    key: str
    response: Any
    created_at: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    last_accessed: datetime = field(default_factory=datetime.now)

    def is_expired(self, ttl_seconds: float) -> bool:
        """Check if entry has exceeded time-to-live.

        Args:
            ttl_seconds: Time-to-live in seconds.

        Returns:
            True if entry is expired.
        """
        age = (datetime.now() - self.created_at).total_seconds()
        return age > ttl_seconds

    def access(self) -> Any:
        """Record access and return cached response."""
        self.access_count += 1
        self.last_accessed = datetime.now()
        return self.response


class LLMCache:
    """LRU cache for LLM responses with TTL support."""

    def __init__(
        self,
        max_entries: int = 1000,
        default_ttl_seconds: float = 3600.0,
        cache_dir: Optional[str] = None,
    ):
        """Initialize LLM cache.

        Args:
            max_entries: Maximum number of cache entries.
            default_ttl_seconds: Default time-to-live for entries.
            cache_dir: Optional directory for disk-backed cache.
        """
        self._cache: dict[str, CacheEntry] = {}
        self._access_order: list[str] = []
        self.max_entries = max_entries
        self.default_ttl = default_ttl_seconds
        self.cache_dir = cache_dir
        self._hits = 0
        self._misses = 0

    def _make_key(
        self,
        prompt: str,
        system_prompt: Optional[str],
        model: str,
        **kwargs
    ) -> str:
        """Generate cache key from request parameters.

        Args:
            prompt: User prompt.
            system_prompt: Optional system prompt.
            model: Model identifier.
            **kwargs: Additional parameters.

        Returns:
            SHA256 hash key.
        """
        key_data = {
            "prompt": prompt,
            "system_prompt": system_prompt or "",
            "model": model,
            **{k: v for k, v in sorted(kwargs.items()) if v is not None}
        }
        key_str = json.dumps(key_data, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(key_str.encode()).hexdigest()

    def get(
        self,
        prompt: str,
        system_prompt: Optional[str],
        model: str,
        ttl_seconds: Optional[float] = None,
        **kwargs
    ) -> Optional[Any]:
        """Get cached response if available and not expired.

        Args:
            prompt: User prompt.
            system_prompt: Optional system prompt.
            model: Model identifier.
            ttl_seconds: Override default TTL.
            **kwargs: Additional parameters.

        Returns:
            Cached response or None if not found/expired.
        """
        key = self._make_key(prompt, system_prompt, model, **kwargs)
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl

        entry = self._cache.get(key)
        if entry is None:
            self._misses += 1
            return None

        if entry.is_expired(ttl):
            self._remove_entry(key)
            self._misses += 1
            return None

        self._hits += 1
        self._update_access_order(key)
        return entry.access()

    def set(
        self,
        prompt: str,
        system_prompt: Optional[str],
        model: str,
        response: Any,
        ttl_seconds: Optional[float] = None,
        **kwargs
    ) -> None:
        """Store response in cache.

        Args:
            prompt: User prompt.
            system_prompt: Optional system prompt.
            model: Model identifier.
            response: Response to cache.
            ttl_seconds: Override default TTL.
            **kwargs: Additional parameters.
        """
        key = self._make_key(prompt, system_prompt, model, **kwargs)
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl

        if key not in self._cache and len(self._cache) >= self.max_entries:
            self._evict_lru()

        self._cache[key] = CacheEntry(key=key, response=response)
        self._update_access_order(key)

    def _remove_entry(self, key: str) -> None:
        """Remove entry from cache."""
        if key in self._cache:
            del self._cache[key]
            if key in self._access_order:
                self._access_order.remove(key)

    def _evict_lru(self) -> None:
        """Evict least recently used entry."""
        if self._access_order:
            oldest_key = self._access_order.pop(0)
            self._remove_entry(oldest_key)

    def _update_access_order(self, key: str) -> None:
        """Update access order for LRU tracking."""
        if key in self._access_order:
            self._access_order.remove(key)
        self._access_order.append(key)

    def clear(self) -> None:
        """Clear all cache entries."""
        self._cache.clear()
        self._access_order.clear()
        self._hits = 0
        self._misses = 0

    def get_stats(self) -> dict:
        """Get cache statistics.

        Returns:
            Dict with hits, misses, size, and hit rate.
        """
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0.0
        return {
            "hits": self._hits,
            "misses": self._misses,
            "size": len(self._cache),
            "max_entries": self.max_entries,
            "hit_rate": hit_rate,
        }

    def invalidate_model(self, model: str) -> int:
        """Invalidate all entries for a specific model.

        Args:
            model: Model identifier.

        Returns:
            Number of entries removed.
        """
        # This is a simplified version; in production we'd store model in key
        removed = 0
        keys_to_remove = []
        for key, entry in self._cache.items():
            if hasattr(entry.response, 'model') and entry.response.model == model:
                keys_to_remove.append(key)
        for key in keys_to_remove:
            self._remove_entry(key)
            removed += 1
        return removed

    def prune_expired(self, ttl_seconds: Optional[float] = None) -> int:
        """Remove all expired entries.

        Args:
            ttl_seconds: Override default TTL for pruning.

        Returns:
            Number of entries removed.
        """
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        removed = 0
        keys_to_remove = [
            key for key, entry in self._cache.items()
            if entry.is_expired(ttl)
        ]
        for key in keys_to_remove:
            self._remove_entry(key)
            removed += 1
        return removed


class DiskCache:
    """Simple file-based cache for persistent storage."""

    def __init__(self, cache_dir: str = ".llm_cache"):
        """Initialize disk cache.

        Args:
            cache_dir: Directory for cache files.
        """
        import os
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _get_path(self, key: str) -> str:
        """Get file path for cache key."""
        import os
        return os.path.join(self.cache_dir, f"{key}.json")

    def get(self, key: str) -> Optional[Any]:
        """Get cached value from disk."""
        import os
        path = self._get_path(key)
        if not os.path.exists(path):
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Check expiry
                if "expires_at" in data:
                    if datetime.fromisoformat(data["expires_at"]) < datetime.now():
                        os.remove(path)
                        return None
                return data.get("value")
        except (json.JSONDecodeError, IOError):
            return None

    def set(self, key: str, value: Any, ttl_seconds: Optional[float] = None) -> None:
        """Store value to disk cache."""
        import os
        path = self._get_path(key)
        data = {"value": value}
        if ttl_seconds:
            data["expires_at"] = (datetime.now() + timedelta(seconds=ttl_seconds)).isoformat()

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)

    def clear(self) -> None:
        """Clear all disk cache entries."""
        import os
        for filename in os.listdir(self.cache_dir):
            if filename.endswith(".json"):
                os.remove(os.path.join(self.cache_dir, filename))