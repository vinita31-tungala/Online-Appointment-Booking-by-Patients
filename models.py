from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

db = SQLAlchemy()

# ---------------- User ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20))
    doctor_profile = db.relationship('DoctorProfile', backref='user', uselist=False)


# ---------------- Doctor Profile ----------------
class DoctorProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    specialty = db.Column(db.String(100))
    fee = db.Column(db.Float)
    services = db.relationship('Service', backref='doctor', cascade="all, delete-orphan")


# ---------------- Service ----------------
class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor_profile.id'))
    name = db.Column(db.String(100))
    duration_minutes = db.Column(db.Integer)

# ---------------- Availability Slot ----------------
class AvailabilitySlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor_profile.id'), nullable=False)
    recurring = db.Column(db.Boolean, default=False)
    weekday = db.Column(db.Integer)  # 0=Monday, 6=Sunday
    date = db.Column(db.Date)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'))
    
    service = db.relationship('Service')


# ---------------- Appointment ----------------
class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor_profile.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'))
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(50), default='pending')

    service = db.relationship('Service')
