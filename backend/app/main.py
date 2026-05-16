from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.db.session import create_db_and_tables
from app.services.seed.generator import seed_creators_if_needed


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db_and_tables()
    seed_creators_if_needed()
    yield


app = FastAPI(
    title="Shoplinky Campaign Generator API",
    version="0.1.0",
    lifespan=lifespan,
)
allowed_origins = [origin.strip() for origin in get_settings().cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api")


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
