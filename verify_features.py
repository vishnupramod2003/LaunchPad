import os
import django
from django.test import Client

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from pages.models import CustomUser, PlacementDrive, Student, TrainingSession
from django.core import mail

def verify_features():
    client = Client()
    
    # 1. Login as TPC Admin
    admin_user = CustomUser.objects.get(username='tpc_admin')
    client.force_login(admin_user)
    
    # 2. Test manage_training view (GET)
    response = client.get('/manage-training/')
    print(f"GET /manage-training/ status code: {response.status_code}")
    
    # 3. Test manage_training view (POST - create session)
    mail.outbox = [] # Clear outbox
    response = client.post('/manage-training/', {
        'topic': 'Test Training Topic',
        'category': 'Technical',
        'trainer_name': 'Test Trainer',
        'date': '2026-03-01T10:00',
        'description': 'Test description',
    })
    
    print(f"POST /manage-training/ status code: {response.status_code}")
    sessions_count = TrainingSession.objects.filter(topic='Test Training Topic').count()
    print(f"Training session created: {sessions_count > 0}")
    print(f"Emails sent out for training: {len(mail.outbox)}")
    
    if len(mail.outbox) > 0:
        print(f"Sample Email Subject: {mail.outbox[0].subject}")
        print(f"Sample Email To: {mail.outbox[0].to}")

if __name__ == '__main__':
    verify_features()
