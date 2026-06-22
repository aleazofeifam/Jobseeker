import asyncio
import logging
from app.tasks.ingestion_task import run_ingestion_async

logging.basicConfig(level=logging.INFO)

if __name__ == "__main__":
    import os
    os.environ["USE_MOCKS"] = "1"  # Force use mocks for the test
    print("Testing Ingestion Service with USE_MOCKS=1...")
    asyncio.run(run_ingestion_async())
    print("Test complete.")
