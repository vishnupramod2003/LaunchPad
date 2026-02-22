import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model

User = get_user_model()
from pages.models import Student

def test_resume_api():
    print("--- Starting API Verification ---")
    
    # 1. Get or create a test student
    username = 'verify_user'
    password = 'password123'
    try:
        user = User.objects.get(username=username)
        print(f"Found existing user: {username}")
    except User.DoesNotExist:
        user = User.objects.create_user(username=username, password=password, role=User.Role.STUDENT)
        print(f"Created new user: {username}")
        
    # Ensure Student profile exists
    student, created = Student.objects.get_or_create(
        user=user,
        defaults={'roll_no': 'VERIFY_001', 'cgpa': 8.5}
    )
    if created:
        print("Created student profile")
    else:
        print("Found student profile")

    # 2. Get or create Token
    token, _ = Token.objects.get_or_create(user=user)
    print(f"Token: {token.key}")
    
    # 3. Test API using APIClient (bypassing network, testing views directly)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)
    
    response = client.get('/api/v1/resume/')
    
    print(f"Response Status: {response.status_code}")
    print(f"Response Content: {response.content}")
    
    if response.status_code == 200:
        print("\nSUCCESS: API is working correctly with Token Auth.")
    else:
        print("\nFAILURE: API returned non-200 status.")

if __name__ == "__main__":
    test_resume_api()
