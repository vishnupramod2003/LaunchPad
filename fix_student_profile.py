import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from pages.models import CustomUser, Student

def fix_profile():
    print("Checking student_test profile...")
    
    try:
        # Get the user
        user = CustomUser.objects.get(username='student_test')
        
        # Check if the Student profile exists
        if hasattr(user, 'student'):
            print("✅ Profile already exists. No action needed.")
        else:
            # Create the missing profile
            Student.objects.create(
                user=user,
                roll_no='TEST-001',
                cgpa=8.5,  # Giving them a good CGPA so they can apply to jobs
                resume_url='https://example.com/resume.pdf'
            )
            print("✅ Success: Created missing Student Profile for 'student_test'")
            
    except CustomUser.DoesNotExist:
        print("❌ Error: User 'student_test' does not exist. Run create_test_users.py first.")

if __name__ == "__main__":
    fix_profile()