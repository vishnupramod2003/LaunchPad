from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CollegeRequest, CollegePartner, Student, Lab, LabSchedule, CustomUser, PlacementDrive

# Register your models here.

# Register CustomUser with enhanced admin interface
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'first_name', 'last_name', 'is_staff']
    list_filter = ['role', 'is_staff', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    # Add role to the fieldsets
    fieldsets = UserAdmin.fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )
    
    # Add role to add_fieldsets (when creating new user)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )

# This makes the CollegeRequest model visible in the admin
admin.site.register(CollegeRequest)
admin.site.register(CollegePartner)
admin.site.register(Student)


@admin.register(Lab)
class LabAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']
    search_fields = ['name']


@admin.register(LabSchedule)
class LabScheduleAdmin(admin.ModelAdmin):
    list_display = ['lab', 'date', 'slot', 'booked_by', 'created_at']
    list_filter = ['date', 'lab']
    search_fields = ['booked_by', 'lab__name']
    date_hierarchy = 'date'


@admin.register(PlacementDrive)
class PlacementDriveAdmin(admin.ModelAdmin):
    list_display = ['drive_name', 'user', 'position', 'drive_date', 'status', 'created_at']
    list_filter = ['status', 'drive_date', 'created_at']
    search_fields = ['drive_name', 'position', 'user__username', 'user__email']
    date_hierarchy = 'drive_date'
    readonly_fields = ['created_at', 'updated_at']
