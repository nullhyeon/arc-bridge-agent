from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager


class CaseLockRegistry:
    """Serializes workflow and banking mutations per case.

    Workflow runs, gate resolutions, and transfers all read case state,
    apply changes, and write it back across several transactions, so two
    concurrent requests for the same case can interleave and corrupt
    progress (for example creating duplicate pending gates).
    """

    def __init__(self) -> None:
        self._registry_lock = threading.Lock()
        self._locks: dict[str, threading.Lock] = {}

    @contextmanager
    def hold(self, case_id: str) -> Iterator[None]:
        with self._registry_lock:
            lock = self._locks.setdefault(case_id, threading.Lock())
        with lock:
            yield
