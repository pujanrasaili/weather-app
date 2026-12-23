from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from time import monotonic


class TTLCache:
    def __init__(self, ttl_seconds=600, max_entries=128,
                 clock=monotonic):
        if ttl_seconds <= 0 or max_entries <= 0:
            raise ValueError("Cache limits must be positive.")

        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self.clock = clock
        self.entries = OrderedDict()
        self.lock = RLock()

    def get_or_load(self, key, loader):
        with self.lock:
            entry = self.entries.get(key)

            if entry is not None:
                expires_at, value = entry

                if self.clock() < expires_at:
                    self.entries.move_to_end(key)
                    return deepcopy(value)

                del self.entries[key]

        value = loader()

        with self.lock:
            self.entries[key] = (
                self.clock() + self.ttl_seconds,
                deepcopy(value),
            )

            self.entries.move_to_end(key)

            while len(self.entries) > self.max_entries:
                self.entries.popitem(last=False)

        return deepcopy(value)

    def clear(self):
        with self.lock:
            self.entries.clear()

    def __len__(self):
        with self.lock:
            return len(self.entries)
