from __future__ import annotations

from fastapi import APIRouter, Depends

from app.application.use_cases import Dependencies, get_settings, update_settings
from app.domain.entities import AppSettings
from app.presentation.api.deps import get_dependencies, require_auth
from app.presentation.api.schemas import SettingsSchema

router = APIRouter(prefix="/api/settings", tags=["settings"], dependencies=[Depends(require_auth)])


@router.get("", response_model=SettingsSchema)
def read_settings(deps: Dependencies = Depends(get_dependencies)) -> SettingsSchema:
    return SettingsSchema(**vars(get_settings(deps)))


@router.put("", response_model=SettingsSchema)
def write_settings(payload: SettingsSchema, deps: Dependencies = Depends(get_dependencies)) -> SettingsSchema:
    current = get_settings(deps)
    updated = AppSettings(**{**vars(current), **payload.model_dump()})
    result = update_settings(deps, updated)
    return SettingsSchema(**vars(result))
