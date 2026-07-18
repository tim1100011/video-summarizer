from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.application.summarization_pipeline import DEFAULT_CHUNK_PROMPT, DEFAULT_FINAL_PROMPT
from app.application.use_cases import Dependencies, list_prompts, update_prompt
from app.presentation.api.deps import get_dependencies, require_auth
from app.presentation.api.schemas import PromptSchema, PromptUpdateRequest

router = APIRouter(prefix="/api/prompts", tags=["prompts"], dependencies=[Depends(require_auth)])

_DEFAULTS = {
    "chunk_system": ("Chunk notes extraction prompt", DEFAULT_CHUNK_PROMPT),
    "final_system": ("Final summary writing prompt", DEFAULT_FINAL_PROMPT),
}


@router.get("", response_model=list[PromptSchema])
def read_prompts(deps: Dependencies = Depends(get_dependencies)) -> list[PromptSchema]:
    return [PromptSchema(**vars(p)) for p in list_prompts(deps)]


@router.put("/{key}", response_model=PromptSchema)
def write_prompt(key: str, payload: PromptUpdateRequest, deps: Dependencies = Depends(get_dependencies)) -> PromptSchema:
    result = update_prompt(deps, key, payload.content, payload.label)
    return PromptSchema(**vars(result))


@router.post("/{key}/reset", response_model=PromptSchema)
def reset_prompt(key: str, deps: Dependencies = Depends(get_dependencies)) -> PromptSchema:
    if key not in _DEFAULTS:
        raise HTTPException(status_code=404, detail="Unknown prompt key")
    label, content = _DEFAULTS[key]
    result = update_prompt(deps, key, content, label)
    return PromptSchema(**vars(result))
