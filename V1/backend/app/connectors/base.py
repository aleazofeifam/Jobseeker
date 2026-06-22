from abc import ABC, abstractmethod

from app.connectors.types import ConnectorResult, ConnectorSearchInput


class JobConnector(ABC):
    id: str
    display_name: str

    @abstractmethod
    def is_available(self) -> bool: ...

    @abstractmethod
    def search(self, input: ConnectorSearchInput) -> ConnectorResult: ...

    def health_check(self) -> dict:
        return {"id": self.id, "available": self.is_available(), "status": "unknown"}
