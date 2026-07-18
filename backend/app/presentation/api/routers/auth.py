from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.infrastructure.auth import create_session_token, hash_password, verify_password
from app.infrastructure.config import config
from app.infrastructure.persistence.models import AppSettingsModel
from app.presentation.api.deps import get_db
from app.presentation.api.schemas import LoginRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _get_or_bootstrap_password_hash(db: Session) -> str:
    model = db.get(AppSettingsModel, 1)
    if model is None:
        model = AppSettingsModel(id=1)
        db.add(model)
        db.flush()
    if not model.auth_password_hash:
        model.auth_password_hash = hash_password(config.admin_password)
        db.flush()
    return model.auth_password_hash


@router.post("/login")
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict:
    password_hash = _get_or_bootstrap_password_hash(db)
    if not verify_password(payload.password, password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password")

    token = create_session_token()
    response.set_cookie(
        key=config.session_cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 14,
    )
    return {"ok": True}


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(config.session_cookie_name)
    return {"ok": True}
