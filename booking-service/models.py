import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Booking(db.Model):
    __tablename__ = 'bookings'
    
    id = db.Column(db.String(50), primary_key=True)
    schedule_id = db.Column(db.Integer, nullable=False)
    customer_name = db.Column(db.String(100), nullable=False)
    seat_number = db.Column(db.String(50), nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='PENDING')
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    def to_dict(self):
        return {
            "id": self.id,
            "schedule_id": self.schedule_id,
            "customer_name": self.customer_name,
            "seat_number": self.seat_number,
            "total_price": float(self.total_price),
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

def init_db(app):
    db_host = os.getenv("BOOKING_DB_HOST", "booking-db")
    db_port = os.getenv("BOOKING_DB_PORT", "3306")
    db_user = os.getenv("BOOKING_DB_USER", "booking_user")
    db_password = os.getenv("BOOKING_DB_PASSWORD", "booking_pass")
    db_name = os.getenv("BOOKING_DB_NAME", "booking_db")
    
    app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
