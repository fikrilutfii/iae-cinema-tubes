import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Schedule(db.Model):
    __tablename__ = 'schedules'
    
    id = db.Column(db.Integer, primary_key=True)
    movie_title = db.Column(db.String(255), nullable=False)
    showtime = db.Column(db.DateTime, nullable=False)
    studio = db.Column(db.String(50), nullable=False)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    def to_dict(self):
        return {
            "id": self.id,
            "movie_title": self.movie_title,
            "showtime": self.showtime.isoformat() if self.showtime else None,
            "studio": self.studio,
            "base_price": float(self.base_price)
        }

def init_db(app):
    db_host = os.getenv("SCHEDULE_DB_HOST", "schedule-db")
    db_port = os.getenv("SCHEDULE_DB_PORT", "3306")
    db_user = os.getenv("SCHEDULE_DB_USER", "schedule_user")
    db_password = os.getenv("SCHEDULE_DB_PASSWORD", "schedule_pass")
    db_name = os.getenv("SCHEDULE_DB_NAME", "schedule_db")
    
    # pymysql is used as the driver
    app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
