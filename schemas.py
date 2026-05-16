from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from models import RoleEnum, AssignmentStatus, DocumentStatus, CaseStatus


class QualificationItem(BaseModel):
    degree_type: str = Field(..., max_length=40)
    title: str = Field(..., max_length=160)
    institute: str = Field(..., max_length=160)

class UserBase(BaseModel):
    username: str = Field(..., max_length=50)
    email: EmailStr
    role: RoleEnum = RoleEnum.client

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class UserOut(UserBase):
    id: int
    is_active: bool
    display_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    timezone: Optional[str] = None
    bio: Optional[str] = None
    qualification: Optional[str] = None
    qualifications: Optional[List[QualificationItem]] = None
    experience_years: Optional[int] = None
    profile_image_path: Optional[str] = None
    identity_keywords: Optional[List[str]] = None
    audience_keywords: Optional[List[str]] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=8)
    display_name: Optional[str] = Field(None, max_length=120)
    first_name: Optional[str] = Field(None, max_length=80)
    last_name: Optional[str] = Field(None, max_length=80)
    phone_number: Optional[str] = Field(None, max_length=40)
    country: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)
    timezone: Optional[str] = Field(None, max_length=80)
    bio: Optional[str] = Field(None, max_length=300)
    qualification: Optional[str] = Field(None, max_length=180)
    qualifications: Optional[List[QualificationItem]] = None
    experience_years: Optional[int] = Field(None, ge=0, le=80)
    identity_keywords: Optional[List[str]] = None
    audience_keywords: Optional[List[str]] = None

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

class FormTemplateBase(BaseModel):
    title: str
    description: Optional[str] = None
    schema_data: Dict[str, Any]
    is_global: bool = False
    is_public: bool = False
    share_code: Optional[str] = None
    share_expires_at: Optional[datetime] = None

class FormTemplateCreate(FormTemplateBase):
    pass


class FormTemplateUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    schema_data: Optional[Dict[str, Any]] = None
    is_public: Optional[bool] = None
    share_expires_at: Optional[datetime] = None

class FormTemplateOut(FormTemplateBase):
    id: int
    created_by: Optional[int] = None

    class Config:
        from_attributes = True

class AssignmentBase(BaseModel):
    client_id: Optional[int] = None
    template_id: int
    status: AssignmentStatus = AssignmentStatus.not_started
    case_id: Optional[int] = None

class AssignmentCreate(AssignmentBase):
    pass

class AssignmentOut(AssignmentBase):
    id: int
    consultant_id: int
    form_data: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    submitted_at: Optional[datetime] = None
    response_time: Optional[int] = None
    field_reviews: Optional[Dict[str, Any]] = None
    review_summary: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    requires_changes: bool = False
    template: Optional[FormTemplateOut] = None
    client: Optional[UserOut] = None
    case: Optional["CaseOut"] = None

    class Config:
        from_attributes = True

class DocumentBase(BaseModel):
    file_name: str
    file_path: str
    status: DocumentStatus = DocumentStatus.pending
    comments: Optional[Dict[str, Any]] = None

class DocumentCreate(DocumentBase):
    assigned_to_id: int

class DocumentOut(DocumentBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class NotificationBase(BaseModel):
    subject: str
    message: str

class NotificationCreate(NotificationBase):
    recipient_id: int

class NotificationOut(NotificationBase):
    id: int
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


class AssignmentReviewUpdate(BaseModel):
    field_reviews: Dict[str, Dict[str, Any]]
    review_summary: Optional[str] = None
    requires_changes: bool = True


class ShareSettingsUpdate(BaseModel):
    is_public: bool
    share_expires_at: Optional[datetime] = None


class PublicFormSubmission(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    data: Dict[str, Any]


class CaseBase(BaseModel):
    client_id: int
    title: str = Field(..., min_length=2, max_length=255)
    status: CaseStatus = CaseStatus.open


class CaseCreate(CaseBase):
    pass


class CaseOut(CaseBase):
    id: int
    consultant_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AssignmentCaseUpdate(BaseModel):
    case_id: Optional[int] = None
    new_case_title: Optional[str] = Field(None, min_length=2, max_length=255)


class ConsultantSubscriptionOut(BaseModel):
    id: int
    consultant_id: int
    client_id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class MessageBase(BaseModel):
    content: str
    receiver_id: int

class MessageCreate(MessageBase):
    pass

class MessageOut(BaseModel):
    id: int
    sender_id: int
    receiver_id: int
    content: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


AssignmentOut.model_rebuild()
