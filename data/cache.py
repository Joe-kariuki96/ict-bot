import time
import threading

_lock = threading.Lock()
_cache = {}


def get_cached(key: str, ttl_seconds: int, fetch_fn):
    now = time.time()
    with _lock:
        if key in _cache:
            val, ts = _cache[key]
            if now - ts < ttl_seconds:
                return val
    val = fetch_fn()
    with _lock:
        _cache[key] = (val, now)
    return val


def invalidate(key_prefix: str = None):
    with _lock:
        if key_prefix is None:
            _cache.clear()
        else:
            for k in list(_cache):
                if k.startswith(key_prefix):
                    del _cache[k]