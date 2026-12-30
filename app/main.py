from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, tickets, messages, attachments, dashboard , users
from app.core.config import settings

app = FastAPI(
    title="UniTicket API",
    description="سامانه تیکتینگ دانشگاهی",
    version="0.1.0",
)

app.include_router(
    auth.router,
    prefix=settings.API_V1_PREFIX,
)

app.include_router(
    tickets.router,
    prefix=settings.API_V1_PREFIX,
)

app.include_router(
    messages.router,
    prefix=settings.API_V1_PREFIX,
)

app.include_router(
    attachments.router,
    prefix=settings.API_V1_PREFIX,
)

app.include_router(
    dashboard.router,
    prefix=settings.API_V1_PREFIX,
)

app.include_router(
    users.router,
    prefix=settings.API_V1_PREFIX,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["root"])
def root():
    return {
        "name": "UniTicket API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["root"])
def health():
    return {"status": "ok"}













from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db


@app.get("/health/db", tags=["root"])
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
