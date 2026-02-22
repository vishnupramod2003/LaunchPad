
import os
import django
from datetime import date
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from pages.models import Student, Placement, CustomUser

def create_dummy_data():
    print("Creating dummy placement data...")
    
    # Sample placement data
    # Each tuple: (username, first_name, last_name, roll_no, package, company, role)
    students_data = [
        ("john_doe", "John", "Doe", "CS2024001", "28.5", "Google", "Software Engineer"),
        ("jane_smith", "Jane", "Smith", "CS2024002", "24.0", "Amazon", "SDE I"),
        ("mike_ross", "Mike", "Ross", "ME2024001", "12.5", "Tata Motors", "Graduate Trainee"),
        ("rachel_green", "Rachel", "Green", "IT2024001", "32.0", "Microsoft", "Software Developer"),
        ("ross_geller", "Ross", "Geller", "CS2024003", "18.0", "Infosys", "Specialist Programmer"),
        ("monica_bing", "Monica", "Bing", "ECE2024001", "22.0", "Intel", "Hardware Engineer"),
        ("chandler_bing", "Chandler", "Bing", "IT2024002", "26.0", "Adobe", "Frontend Developer"),
        ("phoebe_buffay", "Phoebe", "Buffay", "CS2024004", "30.0", "Netflix", "Data Scientist"),
        ("joey_tribbiani", "Joey", "Tribbiani", "ME2024002", "15.5", "Tesla", "Mechanical Engineer"),
        ("harry_potter", "Harry", "Potter", "CS2024005", "35.0", "Apple", "iOS Developer"),
        ("hermione_granger", "Hermione", "Granger", "CS2024006", "38.5", "Meta", "Machine Learning Engineer"),
        ("ron_weasley", "Ron", "Weasley", "IT2024003", "20.0", "Wipro", "System Analyst"),
        ("arjun_sharma", "Arjun", "Sharma", "CS2024007", "27.0", "TCS", "Software Engineer"),
        ("priya_patel", "Priya", "Patel", "ECE2024002", "21.5", "Salesforce", "Cloud Engineer"),
        ("rahul_verma", "Rahul", "Verma", "CS2024008", "29.5", "Google", "Backend Developer"),
    ]

    created_count = 0
    for username, first, last, roll_no, package, company, role in students_data:
        try:
            # Check if user already exists
            user = CustomUser.objects.filter(username=username).first()
            
            if not user:
                # Create user if doesn't exist
                user = CustomUser.objects.create_user(
                    username=username,
                    first_name=first,
                    last_name=last,
                    email=f"{username}@example.com",
                    password='password123',
                    role=CustomUser.Role.STUDENT
                )
                print(f"Created user: {username}")
            else:
                print(f"User {username} already exists, using existing user")

            # Check if student record exists
            student = Student.objects.filter(user=user).first()
            if not student:
                student = Student.objects.create(
                    user=user,
                    roll_no=roll_no,
                    cgpa=8.5
                )
                print(f"Created student record for {username}")
            
            # Create or update Placement
            placement, created = Placement.objects.get_or_create(
                student=student,
                company_name=company,
                defaults={
                    'role': role,
                    'package': Decimal(package),
                    'placed_date': date.today(),
                    'profile_image': f"https://ui-avatars.com/api/?name={first}+{last}&background=random&color=fff"
                }
            )
            
            if created:
                print(f"✓ Created placement: {first} {last} at {company} - {package} LPA")
                created_count += 1
            else:
                print(f"  Placement already exists for {first} at {company}")
                
        except Exception as e:
            print(f"✗ Error creating placement for {username}: {e}")
    
    print(f"\n{'='*60}")
    print(f"Summary: Created {created_count} new placement records")
    print(f"{'='*60}")

if __name__ == "__main__":
    create_dummy_data()
