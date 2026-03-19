from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

# Create your models here.

class CustomUser(AbstractUser):
    """Custom User model with role field for role-based authentication"""
    
    class Role(models.TextChoices):
        STUDENT = 'STUDENT', 'Student'
        TPC_ADMIN = 'TPC_ADMIN', 'TPC Admin'
        COMPANY = 'COMPANY', 'Company'
        ALUMNI = 'ALUMNI', 'Alumni'
        LAUNCHPAD_ADMIN = 'LAUNCHPAD_ADMIN', 'LaunchPad Admin'  # 👉 NEW: The System Admin
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text='User role for access control and redirection'
    )
    
    college = models.ForeignKey('CollegePartner', on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    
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
    

class CompanyRequest(models.Model):
    """Stores incoming registration requests from Companies/Recruiters"""
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    company_name = models.CharField(max_length=200)
    company_website = models.URLField(blank=True, null=True)
    contact_name = models.CharField(max_length=150)
    contact_email = models.EmailField(unique=True)
    contact_phone = models.CharField(max_length=15)
    designation = models.CharField(max_length=100, blank=True, null=True)
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    requested_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.company_name} - {self.contact_name} ({self.status})"
    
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
    branch = models.CharField(max_length=100, null=True, blank=True)
    supply = models.IntegerField(default=0, help_text="Number of active supplies/backlogs")
    profile_image = models.ImageField(upload_to='profile_pics/', null=True, blank=True)
    is_blacklisted = models.BooleanField(default=False)

    def __str__(self):
        # Use user's name which should be populated from CSV
        return f"{self.user.first_name} {self.user.last_name} ({self.roll_no or 'No Roll No'})"


class Lab(models.Model):
    """Model to store lab information"""
    name = models.CharField(max_length=50)
    college = models.ForeignKey('CollegePartner', on_delete=models.CASCADE, related_name='labs', null=True, blank=True)
    
    def __str__(self):
        return f"Lab {self.name}"
    
    class Meta:
        ordering = ['name']
        unique_together = [['name', 'college']]


class LabSchedule(models.Model):
    """Model to store lab booking schedules"""
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name='schedules')
    date = models.DateField()
    slot = models.CharField(max_length=50)  # e.g., "09:00-11:00"
    booked_by = models.CharField(max_length=200)  # Username or email of person who booked
    purpose = models.CharField(max_length=500, blank=True, null=True) # Purpose of the booking
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.lab.name} - {self.date} ({self.slot}) - Booked for: {self.purpose or 'No purpose'}"
    
    class Meta:
        # Prevent double booking: each lab can only be booked once per date+slot
        unique_together = [['lab', 'date', 'slot']]
        ordering = ['-date', 'slot']


class LabTimetable(models.Model):
    """Recurring weekly timetable entries for labs (low priority, can be overridden by drive bookings)"""
    DAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
    ]
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name='timetable_entries')
    day_of_week = models.IntegerField(choices=DAY_CHOICES)
    slot = models.CharField(max_length=50)  # e.g., "09:00-11:00"
    subject = models.CharField(max_length=200, blank=True, default='')
    college = models.ForeignKey('CollegePartner', on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        unique_together = [['lab', 'day_of_week', 'slot']]
        ordering = ['day_of_week', 'slot']

    def __str__(self):
        return f"{self.lab.name} - {self.get_day_of_week_display()} ({self.slot}) - {self.subject}"


class PlacementDrive(models.Model):
    """Model to store recruitment drives created by companies"""
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    PLACED_CRITERIA_CHOICES = [
        ('All', 'Send to all'),
        ('Twice', 'Twice their highest LPA'),
        ('Thrice', 'Thrice their highest LPA'),
        ('Custom', 'Custom LPA'),
    ]


    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)  # The company user
    drive_name = models.CharField(max_length=200)
    drive_date = models.DateField()
    position = models.CharField(max_length=200)
    minimum_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    allowed_supplies = models.IntegerField(default=0, help_text="Maximum number of active supplies allowed for eligibility")
    job_description = models.TextField()
    colleges = models.ManyToManyField('CollegePartner', blank=True, related_name='drives')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    
    # New Fields for Placed Student Criteria
    placed_student_criteria = models.CharField(max_length=20, choices=PLACED_CRITERIA_CHOICES, default='All')
    drive_lpa = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Used to calculate twice/thrice criteria")
    custom_lpa_threshold = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Custom LPA max limit for placed students")
    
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


class TrainingSession(models.Model):
    CATEGORY_CHOICES = [
        ('Technical', 'Technical Skills'),
        ('Soft Skills', 'Soft Skills & Communication'),
        ('Aptitude', 'Quantitative & Aptitude'),
        ('Resume', 'Resume Building & Interview Prep'),
        ('Other', 'Other'),
    ]

    topic = models.CharField(max_length=255)
    description = models.TextField()
    trainer_name = models.CharField(max_length=150)
    date = models.DateTimeField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='Technical')
    
    # Optional resources for students
    study_material_link = models.URLField(blank=True, null=True, help_text="Link to PPT, Drive, or recording")
    assessment_link = models.URLField(blank=True, null=True, help_text="Link to Google Form quiz or HackerRank")
    registered_students = models.ManyToManyField('Student', related_name='registered_trainings', blank=True)
    college = models.ForeignKey('CollegePartner', on_delete=models.CASCADE, related_name='training_sessions', null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.topic} - {self.date.strftime('%b %d, %Y')}"


class TrainingFeedback(models.Model):
    session = models.ForeignKey(TrainingSession, on_delete=models.CASCADE, related_name='feedbacks')
    student = models.ForeignKey('Student', on_delete=models.CASCADE, related_name='training_feedbacks')
    
    # 1 to 5 star rating
    rating = models.IntegerField(
        # validators=[MinValueValidator(1), MaxValueValidator(5)] # Uncomment if you imported validators
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Rate from 1 (Poor) to 5 (Excellent)"
    )
    comments = models.TextField(help_text="What did you learn? How can we improve?")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # A student can only submit one feedback per session
        unique_together = ('session', 'student')

    def __str__(self):
        return f"Feedback by {self.student.user.username} for {self.session.topic}"


class Announcement(models.Model):
    title = models.CharField(max_length=255)
    message = models.TextField()
    date_posted = models.DateTimeField(auto_now_add=True)
    college = models.ForeignKey('CollegePartner', on_delete=models.CASCADE, related_name='announcements', null=True, blank=True)

    def __str__(self):
        return self.title


class Branch(models.Model):
    name = models.CharField(max_length=150, help_text="e.g., Computer Science and Engineering")
    code = models.CharField(max_length=15, unique=True, help_text="e.g., CSE")
    is_active = models.BooleanField(default=True, help_text="Uncheck if the college stops offering this course")

    def __str__(self):
        return f"{self.name} ({self.code})"

class PlacementStatistic(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='statistics')
    college = models.ForeignKey('CollegePartner', on_delete=models.CASCADE, related_name='statistics', null=True)
    passing_year = models.IntegerField(help_text="e.g., 2024")
    total_students = models.IntegerField(default=0)
    placed_students = models.IntegerField(default=0)
    highest_package = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="In LPA (e.g., 12.50)")
    average_package = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="In LPA (e.g., 4.50)")

    class Meta:
        unique_together = ('branch', 'passing_year', 'college')

    def __str__(self):
        return f"{self.branch.code} - {self.passing_year}"
        
    @property
    def placement_percentage(self):
        if self.total_students > 0:
            return round((self.placed_students / self.total_students) * 100, 2)
        return 0


class DriveFeedback(models.Model):
    # Assuming your user model is linked to a Student profile, adjust as needed
    student = models.ForeignKey('CustomUser', on_delete=models.CASCADE) 
    drive = models.ForeignKey('PlacementDrive', on_delete=models.CASCADE, related_name='feedbacks')
    rating = models.IntegerField(choices=[(i, f"{i} Stars") for i in range(1, 6)], help_text="1 to 5 rating")
    comments = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # A student can only submit feedback once per drive
        unique_together = ('student', 'drive') 

    def __str__(self):
        return f"Feedback by {self.student.username} for {self.drive.company_name}"
    

class AlumniPost(models.Model):
    author = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='alumni_posts')
    college = models.ForeignKey(CollegePartner, on_delete=models.SET_NULL, null=True, blank=True, related_name='alumni_posts')
    content = models.TextField(help_text="The doubt, question, or advice being shared.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Post by {self.author.username} at {self.created_at}"

class AlumniReply(models.Model):
    post = models.ForeignKey(AlumniPost, on_delete=models.CASCADE, related_name='replies')
    author = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='alumni_replies')
    college = models.ForeignKey(CollegePartner, on_delete=models.SET_NULL, null=True, blank=True, related_name='alumni_replies')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Reply by {self.author.username} on Post #{self.post.id}"
    

class JobOffer(models.Model):
    STATUS_CHOICES = [
        ('Sent', 'Pending Candidate Reply'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='offers')
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='offers')
    position = models.CharField(max_length=200)
    package = models.DecimalField(max_digits=6, decimal_places=2, help_text="Package in LPA")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Sent')
    sent_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Offer: {self.student.user.username} - {self.drive.company_name}"
    
    class Meta:
        ordering = ['-sent_on']


class Message(models.Model):
    """Model to store direct chat messages between Users (Recruiters and TPC Admins)"""
    sender = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField(blank=True, null=True) # 👉 Make this optional
    attachment = models.FileField(upload_to='chat_attachments/', null=True, blank=True) # 👉 NEW FIELD
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp'] 

    def __str__(self):
        return f"From {self.sender.username} to {self.receiver.username}"
    
    
class Notification(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    link = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"




class OTPVerification(models.Model):
    """Temporarily stores OTP codes for password resets"""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='otp_profile')
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now=True)
    
    def is_valid(self):
        # OTP is only valid for 10 minutes (600 seconds)
        return (timezone.now() - self.created_at).total_seconds() < 600

    def __str__(self):
        return f"OTP for {self.user.username}"


class PasswordResetToken(models.Model):
    """Stores secure password-reset tokens sent via email link"""
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name='password_reset_tokens'
    )
    token = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    def is_valid(self):
        """Token is valid for 1 hour and has not been used."""
        if self.is_used:
            return False
        return (timezone.now() - self.created_at).total_seconds() < 3600

    def __str__(self):
        return f"PasswordResetToken for {self.user.username}"