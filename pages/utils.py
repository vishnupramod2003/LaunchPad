import threading
from django.core.mail import send_mail as django_send_mail, send_mass_mail as django_send_mass_mail

def _send_mail_thread(subject, message, from_email, recipient_list, **kwargs):
    try:
        django_send_mail(subject, message, from_email, recipient_list, **kwargs)
    except Exception as e:
        print(f"Failed to send async email to {recipient_list}: {e}")

def send_mail_async(subject, message, from_email, recipient_list, **kwargs):
    """
    Sends an email asynchronously using a background thread so the HTTP 
    response isn't blocked.
    """
    thread = threading.Thread(
        target=_send_mail_thread,
        args=(subject, message, from_email, recipient_list),
        kwargs=kwargs,
        daemon=True
    )
    thread.start()

def _send_mass_mail_thread(datatuple, **kwargs):
    try:
        django_send_mass_mail(datatuple, **kwargs)
    except Exception as e:
        print(f"Failed to send async mass mail: {e}")

def send_mass_mail_async(datatuple, **kwargs):
    """
    Sends mass emails asynchronously using a background thread so the HTTP
    response isn't blocked.
    """
    thread = threading.Thread(
        target=_send_mass_mail_thread,
        args=(datatuple,),
        kwargs=kwargs,
        daemon=True
    )
    thread.start()
