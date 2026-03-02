# Script to add specific lab records with custom IDs
import django
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from pages.models import Lab, CollegePartner

# Delete existing labs if you want to start fresh
# Lab.objects.all().delete()

# Get the first college partner to assign labs to
college = CollegePartner.objects.first()
if college:
    print(f"Assigning labs to college: {college}")
else:
    print("No CollegePartner found. Labs will be created without a college.")

# Create labs with specific IDs
# Note: Django auto-generates IDs, but we can set them explicitly

# Lab 1: cs-lab
lab1, created1 = Lab.objects.get_or_create(
    id=1,
    defaults={'name': 'cs-lab', 'college': college}
)
if created1:
    print("Created Lab ID 1: cs-lab")
else:
    # Update if already exists
    lab1.name = 'cs-lab'
    if college and not lab1.college:
        lab1.college = college
    lab1.save()
    print("Updated Lab ID 1: cs-lab")

# Lab 2: tequip-llab
lab2, created2 = Lab.objects.get_or_create(
    id=2,
    defaults={'name': 'tequip-llab', 'college': college}
)
if created2:
    print("Created Lab ID 2: tequip-llab")
else:
    # Update if already exists
    lab2.name = 'tequip-llab'
    if college and not lab2.college:
        lab2.college = college
    lab2.save()
    print("Updated Lab ID 2: tequip-llab")

print(f"\nTotal labs in database: {Lab.objects.count()}")
print("\nAll labs:")
for lab in Lab.objects.all().order_by('id'):
    college_name = lab.college.college.college_name if lab.college else "None"
    print(f"  ID {lab.id}: {lab.name} (College: {college_name})")
