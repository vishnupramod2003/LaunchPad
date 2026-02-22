import os
import django

# 1. Setup Django environment BEFORE importing models
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

# 2. Now it is safe to import models
from pages.models import Lab

def create_labs():
    print("Creating labs...")
    # Create labs 101-110
    created_count = 0
    for i in range(101, 111):
        lab, created = Lab.objects.get_or_create(name=str(i))
        if created:
            print(f"Created Lab {i}")
            created_count += 1
        else:
            print(f"Lab {i} already exists")

    print(f"\nAll labs created successfully!")
    print(f"Total labs in database: {Lab.objects.count()}")

if __name__ == "__main__":
    create_labs()