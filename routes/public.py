from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from database import get_db
import models, schemas
from datetime import datetime, timedelta
from core import security
from core.config import settings
from services.email_service import EmailService
from services.audit_service import AuditService
from services.notification_service import NotificationService
from services.storage_service import StorageService
import secrets

router = APIRouter(prefix="/public", tags=["public"])

@router.get("/forms/{share_code}", response_model=schemas.FormTemplateOut)
def get_public_form(share_code: str, db: Session = Depends(get_db)):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.share_code == share_code,
        models.FormTemplate.is_public == True
    ).first()
    if template and template.share_expires_at and template.share_expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="This public form link has expired")
    if not template:
        raise HTTPException(status_code=404, detail="Public form not found or sharing is disabled")
    return template


@router.post("/forms/{share_code}/upload")
def upload_public_form_file(share_code: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.share_code == share_code,
        models.FormTemplate.is_public == True
    ).first()
    if not template:
        raise HTTPException(status_code=404, detail="Public form not found")
    if template.share_expires_at and template.share_expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="This public form link has expired")
    try:
        file_path = StorageService.save_file(file, f"public/{share_code}")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "name": file.filename,
        "file_path": file_path,
        "url": StorageService.get_file_url(file_path),
        "content_type": file.content_type,
    }

@router.post("/forms/{share_code}/submit", response_model=schemas.AssignmentOut)
def submit_public_form(share_code: str, payload: schemas.PublicFormSubmission, db: Session = Depends(get_db)):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.share_code == share_code,
        models.FormTemplate.is_public == True
    ).first()
    if template and template.share_expires_at and template.share_expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="This public form link has expired")
    if not template:
        raise HTTPException(status_code=404, detail="Public form not found")

    client_user = db.query(models.User).filter(models.User.email == payload.email).first()
    account_created = False
    if not client_user:
        username = payload.username
        suffix = 1
        while db.query(models.User).filter(models.User.username == username).first():
            suffix += 1
            username = f"{payload.username}{suffix}"
        temp_password = secrets.token_urlsafe(16)
        client_user = models.User(
            username=username,
            email=payload.email,
            hashed_password=security.get_password_hash(temp_password),
            role=models.RoleEnum.client,
            is_active=True,
        )
        db.add(client_user)
        db.commit()
        db.refresh(client_user)
        account_created = True

        reset_token = secrets.token_urlsafe(48)
        token_record = models.PasswordResetToken(
            user_id=client_user.id,
            token=reset_token,
            expires_at=datetime.utcnow() + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES),
        )
        db.add(token_record)
        db.commit()
        reset_link = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
        body = (
            f"Hi {client_user.username},\n\n"
            "Your form has been submitted successfully!\n\n"
            "To review feedback and make corrections, an account has been automatically created for you.\n"
            f"Username: {client_user.username}\n"
            f"Email: {payload.email}\n\n"
            f"Please set your password here to complete account setup: {reset_link}\n"
        )
        EmailService.send_email(payload.email, "Form Submitted & Account Created", body)
        NotificationService.create_notification(
            db,
            client_user.id,
            "Account Created",
            "Your submission created a platform account. Please set your password to track consultant feedback.",
        )
    else:
        body = (
            f"Hi {client_user.username},\n\n"
            "Your public form submission has been received successfully!\n\n"
            "Your consultant will review it shortly. You can track its status by logging into your account.\n"
            f"Login here: {settings.FRONTEND_URL}/login\n"
        )
        EmailService.send_email(payload.email, "Form Submission Received", body)

    db_assignment = models.Assignment(
        consultant_id=template.created_by,
        template_id=template.id,
        client_id=client_user.id,
        status=models.AssignmentStatus.submitted,
        form_data=payload.data,
        submitted_at=datetime.utcnow()
    )
    db.add(db_assignment)
    db.commit()
    db.refresh(db_assignment)
    AuditService.log(
        db,
        action="public_form.submitted",
        entity_type="assignment",
        entity_id=str(db_assignment.id),
        actor_user_id=client_user.id,
        details={"account_created": account_created, "template_id": template.id},
    )
    return db_assignment
