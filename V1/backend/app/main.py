from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import career_ops, company_memory, connectors, jobs, pipeline, profile, searches
from app.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Job Search CRM API", version="0.1.0", lifespan=lifespan)
    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(searches.router)
    app.include_router(jobs.router)
    app.include_router(pipeline.router)
    app.include_router(connectors.router)
    app.include_router(company_memory.router)
    app.include_router(profile.router)
    app.include_router(career_ops.router)
    return app


app = create_app()
