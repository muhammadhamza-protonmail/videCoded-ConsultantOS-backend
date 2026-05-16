from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, ForeignKey, Enum as SQLEnum, Text, UniqueConstraint
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import enum

Base = declarative_base()

class RoleEnum(str, enum.Enum):
    admin = 'admin'
    consultant = 'consultant'
    client = 'client'

class AssignmentStatus(str, enum.Enum):
    not_started = 'not_started'
    in_progress = 'in_progress'
    submitted = 'submitted'
    reviewed = 'reviewed'

class DocumentStatus(str, enum.Enum):
    pending = 'pending'
    approved = 'approved'
    rejected = 'rejected'

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(128), nullable=False)
    role = Column(SQLEnum(RoleEnum), nullable=False)
    is_active = Column(Boolean, default=True)
    display_name = Column(String(120), nullable=True)
    first_name = Column(String(80), nullable=True)
    last_name = Column(String(80), nullable=True)
    phone_number = Column(String(40), nullable=True)
    country = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    timezone = Column(String(80), nullable=True)
    bio = Column(String(300), nullable=True)
    qualification = Column(String(180), nullable=True)
    qualifications = Column(JSON, nullable=True)
    experience_years = Column(Integer, nullable=True)
    profile_image_path = Column(String(500), nullable=True)
    identity_keywords = Column(JSON, nullable=True)
    audience_keywords = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)

    # Relationships
    assigned_clients = relationship("Assignment", foreign_keys="Assignment.consultant_id", back_populates="consultant")
    client_assignments = relationship("Assignment", foreign_keys="Assignment.client_id", back_populates="client")
    templates = relationship("FormTemplate", back_populates="created_by_user")
    documents = relationship("Document", back_populates="assigned_to")

class FormTemplate(Base):
    """Reusable global or consultant-scoped form dictionary/structure"""
    __tablename__ = 'form_templates'
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String(500))
    schema_data = Column(JSON, nullable=False)  # The JSON schema for the UI form builder
    is_global = Column(Boolean, default=False)
    is_public = Column(Boolean, default=False)
    share_code = Column(String(50), unique=True, index=True)
    share_expires_at = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey('users.id'))

    created_by_user = relationship("User", back_populates="templates")
    assignments = relationship("Assignment", back_populates="template")

class Assignment(Base):
    """Tracks a form assigned to a client"""
    __tablename__ = 'assignments'
    id = Column(Integer, primary_key=True, index=True)
    consultant_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    client_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    template_id = Column(Integer, ForeignKey('form_templates.id'), nullable=False)
    status = Column(SQLEnum(AssignmentStatus), default=AssignmentStatus.not_started)
    form_data = Column(JSON, nullable=True) # The actual answers submitted by the client
    started_at = Column(DateTime)
    submitted_at = Column(DateTime)
    response_time = Column(Integer)
    field_reviews = Column(JSON, nullable=True)  # {fieldId: {ok: bool, comment: str}}
    review_summary = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    requires_changes = Column(Boolean, default=False)
    case_id = Column(Integer, ForeignKey('cases.id'), nullable=True)

    consultant = relationship("User", foreign_keys=[consultant_id], back_populates="assigned_clients")
    client = relationship("User", foreign_keys=[client_id], back_populates="client_assignments")
    template = relationship("FormTemplate", back_populates="assignments")
    case = relationship("Case", back_populates="assignments")


class CaseStatus(str, enum.Enum):
    open = "open"
    closed = "closed"
    archived = "archived"


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    consultant_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    status = Column(SQLEnum(CaseStatus), default=CaseStatus.open, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    assignments = relationship("Assignment", back_populates="case")

class Document(Base):
    __tablename__ = 'documents'
    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.pending)
    assigned_to_id = Column(Integer, ForeignKey('users.id'))  # Client who uploaded it
    comments = Column(JSON, nullable=True)  # Review comments
    created_at = Column(DateTime, default=datetime.utcnow)

    assigned_to = relationship("User", back_populates="documents")

class Notification(Base):
    __tablename__ = 'notifications'
    id = Column(Integer, primary_key=True, index=True)
    recipient_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    subject = Column(String(255), nullable=False)
    message = Column(String(1000), nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    recipient = relationship("User")

class ConsultantSubscription(Base):
    __tablename__ = 'consultant_subscriptions'
    __table_args__ = (UniqueConstraint('consultant_id', 'client_id', name='uq_consultant_client_subscription'),)

    id = Column(Integer, primary_key=True, index=True)
    consultant_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    client_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class PasswordResetToken(Base):
    __tablename__ = 'password_reset_tokens'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    token = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = 'audit_logs'

    id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    action = Column(String(120), nullable=False, index=True)
    entity_type = Column(String(80), nullable=False)
    entity_id = Column(String(80), nullable=False)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

class Message(Base):
    __tablename__ = 'messages'

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    receiver_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    content = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    sender = relationship("User", foreign_keys=[sender_id])
    receiver = relationship("User", foreign_keys=[receiver_id])
