import httpx
import pytest


def _has_network() -> bool:
    try:
        httpx.get("https://remotive.com/api/remote-jobs", timeout=8.0)
        return True
    except Exception:
        return False


HAS_NETWORK = _has_network()

requires_network = pytest.mark.skipif(not HAS_NETWORK, reason="no network access for integration tests")
