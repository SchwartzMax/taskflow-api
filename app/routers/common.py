import logging
from typing import TypeVar

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models import Base

ModelT = TypeVar("ModelT", bound=Base)
log = logging.getLogger("taskflow.db")


def get_or_404(session: Session, model: type[ModelT], obj_id: int) -> ModelT:
    obj = session.get(model, obj_id)
    if obj is None:
        raise HTTPException(404, f"{model.__name__.lower()} {obj_id} not found")
    return obj


def apply_changes(obj: Base, payload: BaseModel) -> None:
    changes = payload.model_dump(exclude_unset=True)
    log.debug("%s: меняем поля %s", type(obj).__name__, sorted(changes))
    for field, value in changes.items():
        setattr(obj, field, value)
