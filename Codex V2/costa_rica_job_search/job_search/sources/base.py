from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..config import AppConfig, SourceConfig
from ..http import AsyncHttpClient
from ..models import JobPosting


@dataclass(slots=True)
class SourceContext:
    source: SourceConfig
    app_config: AppConfig
    http: AsyncHttpClient


class BaseSource(ABC):
    def __init__(self, context: SourceContext) -> None:
        self.context = context

    @property
    def source(self) -> SourceConfig:
        return self.context.source

    @abstractmethod
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        raise NotImplementedError
