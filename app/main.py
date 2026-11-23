from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine
from app.middleware import JWTAuthMiddleware
from app.models import RevokedToken
from app.routers import auth, decks, languages, users, words


@asynccontextmanager
async def lifespan(_app: FastAPI):
    RevokedToken.__table__.create(bind=engine, checkfirst=True)
    yield


app = FastAPI(
    title="LexiCards API",
    version="1.0.0",
    description="RESTful API платформы для изучения иностранных слов по тематическим карточкам",
    lifespan=lifespan,
)

app.add_middleware(JWTAuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(languages.router, prefix=API_PREFIX)
app.include_router(decks.router, prefix=API_PREFIX)
app.include_router(words.router, prefix=API_PREFIX)


@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}
