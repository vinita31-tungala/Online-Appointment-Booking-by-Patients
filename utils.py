from models import AvailabilitySlot, Appointment
from datetime import datetime, timedelta, time

def parse_time(time_str):
    """Convert HH:MM string to time object"""
    if isinstance(time_str, str):
        return datetime.strptime(time_str, "%H:%M").time()
    return time_str

def generate_available_slots(doctor_id, days_ahead=14):
    """
    Generate available slots for a doctor for the next `days_ahead` days.
    Returns a dict: { 'YYYY-MM-DD': ['09:00', '09:30', ...] }
    """
    today = datetime.today().date()
    end_date = today + timedelta(days=days_ahead)
    slots_dict = {}

    # Fetch all availability for this doctor
    availabilities = AvailabilitySlot.query.filter_by(doctor_id=doctor_id).all()

    # Fetch all future appointments
    appointments = Appointment.query.filter_by(doctor_id=doctor_id).filter(Appointment.status != 'cancelled').all()

    for single_date in (today + timedelta(n) for n in range(days_ahead + 1)):
        daily_slots = []

        for slot in availabilities:
            # Handle recurring slots (weekday)
            if slot.recurring and slot.weekday == single_date.weekday():
                start_time = parse_time(slot.start_time)
                end_time = parse_time(slot.end_time)
            # Handle one-time slots (date)
            elif not slot.recurring and slot.date == single_date:
                start_time = parse_time(slot.start_time)
                end_time = parse_time(slot.end_time)
            else:
                continue

            # Generate 30-min interval slots
            current_time = datetime.combine(single_date, start_time)
            end_datetime = datetime.combine(single_date, end_time)

            while current_time + timedelta(minutes=30) <= end_datetime:
                slot_start = current_time.time()
                # Check if already booked
                if not any(a.date == single_date and a.start_time == slot_start for a in appointments):
                    daily_slots.append(slot_start.strftime("%H:%M"))
                current_time += timedelta(minutes=30)

        if daily_slots:
            slots_dict[single_date.strftime("%Y-%m-%d")] = daily_slots

    return slots_dict

