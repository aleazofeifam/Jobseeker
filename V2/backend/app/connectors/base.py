import json
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any
from pathlib import Path
from app.config import settings
from app.models.job import Job

class BaseConnector(ABC):
    def __init__(self):
        self.provider_name = self.get_provider_name()
        self.use_mocks = settings.USE_MOCKS

    @classmethod
    @abstractmethod
    def get_provider_name(cls) -> str:
        """Return the lowercase name of the ATS provider (e.g. 'greenhouse')"""
        pass

    @abstractmethod
    async def fetch_jobs_for_company(self, slug: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Fetch raw job payloads for a specific company slug."""
        pass
        
    @abstractmethod
    def map_to_job(self, raw: Dict[str, Any], company_name: str, company_slug: str) -> Job:
        """Map a raw payload from this ATS to the normalized Job model."""
        pass

    async def get_mock_data(self, slug: str) -> list[Dict[str, Any]]:
        """Utility to load mock responses from backend/data/mock_fixtures/{provider}/{slug}.json"""
        fixture_path = Path(__file__).parent.parent.parent / "data" / "mock_fixtures" / self.provider_name / f"{slug}.json"
        if not fixture_path.exists():
            return []
        
        with open(fixture_path, "r", encoding="utf-8") as f:
            return json.load(f)
