import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from django.test import RequestFactory
from rest_framework.test import APIRequestFactory

from pages.models import CustomUser, Student
from pages.api_views import LoginAPIView
import json

def debug_login():
    # 1. Create a fresh user with NO student profile
    username = "debug_user_no_profile"
    password = "password123"
    
    if CustomUser.objects.filter(username=username).exists():
        CustomUser.objects.get(username=username).delete()
        print(f"Deleted existing {username}")

    user = CustomUser.objects.create_user(
        username=username,
        password=password,
        role=CustomUser.Role.STUDENT
    )
    print(f"Created user: {username} (Role: {user.role})")
    
    # Verify NO Student profile exists
    print(f"Student profile exists? {Student.objects.filter(user=user).exists()}")

    # 2. Simulate API Call
    factory = APIRequestFactory()
    data = {"username": username, "password": password}
    request = factory.post('/api/v1/login/', data, format='json')
    
    view = LoginAPIView.as_view()
    response = view(request)
    
    print("\nAPI Response Status:", response.status_code)
    print("API Response Data:", response.data)
    
    # 3. Verify Student profile was created
    profile_exists = Student.objects.filter(user=user).exists()
    print(f"\nPost-Login: Student profile exists? {profile_exists}")
    if profile_exists:
        s = Student.objects.get(user=user)
        print(f"Created Profile - Roll No: {s.roll_no}, CGPA: {s.cgpa}")

if __name__ == "__main__":
    try:
        debug_login()
    except Exception as e:
        print(f"\nCRASHED: {e}")
        import traceback
        traceback.print_exc()
