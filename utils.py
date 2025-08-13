from datetime import datetime, timedelta, time
from models import AvailabilitySlot, Appointment

def parse_time(t):
    # If input is a string or time object, convert to time object
    if isinstance(t, str):
        return datetime.strptime(t, '%H:%M').time()
    if isinstance(t, time):
        return t
    raise ValueError('Invalid time format')

def generate_available_slots(doctor_id, days_ahead=14):
    """
    Generates available time slots for a doctor for the next `days_ahead` days
    based on their availability and existing appointments.

    Returns dict of date -> list of available times.
    """
    today = datetime.today().date()
    slots = {}

    for day_offset in range(days_ahead):
        day = today + timedelta(days=day_offset)
        weekday = day.weekday()  # Monday=0 ... Sunday=6

        # Get availability slots for this doctor on this day (recurring or specific date)
        availabilities = AvailabilitySlot.query.filter(
            (AvailabilitySlot.doctor_id == doctor_id) & (
                ((AvailabilitySlot.recurring == True) & (AvailabilitySlot.weekday == weekday)) |
                ((AvailabilitySlot.recurring == False) & (AvailabilitySlot.date == day))
            )
        ).all()

        day_slots = []

        for slot in availabilities:
            start = datetime.combine(day, slot.start_time)
            end = datetime.combine(day, slot.end_time)

            # Generate 15-minute intervals within the slot
            interval = timedelta(minutes=15)
            current = start
            while current + interval <= end:
                # Check if this time is free (no appointment)
                appt = Appointment.query.filter_by(
                    doctor_id=doctor_id,
                    date=day,
                    start_time=current.time(),
                    status='scheduled'
                ).first()
                if not appt and current.time() > datetime.now().time():
                    day_slots.append(current.time())
                current += interval

        if day_slots:
            slots[day.strftime('%Y-%m-%d')] = day_slots

    return slots
