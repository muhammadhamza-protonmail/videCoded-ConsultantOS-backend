from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
import schemas, models
from api import dependencies

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/users", response_model=List[schemas.UserOut])
def get_all_users(
    skip: int = 0, limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_admin)
):
    return db.query(models.User).offset(skip).limit(limit).all()

@router.patch("/users/{user_id}/status", response_model=schemas.UserOut)
def toggle_user_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_admin)
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return user

@router.get("/templates", response_model=List[schemas.FormTemplateOut])
def get_all_templates(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_admin)
):
    return db.query(models.FormTemplate).all()

@router.post("/templates", response_model=schemas.FormTemplateOut)
def create_global_template(
    template: schemas.FormTemplateCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_admin)
):
    db_template = models.FormTemplate(
        **template.model_dump(),
        created_by=current_user.id
    )
    db_template.is_global = True
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    return db_template
