from __future__ import annotations

from collections import deque
from typing import Any


class WorkingMemory:
    def __init__(self, limit: int = 50) -> None:
        self._items: deque[dict[str, Any]] = deque(maxlen=limit)

    def add(self, key: str, value: Any) -> None:
        self._items.append({"key": key, "value": value})

    def snapshot(self) -> list[dict[str, Any]]:
        return list(self._items)

    def clear(self) -> None:
        self._items.clear()
