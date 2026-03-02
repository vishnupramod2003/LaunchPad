from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CollegeRequest, CollegePartner, Student, Lab, LabSchedule, CustomUser, PlacementDrive
from .models import TrainingSession, TrainingFeedback
from .models import Announcement
from .models import Branch, PlacementStatistic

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
    list_display = ['id', 'name', 'college']
    list_filter = ['college']
    search_fields = ['name', 'college__college__college_name']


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


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = ('topic', 'trainer_name', 'date', 'category')
    list_filter = ('category', 'date')
    search_fields = ('topic', 'trainer_name')

@admin.register(TrainingFeedback)
class TrainingFeedbackAdmin(admin.ModelAdmin):
    list_display = ('session', 'student', 'rating', 'submitted_at')
    list_filter = ('rating', 'session')


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'date_posted', 'college')
    list_filter = ('college',)
    ordering = ('-date_posted',)


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_active')
    search_fields = ('code', 'name')

@admin.register(PlacementStatistic)
class PlacementStatisticAdmin(admin.ModelAdmin):
    list_display = ('branch', 'passing_year', 'total_students', 'placed_students')
    list_filter = ('passing_year', 'branch')

from .models import Notification
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('user__username', 'title', 'message')

