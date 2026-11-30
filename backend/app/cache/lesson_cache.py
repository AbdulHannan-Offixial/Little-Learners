"""A small in-memory LRU cache of finished lessons (thread-safe)."""
import threading
from collections import OrderedDict

from app.schemas.lesson import Lesson


class LessonCache:
    def __init__(self, max_items: int = 200) -> None:
        self.max_items = max(1, max_items)
        self._items: OrderedDict[str, Lesson] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> Lesson | None:
        with self._lock:
            lesson = self._items.get(key)
            if lesson is None:
                return None
            self._items.move_to_end(key)  # mark as recently used
            return lesson.model_copy(deep=True)  # a copy, so callers cannot change the cached one

    def set(self, key: str, lesson: Lesson) -> None:
        with self._lock:
            self._items[key] = lesson.model_copy(deep=True)
            self._items.move_to_end(key)
            while len(self._items) > self.max_items:
                self._items.popitem(last=False)  # drop the least recently used

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)
