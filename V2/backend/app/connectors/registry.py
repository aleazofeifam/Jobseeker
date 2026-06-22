from typing import Dict, Type
from app.connectors.base import BaseConnector
from app.connectors.greenhouse import GreenhouseConnector
from app.connectors.lever import LeverConnector
from app.connectors.ashby import AshbyConnector

class ConnectorRegistry:
    def __init__(self):
        self._registry: Dict[str, BaseConnector] = {}
        self.register(GreenhouseConnector())
        self.register(LeverConnector())
        self.register(AshbyConnector())

    def register(self, connector: BaseConnector):
        self._registry[connector.provider_name] = connector

    def get_connector(self, provider_name: str) -> BaseConnector | None:
        return self._registry.get(provider_name)

connector_registry = ConnectorRegistry()
