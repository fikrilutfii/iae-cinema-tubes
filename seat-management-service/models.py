import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Seat(db.Model):
    __tablename__ = 'seats'
    
    id = db.Column(db.Integer, primary_key=True)
    schedule_id = db.Column(db.Integer, nullable=False)
    seat_number = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='AVAILABLE')
    booking_id = db.Column(db.String(50), nullable=True)
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())

    def to_dict(self):
        return {
            "id": self.id,
            "schedule_id": self.schedule_id,
            "seat_number": self.seat_number,
            "status": self.status,
            "booking_id": self.booking_id,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

def init_db(app):
    db_host = os.getenv("SEAT_DB_HOST", "seat-db")
    db_port = os.getenv("SEAT_DB_PORT", "3306")
    db_user = os.getenv("SEAT_DB_USER", "seat_user")
    db_password = os.getenv("SEAT_DB_PASSWORD", "seat_pass")
    db_name = os.getenv("SEAT_DB_NAME", "seat_db")
    
    app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
