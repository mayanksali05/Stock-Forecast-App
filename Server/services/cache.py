"""Caching helpers.

`ttl_cache`  - in-memory, short-lived. For prices that the dashboard polls.
`disk_cache` - JSON files under Server/.cache, survives restarts. For slow,
               rarely-changing company data (fundamentals, quarterly results).
               Uses stale-while-revalidate: once a value has been fetched, it
               is returned instantly forever after, and refreshed in the
               background whenever it is older than `seconds`.

Both make concurrent requests for the same key wait for one fetch instead of
all hitting Yahoo at once.
"""

import functools
import json
import logging
import os
import re
import threading
import time

import config

log = logging.getLogger(__name__)
_registry = []


def ttl_cache(seconds):
    def decorator(func):
        store = {}
        key_locks = {}
        guard = threading.Lock()

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            hit = store.get(key)
            if hit and hit[0] > time.monotonic():
                return hit[1]

            with guard:
                lock = key_locks.setdefault(key, threading.Lock())
            with lock:
                hit = store.get(key)  # another thread may have filled it
                if hit and hit[0] > time.monotonic():
                    return hit[1]
                value = func(*args, **kwargs)
                store[key] = (time.monotonic() + seconds, value)
                return value

        def cache_clear():
            with guard:
                store.clear()
                key_locks.clear()

        wrapper.cache_clear = cache_clear
        _registry.append(wrapper)
        return wrapper

    return decorator


def _safe(text):
    return re.sub(r"[^A-Za-z0-9_-]", "_", text)


def _read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"saved_at": time.time(), "value": value}, fh)
    os.replace(tmp, path)  # atomic, so readers never see half a file


def disk_cache(name, seconds):
    def decorator(func):
        key_locks = {}
        refreshing = set()
        guard = threading.Lock()

        def path_for(key):
            return config.CACHE_DIR / name / f"{_safe(key)}.json"

        def fetch_and_store(key, args):
            value = func(*args)
            _write(path_for(key), value)
            return value

        def background_refresh(key, args):
            try:
                fetch_and_store(key, args)
            except Exception as exc:  # keep serving the stale copy
                log.info("Background refresh of %s/%s failed: %s", name, key, exc)
            finally:
                with guard:
                    refreshing.discard(key)

        @functools.wraps(func)
        def wrapper(*args):
            key = "_".join(str(a) for a in args)
            entry = _read(path_for(key))
            if entry is None:
                with guard:
                    lock = key_locks.setdefault(key, threading.Lock())
                with lock:  # first ever request: fetch once, others wait
                    entry = _read(path_for(key))
                    if entry is None:
                        return fetch_and_store(key, args)
            if time.time() - entry["saved_at"] > seconds:
                with guard:
                    start = key not in refreshing
                    refreshing.add(key)
                if start:
                    threading.Thread(target=background_refresh, args=(key, args), daemon=True).start()
            return entry["value"]

        def cache_clear():
            with guard:
                key_locks.clear()

        wrapper.cache_clear = cache_clear
        wrapper.uncached = func
        _registry.append(wrapper)
        return wrapper

    return decorator


def clear_all_caches():
    for fn in _registry:
        fn.cache_clear()
