import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'launchpad.settings')
django.setup()

from django.db import connection

def clear_all_migrations():
    """Delete ALL migration records from django_migrations table"""
    
    print("Clearing all migration records...")
    
    with connection.cursor() as cursor:
        # Delete ALL migration records
        cursor.execute("DELETE FROM django_migrations")
        deleted_count = cursor.rowcount
        print(f"[OK] Deleted {deleted_count} migration records from database")
    
    print("\n" + "="*60)
    print("All migration records cleared!")
    print("="*60)
    print("\nNext steps:")
    print("1. Run: .\\venv\\Scripts\\python.exe manage.py migrate")
    print("2. Run: .\\venv\\Scripts\\python.exe add_dummy_placements.py")

if __name__ == "__main__":
    clear_all_migrations()
