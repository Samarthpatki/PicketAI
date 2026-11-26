import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.session import db_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("picketai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting PicketAI Backend & connecting to MongoDB...")
    await db_manager.connect_to_database(settings.MONGODB_URI)
    logger.info("MongoDB Atlas connection verified.")
    yield
    await db_manager.close_database_connection()
    logger.info("MongoDB connection closed.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    return {"message": "Welcome to PicketAI Backend API", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "Ok"}
