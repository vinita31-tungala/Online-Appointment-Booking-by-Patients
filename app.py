from flask import Flask, render_template, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from flask_mail import Mail
from config import Config
from forms import LoginForm, RegisterForm, AvailabilityForm, BookForm, ServiceForm
from models import db, User, DoctorProfile, Service, AvailabilitySlot, Appointment
from email_utils import send_email_async
from utils import generate_available_slots, parse_time
from datetime import datetime, timedelta

app = Flask(__name__)
app.config.from_object(Config)

# ---------------- Initialize Extensions ----------------
db.init_app(app)
mail = Mail(app)
login_manager = LoginManager(app)
login_manager.login_view = 'auth_login'

# ---------------- User Loader ----------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- Routes ----------------
@app.route('/')
def index():
    return render_template('index.html')

# ---------------- Authentication ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered', 'warning')
            return redirect(url_for('register'))
        user = User(name=form.name.data, email=form.email.data, role=form.role.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        if user.role == 'doctor':
            doc = DoctorProfile(
                user_id=user.id,
                specialty=form.specialty.data or '',
                fee=form.fee.data if hasattr(form, 'fee') else 0
            )
            db.session.add(doc)
            db.session.commit()
        flash('Registration successful. Please login.', 'success')
        return redirect(url_for('auth_login'))
    return render_template('auth/register.html', form=form)

@app.route('/login', methods=['GET','POST'])
def auth_login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            flash('Logged in successfully', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('auth/login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out', 'info')
    return redirect(url_for('index'))

# ---------------- Dashboard ----------------
@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'patient':
        doctors = DoctorProfile.query.all()
        # Include services for each doctor
        for doctor in doctors:
            doctor.services = Service.query.filter_by(doctor_id=doctor.id).all()
        return render_template('patient/dashboard.html', doctors=doctors)
    
    elif current_user.role == 'doctor':
        doctor_profile = current_user.doctor_profile
        slots = AvailabilitySlot.query.filter_by(doctor_id=doctor_profile.id).all()
        appointments = Appointment.query.filter_by(doctor_id=doctor_profile.id).order_by(Appointment.date, Appointment.start_time).all()
        services = Service.query.filter_by(doctor_id=doctor_profile.id).all()
        add_service_form = ServiceForm()
        return render_template(
            'doctor/dashboard.html',
            doctor_profile=doctor_profile,
            slots=slots,
            appointments=appointments,
            services=services,
            add_service_form=add_service_form
        )
    
    else:
        users = User.query.all()
        appointments = Appointment.query.order_by(Appointment.date.desc()).all()
        return render_template('admin/admin_dashboard.html', users=users, appointments=appointments)

# ---------------- Doctor Availability ----------------
@app.route('/doctor/availability', methods=['GET', 'POST'])
@login_required
def doctor_availability():
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))

    form = AvailabilityForm()
    services = Service.query.filter_by(doctor_id=current_user.doctor_profile.id).all()
    form.service_id.choices = [(0, 'None')] + [(s.id, s.name) for s in services]

    if form.is_submitted() and form.validate():
        slot = AvailabilitySlot(
            doctor_id=current_user.doctor_profile.id,
            recurring=form.recurring.data,
            weekday=int(form.weekday.data) if form.recurring.data and form.weekday.data is not None else None,
            date=form.date.data if not form.recurring.data else None,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            service_id=form.service_id.data if form.service_id.data != 0 else None
        )
        db.session.add(slot)
        db.session.commit()
        flash('Availability slot added', 'success')
        return redirect(url_for('doctor_availability'))

    slots = AvailabilitySlot.query.filter_by(doctor_id=current_user.doctor_profile.id).all()
    return render_template('doctor/availability.html', form=form, slots=slots)

# ---------------- Booking Flow ----------------
@app.route('/doctor/<int:doctor_id>/book', methods=['GET', 'POST'])
@login_required
def book(doctor_id):
    if current_user.role != 'patient':
        flash('Only patients can book appointments.', 'danger')
        return redirect(url_for('dashboard'))

    doctor = DoctorProfile.query.get_or_404(doctor_id)
    form = BookForm()

    # Load services for this doctor
    services = Service.query.filter_by(doctor_id=doctor_id).all()
    form.service_id.choices = [(s.id, f"{s.name} ({s.duration_minutes} min)") for s in services]

    slots = generate_available_slots(doctor_id, days_ahead=14)

    if not form.service_id.choices:
        flash('No services available for this doctor.', 'warning')
        return render_template('patient/book.html', doctor=doctor, form=form, slots=slots, services=[])

    if form.validate_on_submit():
        service = Service.query.get(form.service_id.data)
        start_time = parse_time(form.start_time.data)
        date = form.date.data
        end_time = (datetime.combine(date, start_time) + timedelta(minutes=service.duration_minutes)).time()

        conflict = Appointment.query.filter_by(
            doctor_id=doctor_id, date=date, start_time=start_time
        ).first()
        if conflict:
            flash('That slot is already booked. Please choose another.', 'warning')
            return redirect(url_for('book', doctor_id=doctor_id))

        appt = Appointment(
            patient_id=current_user.id,
            doctor_id=doctor_id,
            service_id=service.id,
            date=date,
            start_time=start_time,
            end_time=end_time,
            status='pending'
        )
        db.session.add(appt)
        db.session.commit()

        flash(f'Appointment booked with Dr. {doctor.user.name} for service "{service.name}" at {start_time}.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('patient/book.html', doctor=doctor, form=form, slots=slots, services=services)


# ---------------- Appointment Actions ----------------
@app.route('/appointment/<int:appt_id>/cancel')
@login_required
def cancel_appt(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    if current_user.role == 'patient' and appt.patient_id != current_user.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('dashboard'))
    if current_user.role == 'doctor' and appt.doctor_id != current_user.doctor_profile.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('dashboard'))
    appt.status = 'cancelled'
    db.session.commit()
    flash('Appointment cancelled', 'info')
    return redirect(url_for('dashboard'))

# ---------------- Manage Services ----------------
@app.route('/doctor/services', methods=['GET', 'POST'])
@login_required
def manage_services():
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))

    form = ServiceForm()
    if form.validate_on_submit():
        new_service = Service(
            doctor_id=current_user.doctor_profile.id,
            name=form.name.data,
            duration_minutes=form.duration_minutes.data
        )
        db.session.add(new_service)
        db.session.commit()
        flash('Service added successfully.', 'success')
        return redirect(url_for('manage_services'))

    services = Service.query.filter_by(doctor_id=current_user.doctor_profile.id).all()
    return render_template('doctor/manage_services.html', form=form, services=services)

@app.route('/doctor/service/<int:service_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_service(service_id):
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    service = Service.query.get_or_404(service_id)
    if service.doctor_id != current_user.doctor_profile.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('dashboard'))
    form = ServiceForm(obj=service)
    if form.validate_on_submit():
        service.name = form.name.data
        service.duration_minutes = form.duration_minutes.data
        db.session.commit()
        flash('Service updated successfully.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('doctor/edit_service.html', form=form)

@app.route('/doctor/service/<int:service_id>/delete', methods=['POST'])
@login_required
def delete_service(service_id):
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    service = Service.query.get_or_404(service_id)
    if service.doctor_id != current_user.doctor_profile.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('dashboard'))
    db.session.delete(service)
    db.session.commit()
    flash('Service deleted successfully.', 'info')
    return redirect(url_for('dashboard'))

# ---------------- Main ----------------
if __name__ == '__main__':
    app.run(debug=True)




