from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List
from database import get_db
import schemas, models, uuid
from api import dependencies
from services.audit_service import AuditService
from services.storage_service import StorageService
from services.email_service import EmailService
from services.notification_service import NotificationService
from fastapi.responses import FileResponse
import os
from datetime import datetime

router = APIRouter(prefix="/consultant", tags=["consultant"])

# ── Templates ────────────────────────────────────────────────────────────────

@router.get("/templates", response_model=List[schemas.FormTemplateOut])
def get_my_templates(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    return db.query(models.FormTemplate).filter(
        models.FormTemplate.created_by == current_user.id
    ).all()


@router.get("/templates/{template_id}", response_model=schemas.FormTemplateOut)
def get_template_by_id(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.id == template_id,
        (
            (models.FormTemplate.created_by == current_user.id)
            | (models.FormTemplate.is_global == True)
        )
    ).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template

@router.post("/templates", response_model=schemas.FormTemplateOut)
def create_template(
    template: schemas.FormTemplateCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    # Generate a unique share code
    share_code = uuid.uuid4().hex[:12]
    
    template_data = template.model_dump()
    template_data.pop("share_code", None)  # Ensure we don't pass it twice
    
    db_template = models.FormTemplate(
        **template_data,
        created_by=current_user.id,
        share_code=share_code
    )
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    AuditService.log(
        db,
        action="template.created",
        entity_type="form_template",
        entity_id=str(db_template.id),
        actor_user_id=current_user.id,
        details={"title": db_template.title},
    )
    return db_template


@router.patch("/templates/{template_id}", response_model=schemas.FormTemplateOut)
def update_template(
    template_id: int,
    payload: schemas.FormTemplateUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.id == template_id,
        models.FormTemplate.created_by == current_user.id
    ).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(template, key, value)
    db.commit()
    db.refresh(template)
    AuditService.log(
        db,
        action="template.updated",
        entity_type="form_template",
        entity_id=str(template.id),
        actor_user_id=current_user.id,
        details={"updated_fields": list(update_data.keys())},
    )
    return template

@router.delete("/templates/{template_id}", status_code=204)
def delete_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.id == template_id,
        models.FormTemplate.created_by == current_user.id
    ).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    # Delete all assignments referencing this template first
    db.query(models.Assignment).filter(
        models.Assignment.template_id == template_id
    ).delete(synchronize_session="fetch")
    db.delete(template)
    db.commit()

@router.patch("/templates/{template_id}/share", response_model=schemas.FormTemplateOut)
def toggle_template_share(
    template_id: int,
    share_settings: schemas.ShareSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.id == template_id,
        models.FormTemplate.created_by == current_user.id
    ).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    if share_settings.is_public and not template.share_code:
        template.share_code = uuid.uuid4().hex[:12]
    template.is_public = share_settings.is_public
    template.share_expires_at = share_settings.share_expires_at
    db.commit()
    db.refresh(template)
    AuditService.log(
        db,
        action="template.share_updated",
        entity_type="form_template",
        entity_id=str(template.id),
        actor_user_id=current_user.id,
        details={
            "is_public": template.is_public,
            "share_expires_at": template.share_expires_at.isoformat() if template.share_expires_at else None,
        },
    )
    return template

# ── Clients (users with role=client) ─────────────────────────────────────────

@router.get("/clients", response_model=List[schemas.UserOut])
def get_all_clients(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    return db.query(models.User).filter(models.User.role == models.RoleEnum.client).all()


@router.get("/cases", response_model=List[schemas.CaseOut])
def get_cases(
    client_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    q = db.query(models.Case).filter(models.Case.consultant_id == current_user.id)
    if client_id:
        q = q.filter(models.Case.client_id == client_id)
    return q.order_by(models.Case.updated_at.desc()).all()


@router.post("/cases", response_model=schemas.CaseOut)
def create_case(
    payload: schemas.CaseCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    client = db.query(models.User).filter(
        models.User.id == payload.client_id,
        models.User.role == models.RoleEnum.client,
    ).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    case = models.Case(
        consultant_id=current_user.id,
        client_id=payload.client_id,
        title=payload.title,
        status=payload.status,
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    return case

# ── Assignments ───────────────────────────────────────────────────────────────

@router.get("/assignments", response_model=List[schemas.AssignmentOut])
def get_consultant_assignments(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    return db.query(models.Assignment).filter(
        models.Assignment.consultant_id == current_user.id
    ).all()

@router.post("/assignments", response_model=schemas.AssignmentOut)
def assign_form(
    assignment: schemas.AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    client = db.query(models.User).filter(
        models.User.id == assignment.client_id,
        models.User.role == models.RoleEnum.client
    ).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.id == assignment.template_id,
        (
            (models.FormTemplate.created_by == current_user.id)
            | (models.FormTemplate.is_global == True)
        )
    ).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found or access denied")

    db_assignment = models.Assignment(
        client_id=assignment.client_id,
        template_id=assignment.template_id,
        consultant_id=current_user.id,
        case_id=assignment.case_id,
    )
    db.add(db_assignment)
    db.commit()
    db.refresh(db_assignment)
    AuditService.log(
        db,
        action="assignment.created",
        entity_type="assignment",
        entity_id=str(db_assignment.id),
        actor_user_id=current_user.id,
        details={"client_id": assignment.client_id, "template_id": assignment.template_id},
    )
    return db_assignment


@router.post("/templates/{template_id}/assign", response_model=List[schemas.AssignmentOut])
def assign_template_to_clients(
    template_id: int,
    client_ids: List[int] = Body(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    template = db.query(models.FormTemplate).filter(
        models.FormTemplate.id == template_id,
        (
            (models.FormTemplate.created_by == current_user.id)
            | (models.FormTemplate.is_global == True)
        ),
    ).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found or access denied")

    created = []
    for client_id in client_ids:
        client = db.query(models.User).filter(
            models.User.id == client_id,
            models.User.role == models.RoleEnum.client
        ).first()
        if not client:
            continue
        assignment = models.Assignment(
            consultant_id=current_user.id,
            client_id=client_id,
            template_id=template_id,
            status=models.AssignmentStatus.not_started,
        )
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
        created.append(assignment)

    AuditService.log(
        db,
        action="assignment.bulk_created",
        entity_type="form_template",
        entity_id=str(template_id),
        actor_user_id=current_user.id,
        details={"count": len(created), "client_ids": client_ids},
    )
    return created


@router.patch("/assignments/{assignment_id}/case", response_model=schemas.AssignmentOut)
def assign_or_move_assignment_case(
    assignment_id: int,
    payload: schemas.AssignmentCaseUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.consultant_id == current_user.id,
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    if payload.case_id:
        case = db.query(models.Case).filter(
            models.Case.id == payload.case_id,
            models.Case.consultant_id == current_user.id,
            models.Case.client_id == assignment.client_id,
        ).first()
        if not case:
            raise HTTPException(status_code=404, detail="Case not found for this client")
        assignment.case_id = case.id
    elif payload.new_case_title:
        case = models.Case(
            consultant_id=current_user.id,
            client_id=assignment.client_id,
            title=payload.new_case_title.strip(),
            status=models.CaseStatus.open,
        )
        db.add(case)
        db.flush()
        assignment.case_id = case.id
    else:
        assignment.case_id = None

    db.commit()
    db.refresh(assignment)
    return assignment


@router.patch("/assignments/{assignment_id}/review", response_model=schemas.AssignmentOut)
def review_assignment_fields(
    assignment_id: int,
    payload: schemas.AssignmentReviewUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.consultant_id == current_user.id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    assignment.field_reviews = payload.field_reviews
    assignment.review_summary = payload.review_summary
    assignment.reviewed_at = datetime.utcnow()
    assignment.requires_changes = payload.requires_changes
    assignment.status = models.AssignmentStatus.in_progress if payload.requires_changes else models.AssignmentStatus.reviewed
    db.commit()
    db.refresh(assignment)
    if assignment.client_id:
        if payload.requires_changes:
            NotificationService.create_notification(
                db,
                assignment.client_id,
                "Changes Requested",
                f"Your submission for assignment #{assignment.id} needs changes. Please review flagged fields.",
            )
            if assignment.client and assignment.client.email:
                # Build field-level comment list for email
                flagged_lines = []
                if payload.field_reviews:
                    for field_id, review in payload.field_reviews.items():
                        if not review.get("ok", True):
                            comment = review.get("comment") or "Please revise this field."
                            flagged_lines.append(f"  • {field_id}: {comment}")
                field_section = (
                    "\n\nFlagged fields:\n" + "\n".join(flagged_lines)
                    if flagged_lines else ""
                )
                summary_section = (
                    f"\n\nConsultant's overall comment:\n{payload.review_summary}"
                    if payload.review_summary else ""
                )
                EmailService.send_email(
                    assignment.client.email,
                    "Your form review is done — changes requested",
                    (
                        f"Hi {assignment.client.username},\n\n"
                        f"Your submission for form assignment #{assignment.id} has been reviewed "
                        f"and requires some corrections."
                        f"{summary_section}"
                        f"{field_section}\n\n"
                        "Please log in to your account, update the flagged fields, and resubmit.\n"
                        f"Login here: {settings.FRONTEND_URL}/login\n\n"
                        "Work accordingly and feel free to reach out if you have questions."
                    ),
                )
        else:
            NotificationService.create_notification(
                db,
                assignment.client_id,
                "Submission Approved",
                f"Your submission for assignment #{assignment.id} has been approved.",
            )
            if assignment.client and assignment.client.email:
                summary_section = (
                    f"\n\nConsultant's note:\n{payload.review_summary}"
                    if payload.review_summary else ""
                )
                EmailService.send_email(
                    assignment.client.email,
                    "Your submission has been approved ✓",
                    (
                        f"Hi {assignment.client.username},\n\n"
                        f"Great news! Your submission for form assignment #{assignment.id} "
                        f"has been fully approved."
                        f"{summary_section}\n\n"
                        "You can view the details in your dashboard."
                    ),
                )
    AuditService.log(
        db,
        action="assignment.reviewed",
        entity_type="assignment",
        entity_id=str(assignment.id),
        actor_user_id=current_user.id,
        details={"requires_changes": assignment.requires_changes},
    )
    return assignment


@router.get("/assignments/{assignment_id}/files")
def get_assignment_files(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.consultant_id == current_user.id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    files = []
    form_data = assignment.form_data or {}
    for field_id, value in form_data.items():
        if isinstance(value, dict) and value.get("file_path"):
            files.append(
                {
                    "field_id": field_id,
                    "name": value.get("name"),
                    "file_path": value.get("file_path"),
                    "url": f"/api/v1/consultant/assignments/{assignment_id}/files/{field_id}",
                }
            )
    return {"files": files}


@router.get("/assignments/{assignment_id}/files/{field_id}")
def stream_assignment_file(
    assignment_id: int,
    field_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.consultant_id == current_user.id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    value = (assignment.form_data or {}).get(field_id)
    if not isinstance(value, dict) or not value.get("file_path"):
        raise HTTPException(status_code=404, detail="File not found")
    absolute_path = StorageService.get_absolute_path(value["file_path"])
    if not os.path.exists(absolute_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(path=absolute_path, filename=value.get("name") or os.path.basename(absolute_path))


@router.get("/followers", response_model=List[schemas.ConsultantSubscriptionOut])
def get_followers(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant),
):
    return db.query(models.ConsultantSubscription).filter(
        models.ConsultantSubscription.consultant_id == current_user.id,
        models.ConsultantSubscription.is_active == True
    ).all()

@router.post("/documents/{document_id}/review", response_model=schemas.DocumentOut)
def review_document(
    document_id: int,
    status: models.DocumentStatus,
    comments: dict = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_consultant)
):
    document = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    document.status = status
    if comments:
        document.comments = comments
    db.commit()
    db.refresh(document)
    return document
