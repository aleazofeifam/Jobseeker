import asyncio
from app.tasks.vectorize_task import run_vectorization_async

if __name__ == "__main__":
    print("Testing Vectorization Task...")
    asyncio.run(run_vectorization_async())
    print("Vectorization Task Complete.")
