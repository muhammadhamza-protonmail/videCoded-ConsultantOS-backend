from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
import models


class AuditService:
    @staticmethod
    def log(
        db: Session,
        action: str,
        entity_type: str,
        entity_id: str,
        actor_user_id: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> models.AuditLog:
        entry = models.AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details or {},
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry
