from sqlalchemy.orm import Session
import models

class NotificationService:
    @staticmethod
    def create_notification(db: Session, recipient_id: int, subject: str, message: str) -> models.Notification:
        notification = models.Notification(
            recipient_id=recipient_id,
            subject=subject,
            message=message
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return notification
