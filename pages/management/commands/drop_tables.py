# Management command to drop all tables
from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Drop all tables in the database'

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            # Get all table names
            cursor.execute("""
                SELECT tablename FROM pg_tables 
                WHERE schemaname = 'public'
            """)
            tables = cursor.fetchall()
            
            # Drop each table
            for table in tables:
                table_name = table[0]
                self.stdout.write(f"Dropping table: {table_name}")
                cursor.execute(f'DROP TABLE IF EXISTS "{table_name}" CASCADE')
            
            self.stdout.write(self.style.SUCCESS('All tables dropped successfully!'))
