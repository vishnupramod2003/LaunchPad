# Script to create test users with different roles
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from pages.models import CustomUser

def create_test_users():
    """Create test users for each role"""
    
    # Create a TPC Admin user
    if not CustomUser.objects.filter(username='tpc_admin').exists():
        tpc_admin = CustomUser.objects.create_user(
            username='tpc_admin',
            email='tpc@example.com',
            password='admin123',
            first_name='TPC',
            last_name='Admin',
            role=CustomUser.Role.TPC_ADMIN
        )
        print("[OK] Created TPC Admin: username='tpc_admin', password='admin123'")
    else:
        print("[SKIP] TPC Admin user already exists")
    
    # Create a Student user
    if not CustomUser.objects.filter(username='student3').exists():
        student = CustomUser.objects.create_user(
            username='student3',
            email='student3@example.com',
            password='password123',
            first_name='AA',
            last_name='BB',
            role=CustomUser.Role.STUDENT
        )
        Student.objects.create(user=student, roll_no='NEW103', cgpa=9.0)
        print("[OK] Created Student: username='student1', password='password123'")
    else:
        print("[SKIP] Student user already exists")
    
    # Create a Company user
    if not CustomUser.objects.filter(username='company_test').exists():
        company = CustomUser.objects.create_user(
            username='company_test',
            email='company@example.com',
            password='company123',
            first_name='Test',
            last_name='Company',
            role=CustomUser.Role.COMPANY
        )
        print("[OK] Created Company: username='company_test', password='company123'")
    else:
        print("[SKIP] Company user already exists")
    
    # Create a superuser
    if not CustomUser.objects.filter(username='admin').exists():
        superuser = CustomUser.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin123',
            role=CustomUser.Role.TPC_ADMIN
        )
        print("[OK] Created Superuser: username='admin', password='admin123'")
    else:
        print("[SKIP] Superuser already exists")
    
    print("\n" + "="*60)
    print("Test users created successfully!")
    print("="*60)
    print("\nYou can now login with:")
    print("  - TPC Admin:  tpc_admin / admin123")
    print("  - Student:    student_test / student123")
    print("  - Company:    company_test / company123")
    print("  - Superuser:  admin / admin123")
    print("\nTest the role-based redirection:")
    print("  1. Start server: .\\venv\\Scripts\\python.exe manage.py runserver")
    print("  2. Go to: http://localhost:8000/login/")
    print("  3. Login with each user and verify redirection")

if __name__ == "__main__":
    create_test_users()
