from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)

class BaseChannel(ABC):
    @abstractmethod
    async def send(self, recipient: str, message: dict):
        pass