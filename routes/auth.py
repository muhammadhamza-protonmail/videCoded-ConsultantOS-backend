from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
import secrets
from database import get_db
import schemas, models
from core import security
from core.config import settings
from api import dependencies
from services.email_service import EmailService
from services.storage_service import StorageService
from pathlib import Path

router = APIRouter(prefix="/auth", tags=["auth"])


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str

@router.get("/me", response_model=schemas.UserOut)
def get_me(current_user: models.User = Depends(dependencies.get_current_active_user)):
    return current_user

@router.patch("/me", response_model=schemas.UserOut)
def update_me(
    update: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    if update.email:
        existing = db.query(models.User).filter(
            models.User.email == update.email,
            models.User.id != current_user.id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email already in use")
        current_user.email = update.email
    if update.password:
        current_user.hashed_password = security.get_password_hash(update.password)
    profile_fields = [
        "display_name", "first_name", "last_name", "phone_number", "country", "city",
        "timezone", "bio", "qualification", "qualifications", "experience_years", "identity_keywords",
        "audience_keywords",
    ]
    update_data = update.model_dump(exclude_unset=True)
    for field in profile_fields:
        if field in update_data:
            setattr(current_user, field, update_data[field])
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/me/avatar", response_model=schemas.UserOut)
def upload_avatar(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=400, detail="Avatar must be a PNG, JPG, JPEG, or WEBP image")
    try:
        file_path = StorageService.save_file(file, f"avatars/{current_user.id}")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    current_user.profile_image_path = file_path
    db.commit()
    db.refresh(current_user)
    return current_user

@router.post("/register", response_model=schemas.UserOut)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if user.role not in [models.RoleEnum.client, models.RoleEnum.consultant]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration is limited to consultant and client accounts"
        )

    db_user = db.query(models.User).filter(
        (models.User.username == user.username) | (models.User.email == user.email)
    ).first()
    if db_user:
        raise HTTPException(
            status_code=400,
            detail="Username or email already registered"
        )

    hashed_password = security.get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        role=user.role,
        display_name=user.username,
        first_name=user.username,
        country="Pakistan",
        city="Lahore",
        timezone="Asia/Karachi",
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive. Please contact an administrator.",
        )
    access_token = security.create_access_token(subject=user.username, role=user.role.value)
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if user:
        token = secrets.token_urlsafe(48)
        record = models.PasswordResetToken(
            user_id=user.id,
            token=token,
            expires_at=datetime.utcnow() + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES),
        )
        db.add(record)
        db.commit()
        reset_link = f"{settings.FRONTEND_URL}/reset-password?token={token}"
        EmailService.send_email(
            user.email,
            "Reset your password",
            f"Hi {user.username},\n\nSet your new password here:\n{reset_link}\n\nIf you did not request this, ignore this email.",
        )
    return {"ok": True}


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    record = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token == payload.token,
        models.PasswordResetToken.is_used == False
    ).first()
    if not record or record.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    user = db.query(models.User).filter(models.User.id == record.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.hashed_password = security.get_password_hash(payload.new_password)
    record.is_used = True
    db.commit()
    return {"ok": True}
