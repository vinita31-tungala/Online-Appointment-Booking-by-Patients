# email_utils.py
from flask_mail import Message
from threading import Thread
from extensions import mail
from flask import current_app

def send_async_email(app, msg):
    with app.app_context():
        mail.send(msg)

def send_email_async(subject, recipients, body):
    msg = Message(subject=subject, recipients=recipients, body=body)
    thr = Thread(target=send_async_email, args=(current_app._get_current_object(), msg))
    thr.start()
    return thr

