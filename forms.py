from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, PasswordField, SubmitField, SelectField, BooleanField, DateField, TimeField
from wtforms.validators import DataRequired, NumberRange, Email, EqualTo, Length, Optional, ValidationError
import datetime

class RegisterForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=150)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Role', choices=[('patient', 'Patient'), ('doctor', 'Doctor')], validators=[DataRequired()])
    specialty = StringField('Specialty (only for doctors)', validators=[Optional(), Length(max=100)])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')

class AvailabilityForm(FlaskForm):
    recurring = BooleanField('Recurring weekly?')
    weekday = SelectField(
        'Weekday',
        choices=[
            ('0', 'Monday'), ('1', 'Tuesday'), ('2', 'Wednesday'),
            ('3', 'Thursday'), ('4', 'Friday'), ('5', 'Saturday'), ('6', 'Sunday')
        ],
        validators=[Optional()],
        coerce=int
    )
    date = DateField('Date', format='%Y-%m-%d', validators=[Optional()])
    start_time = TimeField('Start Time', format='%H:%M', validators=[DataRequired()])
    end_time = TimeField('End Time', format='%H:%M', validators=[DataRequired()])
    service_id = SelectField('Service', coerce=int, validators=[Optional()])
    submit = SubmitField('Add Slot')

    def validate(self):
        rv = super().validate()
        if not rv:
            return False

        # If recurring, weekday must be selected and date should be empty
        if self.recurring.data:
            if self.weekday.data is None:
                self.weekday.errors.append('Please select a weekday for recurring availability.')
                return False
            if self.date.data:
                self.date.errors.append('Date must be empty for recurring availability.')
                return False
        else:
            # Non-recurring must have date, and no weekday
            if not self.date.data:
                self.date.errors.append('Please select a date for one-time availability.')
                return False
            if self.weekday.data is not None:
                self.weekday.errors.append('Weekday must be empty for one-time availability.')
                return False

        # Check time validity
        if self.start_time.data >= self.end_time.data:
            self.end_time.errors.append('End time must be after start time.')
            return False

        return True

class ServiceForm(FlaskForm):
    name = StringField('Service Name', validators=[DataRequired()])
    duration_minutes = IntegerField('Duration (minutes)', validators=[DataRequired(), NumberRange(min=1)])
    submit = SubmitField('Add Service')

class BookForm(FlaskForm):
    service_id = SelectField('Service', coerce=int, validators=[DataRequired()])
    date = DateField('Appointment Date', format='%Y-%m-%d', validators=[DataRequired()])
    start_time = TimeField('Start Time', format='%H:%M', validators=[DataRequired()])
    submit = SubmitField('Book Appointment')

    def validate_date(self, field):
        if field.data < datetime.date.today():
            raise ValidationError('Appointment date cannot be in the past.')

    def validate_start_time(self, field):
        if self.date.data == datetime.date.today() and field.data < datetime.datetime.now().time():
            raise ValidationError('Start time cannot be in the past.')





