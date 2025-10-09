from __future__ import annotations

import queue
from dataclasses import dataclass
from threading import Lock
from typing import Generator


@dataclass
class UpdateMessage:
    topic: str
    payload: dict


class UpdateNotifier:
    def __init__(self) -> None:
        self._listeners: list[queue.Queue[UpdateMessage]] = []
        self._lock = Lock()
        self._initialized = False

    def initialize(self) -> None:
        self._initialized = True

    def listen(self) -> Generator[str, None, None]:
        if not self._initialized:
            self.initialize()
        q: queue.Queue[UpdateMessage] = queue.Queue()
        with self._lock:
            self._listeners.append(q)

        try:
            while True:
                message = q.get()
                yield message
        finally:
            with self._lock:
                if q in self._listeners:
                    self._listeners.remove(q)

    def notify(self, topic: str, payload: dict | None = None) -> None:
        with self._lock:
            listeners = list(self._listeners)

        message = UpdateMessage(topic=topic, payload=payload or {})
        for listener in listeners:
            listener.put(message)


notifier = UpdateNotifier()
