from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'patient', 'doctor', or 'admin'

    doctor_profile = db.relationship('DoctorProfile', backref='user', uselist=False)

    # appointments where user is a patient
    appointments_as_patient = db.relationship(
        'Appointment',
        backref='patient',
        foreign_keys='Appointment.patient_id'
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class DoctorProfile(db.Model):
    __tablename__ = 'doctor_profiles'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    specialty = db.Column(db.String(100))
    fee = db.Column(db.Float, nullable=False, default=0.0)  # Added fee attribute here

    services = db.relationship('Service', backref='doctor', cascade="all, delete-orphan")
    availability_slots = db.relationship('AvailabilitySlot', backref='doctor', cascade="all, delete-orphan")

    # appointments where doctor_profile is the doctor
    appointments = db.relationship(
        'Appointment',
        backref='doctor',
        foreign_keys='Appointment.doctor_id'
    )


class Service(db.Model):
    __tablename__ = 'services'
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor_profiles.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)

    appointments = db.relationship('Appointment', backref='service')


class AvailabilitySlot(db.Model):
    __tablename__ = 'availability_slots'
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor_profiles.id'), nullable=False)
    recurring = db.Column(db.Boolean, default=False)  # True if weekly recurring
    weekday = db.Column(db.Integer)  # 0=Monday to 6=Sunday, used if recurring
    date = db.Column(db.Date)  # used if not recurring
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'))


class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)

    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor_profiles.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'), nullable=False)

    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='scheduled')  # scheduled, cancelled, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)




