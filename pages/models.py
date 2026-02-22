from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.

class CustomUser(AbstractUser):
    """Custom User model with role field for role-based authentication"""
    
    class Role(models.TextChoices):
        STUDENT = 'STUDENT', 'Student'
        TPC_ADMIN = 'TPC_ADMIN', 'TPC Admin'
        COMPANY = 'COMPANY', 'Company'
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text='User role for access control and redirection'
    )
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

class CollegeRequest(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    college_name = models.CharField(max_length=200)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=15)
    aicte_number = models.CharField(max_length=50)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    requested_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.college_name} ({self.status})"
    
class CollegePartner(models.Model):
    # Link to the original, approved college request
    college = models.OneToOneField(CollegeRequest, on_delete=models.CASCADE)
    
    # Store the contact details used during this sign-in
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=15)
    
    signed_in_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.college.college_name
    


class Student(models.Model):
    # Link to the custom User model
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, primary_key=True) # Makes user_id the primary key

    # student_id is effectively user_id now.

    # User model already has first_name, last_name, email.
    # We store student-specific info here.
    roll_no = models.CharField(max_length=20, unique=True, null=True, blank=True)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    resume_url = models.URLField(max_length=255, null=True, blank=True) # Increased length
    profile_picture_url = models.URLField(max_length=255, null=True, blank=True) # Increased length

    # Removed branch as it wasn't in the new field list, add back if needed.

    def __str__(self):
        # Use user's name which should be populated from CSV
        return f"{self.user.first_name} {self.user.last_name} ({self.roll_no or 'No Roll No'})"


class Lab(models.Model):
    """Model to store lab information"""
    name = models.CharField(max_length=50, unique=True)
    
    def __str__(self):
        return f"Lab {self.name}"
    
    class Meta:
        ordering = ['name']


class LabSchedule(models.Model):
    """Model to store lab booking schedules"""
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name='schedules')
    date = models.DateField()
    slot = models.CharField(max_length=50)  # e.g., "09:00-11:00"
    booked_by = models.CharField(max_length=200)  # Username or email of person who booked
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.lab.name} - {self.date} ({self.slot}) - Booked by {self.booked_by}"
    
    class Meta:
        # Prevent double booking: each lab can only be booked once per date+slot
        unique_together = [['lab', 'date', 'slot']]
        ordering = ['-date', 'slot']


class PlacementDrive(models.Model):
    """Model to store recruitment drives created by companies"""
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)  # The company user
    drive_name = models.CharField(max_length=200)
    drive_date = models.DateField()
    position = models.CharField(max_length=200)
    minimum_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    job_description = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.drive_name} - {self.user.username} ({self.status})"


class Placement(models.Model):
    """Model to store student placement records"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='placements')
    company_name = models.CharField(max_length=200)
    role = models.CharField(max_length=200)
    package = models.DecimalField(max_digits=6, decimal_places=2, help_text="Package in LPA")
    placed_date = models.DateField()
    profile_image = models.URLField(max_length=500, null=True, blank=True, help_text="Optional override for student profile image")

    def __str__(self):
        return f"{self.student.user.first_name} - {self.company_name} ({self.package} LPA)"

    class Meta:
        ordering = ['-package', '-placed_date']


class JobApplication(models.Model):
    """Model to track which student applied to which drive"""
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'), # Admin approves the application (eligibility check)
        ('Rejected', 'Rejected'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='applications')
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='applications')
    applied_on = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    class Meta:
        # Prevent applying to the same drive twice
        unique_together = ['student', 'drive']
        ordering = ['-applied_on']

    def __str__(self):
        return f"{self.student.user.username} -> {self.drive.drive_name}"
    

class StudentResume(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='resume')
    
    # Career Objective / Summary
    summary = models.TextField(blank=True, help_text="A short bio about yourself.")
    
    # Skills stored as a comma-separated string (e.g. "Python, Java, SQL")
    technical_skills = models.TextField(help_text="List your skills separated by commas.")
    
    # Projects stored as a block of text
    projects = models.TextField(help_text="Describe your key projects here.")
    
    # Education details as a block of text
    education = models.TextField(help_text="Enter your degree, college, and year.")
    
    # Achievements / Certifications
    achievements = models.TextField(blank=True, null=True)
    
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Resume of {self.student.user.first_name}"