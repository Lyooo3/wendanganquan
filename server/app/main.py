from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import Base, engine
from .routers.analytics import router as analytics_router
from .routers.auth import router as auth_router
from .routers.documents import router as documents_router
from .routers.events import router as events_router
from .routers.shares import router as shares_router
from .seed import seed_demo_data

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    from .db import SessionLocal

    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="微链文档前端原型配套后端，提供文档、分享链路、认证和分析接口。",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(shares_router)
app.include_router(analytics_router)
app.include_router(events_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": settings.app_name}
