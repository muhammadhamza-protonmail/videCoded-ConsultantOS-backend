from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from database import get_db
import schemas, models
from api import dependencies
from services.storage_service import StorageService
from services.notification_service import NotificationService
from services.audit_service import AuditService

router = APIRouter(prefix="/client", tags=["client"])

@router.get("/assignments", response_model=List[schemas.AssignmentOut])
def get_my_assignments(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    return db.query(models.Assignment).filter(models.Assignment.client_id == current_user.id).all()

@router.get("/assignments/{assignment_id}", response_model=schemas.AssignmentOut)
def get_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.client_id == current_user.id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment

@router.patch("/assignments/{assignment_id}/start", response_model=schemas.AssignmentOut)
def start_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.client_id == current_user.id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if assignment.status == models.AssignmentStatus.not_started:
        assignment.status = models.AssignmentStatus.in_progress
        assignment.started_at = datetime.utcnow()
        db.commit()
        db.refresh(assignment)
    return assignment

@router.post("/assignments/{assignment_id}/submit")
def submit_assignment(
    assignment_id: int,
    form_data: dict,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.client_id == current_user.id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    
    if assignment.requires_changes and assignment.field_reviews:
        existing_data = assignment.form_data or {}
        merged = dict(existing_data)
        for field_id, value in form_data.items():
            review_meta = assignment.field_reviews.get(field_id) if isinstance(assignment.field_reviews, dict) else None
            if isinstance(review_meta, dict) and review_meta.get("ok") is False:
                existing_value = merged.get(field_id)
                if isinstance(existing_value, dict) and isinstance(value, dict) and existing_value.get("file_path") and value.get("file_path"):
                    previous_versions = existing_value.get("versions", [])
                    merged[field_id] = {
                        **value,
                        "versions": [
                            *previous_versions,
                            {
                                "name": existing_value.get("name"),
                                "file_path": existing_value.get("file_path"),
                                "content_type": existing_value.get("content_type"),
                            },
                        ],
                    }
                else:
                    merged[field_id] = value
        assignment.form_data = merged
    else:
        assignment.form_data = form_data
    assignment.status = models.AssignmentStatus.submitted
    assignment.submitted_at = datetime.utcnow()
    assignment.requires_changes = False
    db.commit()
    db.refresh(assignment)
    
    # Notify consultant
    NotificationService.create_notification(
        db, assignment.consultant_id, "Form Submitted", f"Client {current_user.username} submitted form #{assignment.id}"
    )
    AuditService.log(
        db,
        action="assignment.submitted",
        entity_type="assignment",
        entity_id=str(assignment.id),
        actor_user_id=current_user.id,
        details={},
    )
    
    return assignment

@router.post("/documents", response_model=schemas.DocumentOut)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    file_path = StorageService.save_file(file, str(current_user.id))
    
    document = models.Document(
        file_name=file.filename,
        file_path=file_path,
        assigned_to_id=current_user.id,
        status=models.DocumentStatus.pending
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    
    return document


@router.post("/upload-field-file")
def upload_field_file(
    file: UploadFile = File(...),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    file_path = StorageService.save_file(file, str(current_user.id))
    return {
        "name": file.filename,
        "file_path": file_path,
        "url": StorageService.get_file_url(file_path),
        "content_type": file.content_type,
    }


@router.get("/consultants", response_model=List[schemas.UserOut])
def list_consultants(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    return db.query(models.User).filter(models.User.role == models.RoleEnum.consultant).all()


@router.get("/subscriptions", response_model=List[schemas.ConsultantSubscriptionOut])
def list_subscriptions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    return db.query(models.ConsultantSubscription).filter(
        models.ConsultantSubscription.client_id == current_user.id,
        models.ConsultantSubscription.is_active == True
    ).all()


@router.post("/subscriptions/{consultant_id}", response_model=schemas.ConsultantSubscriptionOut)
def subscribe_to_consultant(
    consultant_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    consultant = db.query(models.User).filter(
        models.User.id == consultant_id,
        models.User.role == models.RoleEnum.consultant
    ).first()
    if not consultant:
        raise HTTPException(status_code=404, detail="Consultant not found")

    existing = db.query(models.ConsultantSubscription).filter(
        models.ConsultantSubscription.consultant_id == consultant_id,
        models.ConsultantSubscription.client_id == current_user.id
    ).first()
    if existing:
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return existing

    subscription = models.ConsultantSubscription(
        consultant_id=consultant_id,
        client_id=current_user.id,
        is_active=True
    )
    db.add(subscription)
    db.commit()
    db.refresh(subscription)
    AuditService.log(
        db,
        action="consultant.subscribed",
        entity_type="consultant_subscription",
        entity_id=str(subscription.id),
        actor_user_id=current_user.id,
        details={"consultant_id": consultant_id},
    )
    return subscription


@router.delete("/subscriptions/{consultant_id}")
def unsubscribe_from_consultant(
    consultant_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_client)
):
    subscription = db.query(models.ConsultantSubscription).filter(
        models.ConsultantSubscription.consultant_id == consultant_id,
        models.ConsultantSubscription.client_id == current_user.id,
        models.ConsultantSubscription.is_active == True
    ).first()
    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")
    subscription.is_active = False
    db.commit()
    AuditService.log(
        db,
        action="consultant.unsubscribed",
        entity_type="consultant_subscription",
        entity_id=str(subscription.id),
        actor_user_id=current_user.id,
        details={"consultant_id": consultant_id},
    )
    return {"ok": True}
