from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin


db = SQLAlchemy()


class Room(db.Model):
    __tablename__ = "rooms"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Available")
    image_filename = db.Column(db.String(255), nullable=True)

    bookings = db.relationship("Booking", back_populates="room", cascade="all, delete-orphan")

    def is_available_for_dates(self, check_in: datetime, check_out: datetime) -> bool:
        """Return True if no overlapping approved or pending bookings exist."""
        overlapping = (
            Booking.query.filter(Booking.room_id == self.id)
            .filter(Booking.status.in_(["Pending", "Approved"]))
            .filter(Booking.check_in < check_out, Booking.check_out > check_in)
            .count()
        )
        return overlapping == 0 and self.status == "Available"


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    check_in = db.Column(db.Date, nullable=False)
    check_out = db.Column(db.Date, nullable=False)
    duration_hours = db.Column(db.Integer, nullable=False, default=24)
    status = db.Column(db.String(20), nullable=False, default="Pending")
    payment_method = db.Column(db.String(20), nullable=False, default="On Site")
    payment_status = db.Column(db.String(20), nullable=False, default="Unpaid")
    payment_reference = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    room = db.relationship("Room", back_populates="bookings")


class Admin(UserMixin, db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)
