from fastapi import APIRouter

from app.dependencies import Database
from app.schemas import Credentials, Token
from app.services import auth

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/auth/token", response_model=Token)
async def token(db: Database, data: Credentials):
    return await auth.issue(db, data)
