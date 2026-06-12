import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.String(50), primary_key=True)
    booking_id = db.Column(db.String(50), nullable=False)
    recipient_email = db.Column(db.String(100), nullable=False)
    message_xml = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='SENT')
    sent_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    def to_dict(self):
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "recipient_email": self.recipient_email,
            "message_xml": self.message_xml,
            "status": self.status,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None
        }

def init_db(app):
    db_host = os.getenv("NOTIFICATION_DB_HOST", "notification-db")
    db_port = os.getenv("NOTIFICATION_DB_PORT", "3306")
    db_user = os.getenv("NOTIFICATION_DB_USER", "notification_user")
    db_password = os.getenv("NOTIFICATION_DB_PASSWORD", "notification_pass")
    db_name = os.getenv("NOTIFICATION_DB_NAME", "notification_db")
    
    app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
