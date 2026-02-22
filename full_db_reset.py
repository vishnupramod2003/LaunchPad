import os
import django
from django.db import connection

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

def full_reset():
    print("WARNING: This will delete ALL data and tables in your database!")
    confirm = input("Type 'yes' to confirm: ")
    
    if confirm != 'yes':
        print("Operation cancelled.")
        return

    print("\nDropping all tables...")
    with connection.cursor() as cursor:
        # This command creates a fresh public schema, effectively dropping all tables
        cursor.execute("DROP SCHEMA public CASCADE;")
        cursor.execute("CREATE SCHEMA public;")
        cursor.execute("GRANT ALL ON SCHEMA public TO public;")
        # Note: 'avnadmin' is usually the default user on Aiven, adjust if different
        # cursor.execute("GRANT ALL ON SCHEMA public TO avnadmin;") 
    
    print("[OK] Database wiped clean.")
    print("\nNext steps:")
    print("1. python manage.py migrate")
    print("2. python create_test_users.py")
    print("3. python add_dummy_placements.py")

if __name__ == "__main__":
    full_reset()