import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from admin_api.config import get_settings
from admin_api.db import create_pool, close_pool
from admin_api.routes import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    await create_pool(settings.database_url)
    logger.info("Admin API started")
    yield
    await close_pool()
    logger.info("Admin API stopped")


app = FastAPI(title="Valentine Admin API", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok"}
