import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Payment(db.Model):
    __tablename__ = 'payments'
    
    id = db.Column(db.String(50), primary_key=True)
    booking_id = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    transaction_time = db.Column(db.DateTime, default=db.func.current_timestamp())

    def to_dict(self):
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "amount": float(self.amount),
            "status": self.status,
            "transaction_time": self.transaction_time.isoformat() if self.transaction_time else None
        }

def init_db(app):
    db_host = os.getenv("PAYMENT_DB_HOST", "payment-db")
    db_port = os.getenv("PAYMENT_DB_PORT", "3306")
    db_user = os.getenv("PAYMENT_DB_USER", "payment_user")
    db_password = os.getenv("PAYMENT_DB_PASSWORD", "payment_pass")
    db_name = os.getenv("PAYMENT_DB_NAME", "payment_db")
    
    app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
