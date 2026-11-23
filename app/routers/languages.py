from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_db
from app.models import Language
from app.schemas import LanguageResponse

router = APIRouter(prefix="/languages", tags=["Languages"])


@router.get("", response_model=list[LanguageResponse])
def list_languages(db: Session = Depends(get_db)):
    return db.scalars(select(Language).order_by(Language.code)).all()
