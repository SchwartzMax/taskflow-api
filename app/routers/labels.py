from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Label
from app.routers.common import apply_changes, get_or_404
from app.schemas import LabelCreate, LabelRead, LabelUpdate

router = APIRouter(prefix="/labels", tags=["labels"])


@router.get("", response_model=list[LabelRead])
def list_labels(session: Session = Depends(get_session)):
    return session.scalars(select(Label).order_by(Label.id)).all()


@router.get("/{label_id}", response_model=LabelRead)
def get_label(label_id: int, session: Session = Depends(get_session)):
    return get_or_404(session, Label, label_id)


@router.post("", response_model=LabelRead, status_code=201)
def create_label(payload: LabelCreate, session: Session = Depends(get_session)):
    label = Label(**payload.model_dump())
    session.add(label)
    session.commit()
    session.refresh(label)
    return label


@router.patch("/{label_id}", response_model=LabelRead)
def update_label(label_id: int, payload: LabelUpdate, session: Session = Depends(get_session)):
    label = get_or_404(session, Label, label_id)
    apply_changes(label, payload)
    session.commit()
    session.refresh(label)
    return label


@router.delete("/{label_id}", status_code=204)
def delete_label(label_id: int, session: Session = Depends(get_session)) -> None:
    label = get_or_404(session, Label, label_id)
    session.delete(label)
    session.commit()
