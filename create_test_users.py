# Script to create test users with different roles
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from pages.models import CustomUser, Student, CollegePartner, CollegeRequest

def create_test_users():
    """Create test users for each role"""
    
    # Create test colleges
    request_obj_1, _ = CollegeRequest.objects.get_or_create(
        college_name="Engineering College A",
        status="Approved",
        defaults={'contact_email': 'admin_a@college_a.edu', 'contact_phone': '1111111111', 'aicte_number': 'AICTE-A'}
    )
    college_a, _ = CollegePartner.objects.get_or_create(
        college=request_obj_1,
        defaults={'contact_email': 'admin_a@college_a.edu', 'contact_phone': '1111111111'}
    )
    
    request_obj_2, _ = CollegeRequest.objects.get_or_create(
        college_name="Science College B",
        status="Approved",
        defaults={'contact_email': 'admin_b@college_b.edu', 'contact_phone': '2222222222', 'aicte_number': 'AICTE-B'}
    )
    college_b, _ = CollegePartner.objects.get_or_create(
        college=request_obj_2,
        defaults={'contact_email': 'admin_b@college_b.edu', 'contact_phone': '2222222222'}
    )

    # Create TPC Admin 1 (College A)
    if not CustomUser.objects.filter(username='tpc_admin').exists():
        tpc_admin = CustomUser.objects.create_user(
            username='tpc_admin',
            email='tpc@college_a.edu',
            password='admin123',
            first_name='TPC',
            last_name='Admin A',
            role=CustomUser.Role.TPC_ADMIN,
            college=college_a
        )
        print("[OK] Created TPC Admin A: username='tpc_admin', password='admin123'")
    else:
        tpc_admin = CustomUser.objects.get(username='tpc_admin')
        if not tpc_admin.college:
            tpc_admin.college = college_a
            tpc_admin.save()
        print("[SKIP] TPC Admin A user already exists")
        
    # Create TPC Admin 2 (College B)
    if not CustomUser.objects.filter(username='tpc_admin_b').exists():
        tpc_admin_b = CustomUser.objects.create_user(
            username='tpc_admin_b',
            email='tpc@college_b.edu',
            password='admin123',
            first_name='TPC',
            last_name='Admin B',
            role=CustomUser.Role.TPC_ADMIN,
            college=college_b
        )
        print("[OK] Created TPC Admin B: username='tpc_admin_b', password='admin123'")
    else:
        tpc_admin_b = CustomUser.objects.get(username='tpc_admin_b')
        if not tpc_admin_b.college:
            tpc_admin_b.college = college_b
            tpc_admin_b.save()
        print("[SKIP] TPC Admin B user already exists")
    
    # Create a Student user (College A)
    if not CustomUser.objects.filter(username='student_test').exists():
        student = CustomUser.objects.create_user(
            username='student_test',
            email='student@college_a.edu',
            password='student123',
            first_name='Test',
            last_name='Student',
            role=CustomUser.Role.STUDENT,
            college=college_a
        )
        Student.objects.create(user=student, roll_no='NEW103', cgpa=9.0)
        print("[OK] Created Student: username='student_test', password='student123'")
    else:
        student = CustomUser.objects.get(username='student_test')
        if not student.college:
            student.college = college_a
            student.save()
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
    print("  - TPC Admin A: tpc_admin / admin123")
    print("  - TPC Admin B: tpc_admin_b / admin123")
    print("  - Student:    student_test / student123")
    print("  - Company:    company_test / company123")
    print("  - Superuser:  admin / admin123")
    print("\nTest the role-based redirection:")
    print("  1. Start server: .\\venv\\Scripts\\python.exe manage.py runserver")
    print("  2. Go to: http://localhost:8000/login/")
    print("  3. Login with each TPC admin and verify the student isolation works!")

if __name__ == "__main__":
    create_test_users()
