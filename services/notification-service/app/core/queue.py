import asyncio
from collections import deque
import logging

logger = logging.getLogger(__name__)

class InMemoryQueue:
    def __init__(self):
        self._queue = deque()
        self._lock = asyncio.Lock()

    async def put(self, item):
        async with self._lock:
            self._queue.append(item)
            logger.info(f"Enqueued item: {item}")

    async def get(self):
        async with self._lock:
            if self._queue:
                item = self._queue.popleft()
                logger.info(f"Dequeued item: {item}")
                return item
            return None

    async def is_empty(self):
        async with self._lock:
            return not self._queue

queue = InMemoryQueue()