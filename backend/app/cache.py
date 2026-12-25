"""A small in-memory cache with a size limit and an expiry time per entry."""
import threading
import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, max_size=10_000, ttl_seconds=60, clock=time.monotonic):
        self.max_size, self.ttl, self.clock = max_size, ttl_seconds, clock
        self._data: OrderedDict = OrderedDict()
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key):
        with self._lock:
            item = self._data.get(key)
            if item is None or item[0] < self.clock():
                self._data.pop(key, None)
                self.misses += 1
                return None
            self._data.move_to_end(key)  # most recently used goes to the back
            self.hits += 1
            return item[1]

    def set(self, key, value):
        with self._lock:
            self._data[key] = (self.clock() + self.ttl, value)
            self._data.move_to_end(key)
            while len(self._data) > self.max_size:
                self._data.popitem(last=False)  # evict the least recently used

    def delete(self, key):
        with self._lock:
            self._data.pop(key, None)
