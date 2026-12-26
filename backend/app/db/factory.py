from app.config import Settings
from app.core.logging import get_logger
from app.db.base import DatabaseStore
from app.db.memory import MemoryStore
from app.db.mongo import MongoStore

logger = get_logger(__name__)


async def create_database_store(settings: Settings) -> DatabaseStore:
    """Create and connect the configured database store with graceful local fallback."""
    if settings.db_mode == "memory":
        store = MemoryStore()
        await store.connect()
        logger.warning("Running with in-memory database store (DB_MODE=memory).")
        return store

    if settings.mongodb_uri:
        try:
            mongo = MongoStore(settings.mongodb_uri, settings.mongodb_db_name)
            await mongo.connect()
            logger.info(
                "Connected to MongoDB Atlas.",
                extra={"extra_data": {"db_name": settings.mongodb_db_name}},
            )
            return mongo
        except Exception as exc:
            if settings.db_mode == "mongo":
                logger.error(f"Failed to connect to MongoDB (DB_MODE=mongo): {exc}")
                raise
            logger.warning(
                f"MongoDB unreachable ({exc}); falling back to in-memory store for local execution."
            )
    else:
        if settings.db_mode == "mongo":
            raise RuntimeError("MONGODB_URI is required when DB_MODE=mongo.")
        logger.warning(
            "MONGODB_URI is not set; using in-memory store. Set MONGODB_URI for MongoDB Atlas persistence."
        )

    store = MemoryStore()
    await store.connect()
    return store
