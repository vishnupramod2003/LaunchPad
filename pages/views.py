from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout, authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.db import transaction, IntegrityError
from .utils import send_mail_async as send_mail, send_mass_mail_async as send_mass_mail
from django.conf import settings
from django.http import HttpResponse, FileResponse, JsonResponse
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.db.models import Avg, Max, Sum, Q
from django.views.decorators.http import require_http_methods
from .models import JobOffer
from .models import (
    CustomUser, Student, CollegePartner, PlacementDrive, 
    JobApplication, StudentResume, TrainingSession, 
    TrainingFeedback, Announcement, Branch, PlacementStatistic, 
    DriveFeedback, AlumniPost, AlumniReply, Notification,
    CollegeRequest, CompanyRequest, OTPVerification
)

import io
import csv
import json
import pandas as pd
from textwrap import wrap

# ReportLab Imports
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

# App-specific Imports
from .models import (
    CustomUser, Student, CollegePartner, PlacementDrive, 
    JobApplication, StudentResume, TrainingSession, 
    TrainingFeedback, Announcement, Branch, PlacementStatistic, 
    DriveFeedback, AlumniPost, AlumniReply, Notification
)
from .forms import (
    CollegeRequestForm, CollegePartnerForm, ResumeForm, 
    StudentDataUploadForm, PlacementDriveForm, TrainingSessionForm, 
    AnnouncementForm
)
from .decorators import role_required, tpc_admin_required, student_required, company_required
from django.http import JsonResponse
from django.db.models import Q
import json
from .models import Message, CustomUser
import random
from django.contrib.auth import update_session_auth_hash

# Create your views here.


def landing_view(request):
    return render(request, 'pages/sample22.html')



def college_partner_view(request):
    if request.method == 'POST':
        form = CollegePartnerForm(request.POST)
        if form.is_valid():
            college_object = form.cleaned_data.get('college')

            # Manually handle the "get or create" logic
            partner, created = CollegePartner.objects.get_or_create(
                college=college_object,
                defaults={
                    'contact_email': form.cleaned_data.get('contact_email'),
                    'contact_phone': form.cleaned_data.get('contact_phone'),
                }
            )
            
            if created:
                message = f'Thank you for partnering with us, {college_object.college_name}!'
            else:
                message = f'Welcome back, {college_object.college_name}!'

            messages.success(request, message)
            return redirect('tpc-admin')
    else:
        form = CollegePartnerForm()

    return render(request, 'pages/college-partner.html', {'form': form})

# pages/views.py



def college_request_view(request):
    if request.method == 'POST':
        form = CollegeRequestForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your request has been submitted successfully!')
            return redirect('landing')
    else:
        form = CollegeRequestForm()
    
    # If the form is invalid, it will be re-rendered with error messages
    return render(request, 'pages/college-request.html', {'form': form})

def company_request_view(request):
    """Catches the public company registration form and saves it as Pending"""
    if request.method == 'POST':
        company_name = request.POST.get('company_name')
        company_website = request.POST.get('company_website')
        contact_name = request.POST.get('contact_name')
        contact_email = request.POST.get('contact_email')
        contact_phone = request.POST.get('contact_phone')
        designation = request.POST.get('designation')
        
        # Prevent duplicate requests
        if CompanyRequest.objects.filter(contact_email=contact_email).exists():
            messages.warning(request, "A request from this email already exists.")
            return redirect('company-request')

        CompanyRequest.objects.create(
            company_name=company_name,
            company_website=company_website,
            contact_name=contact_name,
            contact_email=contact_email,
            contact_phone=contact_phone,
            designation=designation
        )
        messages.success(request, 'Your registration request has been submitted successfully! We will contact you soon.')
        return redirect('landing')
        
    return render(request, 'pages/company-request.html')

@company_required
def company8_view(request):
    # --- 1. Handle Form Submission (POST) ---
    if request.method == 'POST':
        form = PlacementDriveForm(request.POST)
        if form.is_valid():
            drive = form.save(commit=False)
            drive.user = request.user  # Link drive to the logged-in company
            drive.save()
            # Save selected colleges (M2M relationship)
            college_ids = request.POST.getlist('colleges')
            if college_ids:
                drive.colleges.set(college_ids)
                
                # --- NEW: Create Notifications for TPC Admins ---
                from .models import Notification
                tpc_admins = CustomUser.objects.filter(role='TPC_ADMIN', college__id__in=college_ids)
                notifications = []
                for admin in tpc_admins:
                    notifications.append(
                        Notification(
                            user=admin,
                            title="New Placement Drive Request",
                            message=f"{request.user.username} has sent a new placement drive request for {drive.position}.",
                            link="/tpc-admin/"
                        )
                    )
                if notifications:
                    Notification.objects.bulk_create(notifications)

            messages.success(request, "Recruitment Drive Created Successfully!")
            return redirect('company8')  # Refresh page to prevent duplicate submission
        else:
            messages.error(request, "Error creating drive. Please check the fields.")
    
    # --- 2. Handle Page Load (GET) ---
    else:
        form = PlacementDriveForm() # Create empty form

    # --- 3. Fetch Data for Dashboard ---
    drives = PlacementDrive.objects.filter(user=request.user).order_by('-created_at').prefetch_related('colleges')
    
    # Fetch Candidates (Approved applications for this company's drives)
    candidates = JobApplication.objects.filter(
        drive__user=request.user, 
        status='Approved'
    ).select_related('student__user', 'drive', 'student').prefetch_related('student__resume')

    # Fetch all colleges for the college selector
    all_colleges = CollegePartner.objects.select_related('college').all()
    
    all_colleges_json = [
        {'id': cp.id, 'name': cp.college.college_name} 
        for cp in all_colleges
    ]

    # Fetch the Job Offers to display in the tracking section
    offers = JobOffer.objects.filter(
        drive__user=request.user
    ).select_related('student__user', 'drive').order_by('-sent_on')

    # 👉 NEW: Fetch all TPC Admins for the Communication Tab
    tpc_admins = CustomUser.objects.filter(role='TPC_ADMIN').select_related('college__college')

    # --- College-wise Statistics ---
    # Group applications and offers by college for this company's drives
    college_stats_map = {}

    # All applications for this company's drives (any status = applied)
    all_applications = JobApplication.objects.filter(
        drive__user=request.user
    ).select_related('student__user__college')

    for app in all_applications:
        try:
            college_name = app.student.user.college.college.college_name
        except Exception:
            college_name = 'Unknown'
        if college_name not in college_stats_map:
            college_stats_map[college_name] = {'applications': 0, 'shortlisted': 0, 'offers': 0}
        college_stats_map[college_name]['applications'] += 1
        if app.status == 'Approved':
            college_stats_map[college_name]['shortlisted'] += 1

    # Offers per college
    for offer in offers:
        try:
            college_name = offer.student.user.college.college.college_name
        except Exception:
            college_name = 'Unknown'
        if college_name not in college_stats_map:
            college_stats_map[college_name] = {'applications': 0, 'shortlisted': 0, 'offers': 0}
        college_stats_map[college_name]['offers'] += 1

    # Build final list with acceptance rate
    college_stats = []
    for college_name, stats in college_stats_map.items():
        shortlisted = stats['shortlisted']
        offers_count = stats['offers']
        acceptance_rate = round((offers_count / shortlisted * 100), 1) if shortlisted > 0 else 0
        college_stats.append({
            'name': college_name,
            'applications': stats['applications'],
            'shortlisted': shortlisted,
            'offers': offers_count,
            'acceptance_rate': acceptance_rate,
        })

    # --- 4. Render Template ---
    context = {
        'form': form,
        'drives': drives,
        'candidates': candidates,
        'all_colleges': all_colleges,
        'all_colleges_json': all_colleges_json,
        'offers': offers,
        'tpc_admins': tpc_admins,
        'college_stats': college_stats,
    }
    return render(request, 'pages/company8.html', context)


@tpc_admin_required
def job_listings_view(request):
    # Only show drives that target this TPC admin's college
    drives = PlacementDrive.objects.filter(
        colleges=request.user.college
    ).order_by('-created_at').distinct()
    return render(request, 'pages/job-listings.html', {'drives': drives})

@tpc_admin_required
def lab_management_view(request):
    return render(request, 'pages/lab-management.html')


@tpc_admin_required
def manage_students_view(request):
    upload_form = StudentDataUploadForm()

    if request.method == 'POST':
        action = request.POST.get('action')

        # =========================================================
        # LOGIC 1: SINGLE STUDENT ADDITION (From Modal)
        # =========================================================
        if action == 'add_single':
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            email = request.POST.get('email', '').strip()
            roll_no = request.POST.get('roll_no', '').strip()
            branch = request.POST.get('branch', '').strip()
            cgpa = request.POST.get('cgpa')

            # 1. Validation Check
            if CustomUser.objects.filter(email=email).exists() or Student.objects.filter(roll_no=roll_no).exists():
                messages.error(request, f"Failed: A student with the email '{email}' or roll number '{roll_no}' already exists.")
            else:
                try:
                    with transaction.atomic():
                        # 2. Generate secure credentials
                        temp_password = get_random_string(length=10)
                        username = roll_no  # Using Roll Number as their login Username

                        # 3. Create the Base User
                        user = CustomUser.objects.create_user(
                            username=username,
                            email=email,
                            password=temp_password,
                            first_name=first_name,
                            last_name=last_name,
                            role=CustomUser.Role.STUDENT,
                            college=request.user.college # Lock them to this TPC Admin's college
                        )
                        
                        try:
                            supply = int(request.POST.get('supply', 0))
                        except ValueError:
                            supply = 0

                        # 4. Create the Student Profile
                        Student.objects.create(
                            user=user,
                            roll_no=roll_no,
                            branch=branch,
                            cgpa=cgpa,
                            supply=supply
                        )

                        # 5. Send Welcome Email
                        subject = 'Welcome to LaunchPad!'
                        message = f"Hi {first_name},\n\nYour account for the LaunchPad placement platform has been manually created by your TPC Admin.\n\nYou can log in using the following credentials:\nUsername: {username}\nPassword: {temp_password}\n\nPlease log in and change your password immediately.\n\nWelcome aboard!\nThe LaunchPad Team"
                        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)

                        messages.success(request, f"Success! Account for {first_name} {last_name} created and credentials emailed.")
                except Exception as e:
                    messages.error(request, f"An unexpected error occurred: {e}")
            
            return redirect('manage-students')

        # =========================================================
        # LOGIC 2: BULK CSV UPLOAD (Existing logic)
        # =========================================================
        else:
            upload_form = StudentDataUploadForm(request.POST, request.FILES)
            if upload_form.is_valid():
                csv_file = request.FILES['file']
                try:
                    data_set = csv_file.read().decode('utf-8-sig')
                    io_string = io.StringIO(data_set)
                    next(io_string) # Skip header
                    reader = csv.reader(io_string, delimiter=',', quotechar='"')
                    
                    created_count = 0
                    errors = []

                    for i, row in enumerate(reader):
                        # --- Keep track of the plain text password ---
                        plain_password = None # Initialize
                        try:
                            user_id = row[6] # Username
                            first_name = row[1]
                            last_name = row[2]
                            email = row[8]
                            plain_password = row[7] # Store the password from CSV
                            roll_no = row[9]
                            cgpa = row[3] if row[3] else None
                            resume_url = row[4] if row[4] else None
                            profile_picture_url = row[5] if row[5] else None
                            branch = row[10] if len(row) > 10 and row[10] else None
                            try:
                                supply_val = row[11].strip() if len(row) > 11 else '0'
                                supply = int(supply_val) if supply_val.isdigit() else 0
                            except Exception:
                                supply = 0

                            with transaction.atomic():
                                user = CustomUser.objects.create_user(
                                    username=user_id,
                                    email=email,
                                    password=plain_password, # Use the password here
                                    first_name=first_name,
                                    last_name=last_name,
                                    role=CustomUser.Role.STUDENT,  # Set role to STUDENT
                                    college=request.user.college  # Assign to same college as TPC Admin
                                )
                                Student.objects.create(
                                    user=user,
                                    roll_no=roll_no,
                                    cgpa=cgpa,
                                    resume_url=resume_url,
                                    profile_picture_url=profile_picture_url,
                                    branch=branch,
                                    supply=supply
                                )
                            
                            # --- Send the confirmation email ---
                            subject = 'Welcome to LaunchPad!'
                            message = f"""Hi {first_name},

Your account for the LaunchPad placement platform has been created.

You can log in using the following credentials:
Username: {user_id}
Password: {plain_password}

Please log in and consider changing your password soon.

Welcome aboard!
The LaunchPad Team"""
                            
                            from_email = 'noreply@launchpad.com' # Or your desired sender address
                            recipient_list = [email]

                            send_mail(subject, message, from_email, recipient_list, fail_silently=False)
                            
                            created_count += 1

                        except IntegrityError as e:
                             errors.append(f"Row {i+2}: Error creating user '{user_id}'. Likely duplicate username or email. ({e})")
                        except IndexError:
                            errors.append(f"Row {i+2}: Incorrect number of columns.")
                        except ValueError as e:
                             errors.append(f"Row {i+2}: Invalid data format (e.g., CGPA). ({e})")
                        except Exception as e:
                            errors.append(f"Row {i+2}: An unexpected error occurred: {e}")

                    if errors:
                        for error in errors:
                            messages.warning(request, error)
                    if created_count > 0:
                        messages.success(request, f"Successfully created {created_count} student accounts!")

                except Exception as e:
                    messages.error(request, f"Error reading or processing CSV file: {e}")
            
            return redirect('manage-students')

    # --- GET REQUEST LOGIC (Displaying the page) ---
    students = Student.objects.filter(user__college=request.user.college).select_related('user').prefetch_related('resume')

    # --- Real Stats for the stat cards ---
    from django.db.models import Avg, Count
    from django.utils import timezone as tz

    total_students = students.count()

    avg_cgpa_result = students.aggregate(avg=Avg('cgpa'))
    avg_cgpa = round(avg_cgpa_result['avg'], 1) if avg_cgpa_result['avg'] else 0

    branch_count = students.exclude(branch__isnull=True).exclude(branch='').values('branch').distinct().count()

    today = tz.localdate()
    updated_today = students.filter(user__date_joined__date=today).count()

    context = {
        'students': students,
        'upload_form': upload_form,
        'total_students': total_students,
        'avg_cgpa': avg_cgpa,
        'branch_count': branch_count,
        'updated_today': updated_today,
    }
    return render(request, 'pages/manage-students.html', context)

@tpc_admin_required
def placement_applications_view(request):
    # Fetch all applications, ordered by newest first, filtered by college
    applications = JobApplication.objects.filter(student__user__college=request.user.college).select_related('student__user', 'drive')
    
    context = {
        'applications': applications
    }
    return render(request, 'pages/placement-applications.html', context)

@login_required
@student_required
def student_dashboard_view(request):
    # Fetch approved drives that target the student's college and where the student is eligible
    try:
        from django.db.models import Max
        student_profile = request.user.student
        
        # Calculate highest LPA considering both finalized placements and accepted job offers
        placement_max = student_profile.placements.aggregate(max_lpa=Max('package'))['max_lpa'] or 0
        offer_max = student_profile.offers.filter(status='Accepted').aggregate(max_lpa=Max('package'))['max_lpa'] or 0
        highest_lpa = float(max(placement_max, offer_max))

        base_approved_drives = PlacementDrive.objects.filter(
            status='Approved', colleges=request.user.college,
            allowed_supplies__gte=student_profile.supply
        ).filter(
            Q(minimum_cgpa__isnull=True) | Q(minimum_cgpa__lte=student_profile.cgpa)
        ).order_by('-created_at').distinct()
        
        if highest_lpa > 0:
            applied_drive_ids = student_profile.applications.values_list('drive_id', flat=True)
            valid_drives = []
            for drive in base_approved_drives:
                # Bypassing criteria if already applied
                if drive.id in applied_drive_ids:
                    valid_drives.append(drive.id)
                elif drive.placed_student_criteria == 'All':
                    valid_drives.append(drive.id)
                elif drive.placed_student_criteria == 'Twice' and drive.drive_lpa:
                    if float(drive.drive_lpa) >= float(highest_lpa) * 2:
                        valid_drives.append(drive.id)
                elif drive.placed_student_criteria == 'Thrice' and drive.drive_lpa:
                    if float(drive.drive_lpa) >= float(highest_lpa) * 3:
                        valid_drives.append(drive.id)
                elif drive.placed_student_criteria == 'Custom' and drive.custom_lpa_threshold:
                    if float(highest_lpa) <= float(drive.custom_lpa_threshold):
                        valid_drives.append(drive.id)
            approved_drives = base_approved_drives.filter(id__in=valid_drives).order_by('-created_at')
        else:
            approved_drives = base_approved_drives

    except Exception:
        approved_drives = PlacementDrive.objects.none()
    
    # Fetch the 5 most recent announcements for the student's college
    recent_announcements = Announcement.objects.filter(college=request.user.college).order_by('-date_posted')[:5]

    # Fetch job offers for this specific student
    try:
        student_profile = request.user.student
        my_offers = JobOffer.objects.filter(student=student_profile).select_related('drive', 'drive__user').order_by('-sent_on')
        print(f"DEBUG: Found {my_offers.count()} Job Offers for this student.")
    except Exception as e:
        print(f"DEBUG ERROR fetching profile/offers: {e}")
        my_offers = None
        
    print(f"{'='*50}\n")

    # Drives the student has not yet applied to (upcoming tasks)
    today = timezone.now().date()
    try:
        applied_drive_ids = student_profile.applications.values_list('drive_id', flat=True)
        unapplied_drives = approved_drives.filter(drive_date__gte=today).exclude(id__in=applied_drive_ids).order_by('drive_date')[:5]
    except Exception:
        unapplied_drives = []

    context = {
        'drives': approved_drives,
        'announcements': recent_announcements,
        'announcement_count': recent_announcements.count(),
        'my_offers': my_offers,
        'unapplied_drives': unapplied_drives,
        'applied_drive_ids': applied_drive_ids,
        'today': today,
    }
    
    return render(request, 'pages/studentdashboard.html', context)


@login_required
@student_required
def student_offer_action(request, offer_id, action):
    """Handles the student clicking Accept or Reject on an offer and notifies the company"""
    if request.method == 'POST':
        # Ensure the offer belongs to the logged-in student (Security check!)
        offer = get_object_or_404(JobOffer, id=offer_id, student=request.user.student)
        
        # Grab details for the email
        student_name = offer.student.user.get_full_name() or offer.student.user.username
        company_email = offer.drive.user.email
        company_name = offer.drive.user.username
        
        if action == 'accept':
            offer.status = 'Accepted'
            messages.success(request, f"Congratulations! You have officially accepted the offer for {offer.position} at {company_name} 🎉")
            
            # --- Formulate Accept Email ---
            subject = f"✅ Offer Accepted: {student_name} ({offer.position})"
            message = f"Hello {company_name},\n\nGreat news! {student_name} has ACCEPTED your job offer for the {offer.position} position (Package: ₹{offer.package} LPA) from the {offer.drive.drive_name} drive.\n\nYou can view the updated status in your LaunchPad Recruiter Dashboard.\n\nBest regards,\nThe LaunchPad Team"
            
        elif action == 'reject':
            offer.status = 'Rejected'
            messages.info(request, f"You have politely declined the offer from {company_name}.")
            
            # --- Formulate Reject Email ---
            subject = f"❌ Offer Declined: {student_name} ({offer.position})"
            message = f"Hello {company_name},\n\nWe wanted to inform you that {student_name} has DECLINED your job offer for the {offer.position} position from the {offer.drive.drive_name} drive.\n\nYou can view the updated status in your LaunchPad Recruiter Dashboard.\n\nBest regards,\nThe LaunchPad Team"
            
        offer.save()
        
        # --- In-App Notification to Company ---
        Notification.objects.create(
            user=offer.drive.user,
            title=f"Offer {offer.status}: {student_name}",
            message=f"{student_name} has {offer.status.upper()} your job offer for {offer.position}.",
            link="/company8/"
        )
        
        # --- Send the Email to the Company ---
        if company_email:
            try:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [company_email],
                    fail_silently=True, # Set to True so if the email fails, it doesn't crash the student's dashboard
                )
            except Exception as e:
                print(f"Error sending offer notification email to company: {e}")
        
    return redirect('student-dashboard')


@student_required
def manage_resumes_view(request):
    """View for managing student resumes"""
    return render(request, 'pages/manage_resumes.html')

@student_required
def manage_documents_view(request):
    """View for managing student documents"""
    return render(request, 'pages/manage_documents.html')

@student_required
def manage_certifications_view(request):
    """View for managing student certifications"""
    return render(request, 'pages/manage_certifications.html')

@student_required
def manage_gradecards_view(request):
    """View for managing student grade cards"""
    return render(request, 'pages/manage_gradecards.html')

@login_required
@tpc_admin_required
def tpc_admin_view(request):
    # --- 1. Existing Logic: Pending drives for this TPC admin's college ---
    pending_drives = PlacementDrive.objects.filter(
        status='Pending', colleges=request.user.college
    ).order_by('-created_at').distinct()

    # --- 2. Live Counts for Quick Stats ---
    try:
        # 👉 FIX 1: Filter students by this exact college
        total_students = CustomUser.objects.filter(
            role='STUDENT', 
            college=request.user.college
        ).count()
        
        # 👉 FIX 2: Count real pending applications for this college's students
        pending_applications = JobApplication.objects.filter(
            status='Pending', 
            student__user__college=request.user.college
        ).count()
        
        # 👉 FIX 3: Count real active jobs approved for this college
        active_jobs = PlacementDrive.objects.filter(
            status='Approved', 
            colleges=request.user.college
        ).count()
        
        # 👉 FIX 4: Count upcoming drives targeted at this college
        upcoming_drives = PlacementDrive.objects.filter(
            drive_date__gte=timezone.now().date(), 
            colleges=request.user.college
        ).count()
        
    except Exception as e:
        print(f"Error fetching quick stats: {e}")
        pending_applications = 0
        active_jobs = 0
        total_students = 0
        upcoming_drives = 0

    # --- 3. Gather Chart Data grouped by Year ---
    stats = PlacementStatistic.objects.filter(college=request.user.college).select_related('branch').order_by('-passing_year')
    
    placement_data = {}
    available_years = []

    for stat in stats:
        year = str(stat.passing_year)
        if stat.passing_year not in available_years:
            available_years.append(stat.passing_year)
        if year not in placement_data:
            placement_data[year] = {'branches': {}}
        placement_data[year]['branches'][stat.branch.code] = stat.placed_students

    # Fetch all Company users to populate the TPC Admin's chat contact list
    companies = CustomUser.objects.filter(role='COMPANY')

    context = {
        'pending_drives': pending_drives,
        'pending_applications': pending_applications,
        'active_jobs': active_jobs,
        'total_students': total_students,
        'upcoming_drives': upcoming_drives,
        'placement_data_json': placement_data,
        'available_years': available_years,
        'companies': companies,
    }
    
    return render(request, 'pages/tpc-admin.html', context)

def logout_view(request):
    # 1. Add the message to the session FIRST
    messages.info(request, "You have been successfully logged out.")
    
    # 2. Then, log the user out
    logout(request)
    
    # 3. Finally, redirect
    return redirect('landing')




def landing_redirect_view(request):
    if request.user.is_authenticated:
        role = request.user.role.upper() 
        
        if role == 'STUDENT':
            return redirect('student-dashboard')
        elif role == 'TPC_ADMIN':
            return redirect('tpc-admin')
        elif role == 'COMPANY':
            return redirect('company8')
        elif role == 'ALUMNI':
            return redirect('alumni-connect')
        elif role == 'LAUNCHPAD_ADMIN':
            return redirect('launchpad-admin')
        else:
            return redirect('student-dashboard')
    else:
        return render(request, 'pages/sample22.html')
    




def custom_login_view(request):
    """Custom login view with role-based redirection."""
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            
            if user is not None:
                login(request, user)
                
                # Role-based redirection
                if user.role == CustomUser.Role.STUDENT:
                    return redirect('student-dashboard')
                elif user.role == CustomUser.Role.TPC_ADMIN:
                    return redirect('tpc-admin')
                elif user.role == CustomUser.Role.COMPANY:
                    return redirect('company8')
                elif user.role == CustomUser.Role.ALUMNI:
                    return redirect('alumni-connect')
                elif user.role == CustomUser.Role.LAUNCHPAD_ADMIN:
                    return redirect('launchpad-admin')
                else:
                    return redirect('student-dashboard')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    
    return render(request, 'pages/login.html', {'form': form})


# ---------------------------------------------------------------------------
# Forgot Password / Reset Password Views
# ---------------------------------------------------------------------------

def forgot_password_view(request):
    """Step 1: User enters their email → receive a reset link."""
    from .models import PasswordResetToken

    email_sent = False  # Used to show the success banner in the template

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()

        # Always show the same success message to prevent account enumeration
        email_sent = True

        try:
            user = CustomUser.objects.get(email=email)

            # Invalidate any previous unused tokens for this user
            PasswordResetToken.objects.filter(user=user, is_used=False).delete()

            # Create a new secure token
            token = get_random_string(48)
            PasswordResetToken.objects.create(user=user, token=token)

            # Build the reset URL
            reset_url = request.build_absolute_uri(f'/reset-password/{token}/')

            # Send the email
            subject = 'LaunchPad – Password Reset Request'
            body = (
                f"Hi {user.first_name or user.username},\n\n"
                f"We received a request to reset your LaunchPad password.\n\n"
                f"Click the link below to set a new password (valid for 1 hour):\n"
                f"{reset_url}\n\n"
                f"If you did not request this, you can safely ignore this email — "
                f"your password will remain unchanged.\n\n"
                f"Best regards,\nThe LaunchPad Team"
            )
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)

        except CustomUser.DoesNotExist:
            pass  # Silently ignore unknown emails

    return render(request, 'pages/forgot_password.html', {'email_sent': email_sent})


def reset_password_view(request, token):
    """Step 2: User clicks the emailed link and sets a new password."""
    from .models import PasswordResetToken

    try:
        reset_token = PasswordResetToken.objects.get(token=token)
    except PasswordResetToken.DoesNotExist:
        return render(request, 'pages/reset_password.html', {'invalid': True})

    if not reset_token.is_valid():
        return render(request, 'pages/reset_password.html', {'invalid': True})

    if request.method == 'POST':
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if len(new_password) < 8:
            return render(request, 'pages/reset_password.html', {
                'token': token,
                'error': 'Password must be at least 8 characters long.'
            })

        if new_password != confirm_password:
            return render(request, 'pages/reset_password.html', {
                'token': token,
                'error': 'Passwords do not match. Please try again.'
            })

        # Set the new password
        user = reset_token.user
        user.set_password(new_password)
        user.save()

        # Mark token as used
        reset_token.is_used = True
        reset_token.save()

        messages.success(request, 'Your password has been reset successfully. You can now log in.')
        return redirect('login')

    return render(request, 'pages/reset_password.html', {'token': token})


@login_required
@tpc_admin_required
def approve_drive_view(request, drive_id):
    """
    View to approve or reject a recruitment drive.
    Only accessible by TPC admins.
    """
    try:
        drive = PlacementDrive.objects.get(id=drive_id)
        # Ensure the drive is meant for this TPC admin's college
        if request.user.college not in drive.colleges.all():
            messages.error(request, "You do not have permission to approve this drive for your college.")
            return redirect('tpc-admin')
    except PlacementDrive.DoesNotExist:
        messages.error(request, "Recruitment drive not found.")
        return redirect('tpc-admin')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            # Retrieve new placed student criteria fields
            placed_student_criteria = request.POST.get('placed_student_criteria', 'All')
            custom_lpa_threshold = request.POST.get('custom_lpa_threshold')
            
            drive.status = 'Approved'
            drive.placed_student_criteria = placed_student_criteria
            if custom_lpa_threshold:
                drive.custom_lpa_threshold = custom_lpa_threshold

            messages.success(request, f"Drive '{drive.drive_name}' approved.")
            subject = f"Update: Your Drive '{drive.drive_name}' is Approved"
            message = f"Hello,\n\nYour recruitment drive '{drive.drive_name}' for the position of {drive.position} has been APPROVED by the TPC Admin.\n\nIt is now visible to students.\n\nBest regards,\nLaunchPad Team"
        elif action == 'reject':
            drive.status = 'Rejected'
            messages.warning(request, f"Drive '{drive.drive_name}' rejected.")
            subject = f"Update: Your Drive '{drive.drive_name}' is Rejected"
            message = f"Hello,\n\nYour recruitment drive '{drive.drive_name}' for the position of {drive.position} has been REJECTED by the TPC Admin.\n\nPlease contact support for more details.\n\nBest regards,\nLaunchPad Team"
        else:
            messages.error(request, "Invalid action.")
            return redirect('tpc-admin')
        
        drive.save()

        # --- 1. Send Email & In-App Notification to the COMPANY ---
        Notification.objects.create(
            user=drive.user,
            title=f"Drive {action.capitalize()}d",
            message=f"Your recruitment drive '{drive.drive_name}' for {drive.position} has been {action.capitalize()}d by the TPC Admin.",
            link="/company8/"
        )
        if drive.user.email:
            try:
                send_mail(
                    subject,
                    message,
                    'noreply@launchpad.com',
                    [drive.user.email],
                    fail_silently=True,
                )
            except Exception as e:
                print(f"Error sending company email: {e}")
                pass
        
        # --- 2. Send Mass Email to ELIGIBLE STUDENTS (Only on Approve) ---
        if action == 'approve':
            try:
                print(f"--- Finding eligible students for {drive.drive_name} (Min CGPA: {drive.minimum_cgpa}) ---")
                
                # Filter students meeting the CGPA criteria AND belonging to the drive's target colleges
                # Additionally check if the student's supply count is within the drive's allowed_supplies.
                from django.db.models import Max
                # Filter students meeting CGPA/Supplies and belonging to target colleges
                base_eligible_students = Student.objects.filter(
                    cgpa__gte=drive.minimum_cgpa,
                    supply__lte=drive.allowed_supplies,
                    user__college__in=drive.colleges.all()
                ).select_related('user')
                
                final_eligible_students_ids = []
                for student in base_eligible_students:
                    # Calculate highest LPA for each student
                    p_max = student.placements.aggregate(m=Max('package'))['m'] or 0
                    o_max = student.offers.filter(status='Accepted').aggregate(m=Max('package'))['m'] or 0
                    hlpa = float(max(p_max, o_max))
                    
                    if hlpa == 0:
                        final_eligible_students_ids.append(student.user_id)
                    else:
                        if drive.placed_student_criteria == 'All':
                            final_eligible_students_ids.append(student.user_id)
                        elif drive.placed_student_criteria == 'Twice' and drive.drive_lpa:
                            if float(drive.drive_lpa) >= float(hlpa) * 2:
                                final_eligible_students_ids.append(student.user_id)
                        elif drive.placed_student_criteria == 'Thrice' and drive.drive_lpa:
                            if float(drive.drive_lpa) >= float(hlpa) * 3:
                                final_eligible_students_ids.append(student.user_id)
                        elif drive.placed_student_criteria == 'Custom' and drive.custom_lpa_threshold:
                            if float(hlpa) <= float(drive.custom_lpa_threshold):
                                final_eligible_students_ids.append(student.user_id)

                eligible_students = base_eligible_students.filter(user_id__in=final_eligible_students_ids)
                
                print(f"Found {eligible_students.count()} eligible students.")

                if eligible_students.exists():
                    email_messages = []
                    for student in eligible_students:
                        student_subject = f"🚀 New Placement Drive Alert: {drive.drive_name}"
                        student_message = f"""Hi {student.user.first_name},

Great news! A new recruitment drive has been approved, and your profile meets the eligibility criteria.

🎯 Drive Details:
-----------------------------------------
Company / Drive: {drive.drive_name}
Position: {drive.position}
Required CGPA: {drive.minimum_cgpa}
-----------------------------------------

Please log in to your Launch Pad Student Dashboard to view the full job description and submit your application before the deadline.

Best regards,
Training and Placement Cell
Launch Pad
"""
                        # Tuple format required by send_mass_mail
                        email_messages.append((
                            student_subject, 
                            student_message, 
                            'noreply@launchpad.com', 
                            [student.user.email]
                        ))
                    
                    # Send mass email efficiently
                    send_mass_mail(tuple(email_messages), fail_silently=False)
                    print("✅ Eligibility emails sent to students successfully!")
                    
                    # Also create an in-app Notification for each eligible student
                    Notification.objects.bulk_create([
                        Notification(
                            user=student.user,
                            title=f"New Drive: {drive.drive_name}",
                            message=f"A new placement drive for {drive.position} has been approved. Check your dashboard to apply!",
                            link=f"/student/drives/"
                        ) for student in eligible_students
                    ])
                    print("✅ In-app notifications created for eligible students successfully!")
                    
                    messages.success(request, f"Notified {eligible_students.count()} eligible students via email and notifications.")
                    
            except Exception as e:
                print(f"❌ Error sending emails to students: {e}")
                messages.error(request, f"Drive approved, but an error occurred while notifying students.")

    return redirect('tpc-admin')


from django.db.models import Count

@login_required
@tpc_admin_required
def poster_drives_list_view(request):
    """
    Shows a list of placement drives that have at least one placement (JobOffer).
    """
    # Fetch drives for the TPC Admin's college that have > 0 offers
    drives = PlacementDrive.objects.filter(colleges=request.user.college).annotate(offer_count=Count('offers')).filter(offer_count__gt=0).order_by('-drive_date')
    
    context = {
        'drives': drives
    }
    return render(request, 'pages/tpc_poster_drives.html', context)


@login_required
@tpc_admin_required
def poster_generation_view(request, drive_id):
    """
    View for generating placement posters based on a specific drive's JobOffers.
    """
    from urllib.parse import quote_plus
    
    # Ensure URL is valid and drive belongs to this college
    drive = get_object_or_404(PlacementDrive, id=drive_id, colleges=request.user.college)
    
    # Fetch JobOffers mapping to this drive only!
    offer_records = JobOffer.objects.filter(drive=drive).select_related('student__user').order_by('-package')
    
    placements = []
    for i, offer in enumerate(offer_records):
        name = f"{offer.student.user.first_name} {offer.student.user.last_name}"
        
        # Determine image URL
        if offer.student.profile_image:
            if hasattr(offer.student.profile_image, 'url'):
                image = request.build_absolute_uri(offer.student.profile_image.url)
            else:
                image = str(offer.student.profile_image)
        else:
            encoded_name = quote_plus(name)
            image = f"https://ui-avatars.com/api/?name={encoded_name}&background=0d9488&color=fff&size=200"
        
        placements.append({
            'id': i,
            'name': name,
            'company': drive.user.last_name,  # Company name stored in last_name during registration approval
            'role': offer.position,
            'package': float(offer.package),
            'branch': offer.student.branch, 
            'year': drive.drive_date.year,
            'image': image
        })
    
    return render(request, 'pages/poster.html', {'placements': placements})


@login_required
@tpc_admin_required
def statistics_view(request):
    """
    View for displaying placement statistics dashboard.
    DB-driven using PlacementStatistic model.
    """
    latest_year_dict = PlacementStatistic.objects.filter(college=request.user.college).aggregate(Max('passing_year'))
    latest_year = latest_year_dict['passing_year__max']
    
    context = {'latest_year': latest_year}
    
    if latest_year:
        # --- 1. Data for the Current Year (Bar & Doughnut Charts) ---
        stats = PlacementStatistic.objects.filter(passing_year=latest_year, college=request.user.college).select_related('branch')
        
        branches = []
        placed_students_list = []
        total_placed = 0
        total_students = 0
        max_package = 0.0
        sum_avg_package = 0.0
        count_branches = 0

        for stat in stats:
            branches.append(stat.branch.code)
            placed_students_list.append(stat.placed_students)
            total_placed += stat.placed_students
            total_students += stat.total_students
            
            if stat.highest_package and float(stat.highest_package) > max_package:
                max_package = float(stat.highest_package)
            if stat.average_package:
                sum_avg_package += float(stat.average_package)
                count_branches += 1

        overall_avg = round(sum_avg_package / count_branches, 2) if count_branches > 0 else 0
        unplaced_students = total_students - total_placed

        # --- 2. Data for the Historical Trend (Line Chart) ---
        yearly_stats = PlacementStatistic.objects.filter(college=request.user.college).values('passing_year').annotate(
            yearly_total_placed=Sum('placed_students')
        ).order_by('passing_year')

        trend_years = []
        trend_placed = []
        
        for yearly in yearly_stats:
            trend_years.append(str(yearly['passing_year']))
            trend_placed.append(yearly['yearly_total_placed'])

        # --- 3. Pass everything to the template ---
        context.update({
            'has_data': True,
            'total_placed': total_placed,
            'max_package': max_package,
            'overall_avg': overall_avg,
            'unplaced_students': unplaced_students,
            
            # JSON for Charts
            'branches_json': branches,
            'placed_students_json': placed_students_list, 
            'trend_years_json': trend_years,
            'trend_placed_json': trend_placed,
        })
    else:
        context['has_data'] = False

    return render(request, 'pages/statistics.html', context)


# ============ LAB MANAGEMENT API ENDPOINTS ============

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from .models import Lab, LabSchedule, LabTimetable
from .serializers import serialize_lab, serialize_lab_schedule
from datetime import datetime, timedelta
import json
import csv
import io


@login_required
@require_http_methods(["GET"])
def get_lab_schedule_api(request):
    """
    API endpoint to get the schedule for a selected date and optionally a specific lab.
    Returns availability status for each lab and slot.
    
    Query Parameters:
    - date (required): Date in YYYY-MM-DD format
    - slot (optional): Specific time slot
    - lab_id (optional): Specific lab ID
    """
    try:
        date_str = request.GET.get('date')
        slot = request.GET.get('slot')
        lab_id = request.GET.get('lab_id')
        
        if not date_str:
            return JsonResponse({'error': 'Date parameter is required'}, status=400)
        
        # Parse date
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)
        
        # Get all labs or specific lab
        if lab_id:
            if request.user.college:
                labs = Lab.objects.filter(id=lab_id, college=request.user.college)
            else:
                labs = Lab.objects.filter(id=lab_id)
        else:
            if request.user.college:
                labs = Lab.objects.filter(college=request.user.college)
            else:
                labs = Lab.objects.all()
        
        # Define available slots (day-aware: Friday has different lunch break)
        STANDARD_SLOTS = ["09:00-10:00", "10:00-11:00", "11:00-12:00", "13:00-14:00", "14:00-15:00", "15:00-16:00"]
        FRIDAY_SLOTS = ["09:00-09:50", "09:50-10:45", "10:45-11:45", "11:45-12:30", "14:00-15:00", "15:00-16:00"]
        
        if date.weekday() == 4:  # Friday
            available_slots = FRIDAY_SLOTS
        else:
            available_slots = STANDARD_SLOTS
        
        # Filter by specific slot if provided
        if slot:
            slots_to_check = [slot]
        else:
            slots_to_check = available_slots
        
        # Build response
        schedule_data = []
        
        for slot_time in slots_to_check:
            slot_info = {
                'slot': slot_time,
                'labs': []
            }
            
            for lab in labs:
                # Check if this lab is booked for this date and slot
                booking = LabSchedule.objects.filter(
                    lab=lab,
                    date=date,
                    slot=slot_time
                ).first()
                
                lab_info = {
                    'lab_id': lab.id,
                    'lab_name': lab.name,
                    'is_booked': booking is not None,
                    'booked_by': booking.booked_by if booking else None,
                    'booking_time': booking.created_at.isoformat() if booking else None
                }
                
                slot_info['labs'].append(lab_info)
            
            schedule_data.append(slot_info)
        
        return JsonResponse({
            'success': True,
            'date': date_str,
            'schedule': schedule_data
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def book_lab_slot_api(request):
    """
    API endpoint to book an available lab slot.
    
    POST Parameters (JSON):
    - lab_id: ID of the lab to book
    - date: Date in YYYY-MM-DD format
    - slot: Time slot (e.g., "09:00-11:00")
    - booked_by: Name or identifier of the person booking
    """
    try:
        # Parse JSON body
        data = json.loads(request.body)
        
        lab_id = data.get('lab_id')
        date_str = data.get('date')
        slot = data.get('slot')
        booked_by = data.get('booked_by', 'Anonymous')
        purpose = data.get('purpose', '')
        
        # Validate required fields
        if not all([lab_id, date_str, slot]):
            return JsonResponse({
                'success': False,
                'error': 'Missing required fields: lab_id, date, slot'
            }, status=400)
        
        # Parse date
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid date format. Use YYYY-MM-DD'
            }, status=400)
        
        # Get the lab
        try:
            if request.user.college:
                lab = Lab.objects.get(id=lab_id, college=request.user.college)
            else:
                lab = Lab.objects.get(id=lab_id)
        except Lab.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': f'Lab with ID {lab_id} does not exist or you do not have permission'
            }, status=404)
        
        # Check if slot is already booked
        existing_booking = LabSchedule.objects.filter(
            lab=lab,
            date=date,
            slot=slot
        ).first()
        
        if existing_booking:
            return JsonResponse({
                'success': False,
                'error': f'Lab {lab.name} is already booked for {date_str} during {slot}',
                'booked_by': existing_booking.booked_by,
                'purpose': existing_booking.purpose
            }, status=409)  # 409 Conflict
        
        # Create the booking
        booking = LabSchedule.objects.create(
            lab=lab,
            date=date,
            slot=slot,
            booked_by=booked_by,
            purpose=purpose
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Successfully booked Lab {lab.name} for {date_str} during {slot}',
            'booking': serialize_lab_schedule(booking)
        }, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON in request body'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@require_http_methods(["POST"])
def unbook_lab_slot_api(request):
    """
    API endpoint to unbook an existing lab slot.
    
    POST Parameters (JSON):
    - lab_id: ID of the lab to unbook
    - date: Date in YYYY-MM-DD format
    - slot: Time slot (e.g., "09:00-11:00")
    """
    try:
        # Require TPC Admin role
        if request.user.role != CustomUser.Role.TPC_ADMIN:
            return JsonResponse({'success': False, 'error': 'Only TPC Admins can modify lab bookings'}, status=403)

        data = json.loads(request.body)
        
        lab_id = data.get('lab_id')
        date_str = data.get('date')
        slot = data.get('slot')
        
        # Validate required fields
        if not all([lab_id, date_str, slot]):
            return JsonResponse({
                'success': False,
                'error': 'Missing required fields: lab_id, date, slot'
            }, status=400)
            
        # Parse date
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid date format. Use YYYY-MM-DD'
            }, status=400)
            
        # Get the lab
        try:
            if request.user.college:
                lab = Lab.objects.get(id=lab_id, college=request.user.college)
            else:
                lab = Lab.objects.get(id=lab_id)
        except Lab.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': f'Lab with ID {lab_id} does not exist or you do not have permission'
            }, status=404)
            
        # Check if slot exists
        try:
            booking = LabSchedule.objects.get(
                lab=lab,
                date=date,
                slot=slot
            )
            booking.delete()
            return JsonResponse({
                'success': True,
                'message': f'Successfully unbooked Lab {lab.name} on {date_str} during {slot}'
            }, status=200)
        except LabSchedule.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'No existing booking found for this slot'
            }, status=404)

    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON in request body'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@require_http_methods(["GET"])
def get_booking_details_api(request):
    """
    API endpoint to get booking details for a specific slot.
    
    Query Parameters:
    - lab_id: ID of the lab
    - date: Date in YYYY-MM-DD format
    - slot: Time slot (e.g., "09:00-11:00")
    """
    try:
        lab_id = request.GET.get('lab_id')
        date_str = request.GET.get('date')
        slot = request.GET.get('slot')
        
        # Validate required fields
        if not all([lab_id, date_str, slot]):
            return JsonResponse({
                'error': 'Missing required parameters: lab_id, date, slot'
            }, status=400)
        
        # Parse date
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({
                'error': 'Invalid date format. Use YYYY-MM-DD'
            }, status=400)
        
        # Get the lab
        try:
            if request.user.college:
                lab = Lab.objects.get(id=lab_id, college=request.user.college)
            else:
                lab = Lab.objects.get(id=lab_id)
        except Lab.DoesNotExist:
            return JsonResponse({
                'error': f'Lab with ID {lab_id} does not exist or you do not have permission'
            }, status=404)
        
        # Check for booking
        booking = LabSchedule.objects.filter(
            lab=lab,
            date=date,
            slot=slot
        ).first()
        
        if booking:
            return JsonResponse({
                'is_booked': True,
                'booked_by': booking.booked_by,
                'purpose': booking.purpose,
                'booking_time': booking.created_at.isoformat(),
                'lab_name': lab.name,
                'date': date_str,
                'slot': slot
            })
        else:
            return JsonResponse({
                'is_booked': False,
                'lab_name': lab.name,
                'date': date_str,
                'slot': slot
            })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["GET"])
def get_all_labs_api(request):
    """
    API endpoint to get all available labs.
    Returns a list of all labs in the database.
    """
    try:
        if request.user.college:
            labs = Lab.objects.filter(college=request.user.college).order_by('id')
        else:
            labs = Lab.objects.all().order_by('id')
            
        labs_data = [serialize_lab(lab) for lab in labs]
        
        return JsonResponse({
            'success': True,
            'labs': labs_data
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def add_lab_api(request):
    """
    API endpoint to add a new lab for the current TPC admin's college.
    """
    try:
        # Require TPC Admin role
        if request.user.role != CustomUser.Role.TPC_ADMIN:
            return JsonResponse({'success': False, 'error': 'Only TPC Admins can add labs'}, status=403)
            
        if not request.user.college:
            return JsonResponse({'success': False, 'error': 'You must be associated with a college to add a lab'}, status=403)
            
        data = json.loads(request.body)
        lab_name = data.get('name', '').strip()
        
        if not lab_name:
            return JsonResponse({'success': False, 'error': 'Lab name is required'}, status=400)
            
        # Check if a lab with this name already exists for this college
        if Lab.objects.filter(name__iexact=lab_name, college=request.user.college).exists():
            return JsonResponse({'success': False, 'error': 'A lab with this name already exists in your college'}, status=400)
            
        # Create the new lab
        lab = Lab.objects.create(
            name=lab_name,
            college=request.user.college
        )
        
        return JsonResponse({
            'success': True,
            'lab': serialize_lab(lab)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["DELETE"])
def remove_lab_api(request, lab_id):
    """
    API endpoint to remove an existing lab for the current TPC admin's college.
    """
    try:
        # Require TPC Admin role
        if request.user.role != CustomUser.Role.TPC_ADMIN:
            return JsonResponse({'success': False, 'error': 'Only TPC Admins can remove labs'}, status=403)
            
        if not request.user.college:
            return JsonResponse({'success': False, 'error': 'You must be associated with a college to remove a lab'}, status=403)
            
        try:
            lab = Lab.objects.get(id=lab_id, college=request.user.college)
            lab.delete()
            return JsonResponse({'success': True})
        except Lab.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Lab not found or you do not have permission to delete it'}, status=404)
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


# ============ TIMETABLE & WEEK SCHEDULE ENDPOINTS ============

@login_required
@require_http_methods(["POST"])
def upload_timetable_api(request):
    """
    Upload a CSV timetable for labs. CSV format:
    Lab Name, Day (Mon/Tue/Wed/Thu/Fri/Sat), Slot (e.g. 09:00-11:00), Subject
    Clears all existing timetable entries for the college before importing.
    """
    try:
        if request.user.role != CustomUser.Role.TPC_ADMIN:
            return JsonResponse({'success': False, 'error': 'Only TPC Admins can upload timetables'}, status=403)
        
        if not request.user.college:
            return JsonResponse({'success': False, 'error': 'You must be associated with a college'}, status=403)

        csv_file = request.FILES.get('timetable_file')
        if not csv_file:
            return JsonResponse({'success': False, 'error': 'No file uploaded'}, status=400)

        if not csv_file.name.endswith('.csv'):
            return JsonResponse({'success': False, 'error': 'Please upload a CSV file'}, status=400)

        # Parse CSV
        decoded = csv_file.read().decode('utf-8')
        reader = csv.reader(io.StringIO(decoded))
        
        day_map = {
            'mon': 0, 'monday': 0,
            'tue': 1, 'tuesday': 1,
            'wed': 2, 'wednesday': 2,
            'thu': 3, 'thursday': 3,
            'fri': 4, 'friday': 4,
            'sat': 5, 'saturday': 5,
        }
        
        # Union of all valid slots across all days (includes Friday-specific slots)
        valid_slots = ["09:00-10:00", "10:00-11:00", "11:00-12:00", "13:00-14:00", "14:00-15:00", "15:00-16:00", "09:00-09:50", "09:50-10:45", "10:45-11:45", "11:45-12:30"]
        
        entries = []
        errors = []
        row_num = 0
        
        for row in reader:
            row_num += 1
            # Skip header row
            if row_num == 1 and row[0].strip().lower() in ['lab', 'lab name', 'lab_name']:
                continue
            
            if len(row) < 3:
                errors.append(f"Row {row_num}: not enough columns (need at least 3)")
                continue
            
            lab_name = row[0].strip()
            day_str = row[1].strip().lower()
            slot_str = row[2].strip()
            subject = row[3].strip() if len(row) > 3 else ''
            
            # Validate day
            day_num = day_map.get(day_str)
            if day_num is None:
                errors.append(f"Row {row_num}: invalid day '{row[1].strip()}'")
                continue
            
            # Validate slot
            if slot_str not in valid_slots:
                errors.append(f"Row {row_num}: invalid slot '{slot_str}'")
                continue
            
            # Validate lab exists
            try:
                lab = Lab.objects.get(name__iexact=lab_name, college=request.user.college)
            except Lab.DoesNotExist:
                errors.append(f"Row {row_num}: lab '{lab_name}' not found")
                continue
            
            entries.append(LabTimetable(
                lab=lab,
                day_of_week=day_num,
                slot=slot_str,
                subject=subject,
                college=request.user.college
            ))
        
        if entries:
            # Clear existing timetable entries for this college
            LabTimetable.objects.filter(college=request.user.college).delete()
            # Bulk create new entries
            LabTimetable.objects.bulk_create(entries, ignore_conflicts=True)
        
        return JsonResponse({
            'success': True,
            'message': f'Successfully imported {len(entries)} timetable entries',
            'imported_count': len(entries),
            'errors': errors[:10]  # Return first 10 errors
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["GET"])
def get_timetable_api(request):
    """Returns all timetable entries for the admin's college."""
    try:
        if not request.user.college:
            return JsonResponse({'success': True, 'timetable': []})
        
        entries = LabTimetable.objects.filter(college=request.user.college).select_related('lab')
        
        timetable_data = []
        for e in entries:
            timetable_data.append({
                'id': e.id,
                'lab_id': e.lab.id,
                'lab_name': e.lab.name,
                'day_of_week': e.day_of_week,
                'day_name': e.get_day_of_week_display(),
                'slot': e.slot,
                'subject': e.subject,
            })
        
        return JsonResponse({'success': True, 'timetable': timetable_data})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def clear_timetable_api(request):
    """Clears timetable entries. Optionally for a specific lab only."""
    try:
        if request.user.role != CustomUser.Role.TPC_ADMIN:
            return JsonResponse({'success': False, 'error': 'Only TPC Admins can clear timetables'}, status=403)
        
        data = json.loads(request.body)
        lab_id = data.get('lab_id')
        
        qs = LabTimetable.objects.filter(college=request.user.college)
        if lab_id:
            qs = qs.filter(lab_id=lab_id)
        
        count = qs.count()
        qs.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Cleared {count} timetable entries'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["GET"])
def get_week_schedule_api(request):
    """
    Returns combined lab availability for a full week (Mon-Sat).
    
    Query Parameters:
    - start_date (required): Monday of the target week in YYYY-MM-DD format
    
    Returns for each day × slot × lab:
    - is_booked: drive booking exists (LabSchedule)
    - timetable_occupied: recurring timetable marks this slot (LabTimetable)
    - purpose / subject details
    """
    try:
        start_date_str = request.GET.get('start_date')
        if not start_date_str:
            return JsonResponse({'success': False, 'error': 'start_date parameter is required'}, status=400)
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)
        
        # Get labs
        if request.user.college:
            labs = Lab.objects.filter(college=request.user.college).order_by('name')
        else:
            labs = Lab.objects.all().order_by('name')
        
        STANDARD_SLOTS = ["09:00-10:00", "10:00-11:00", "11:00-12:00", "13:00-14:00", "14:00-15:00", "15:00-16:00"]
        FRIDAY_SLOTS = ["09:00-10:00", "10:00-11:00", "11:00-12:00", "12:00-12:30", "14:00-15:00", "15:00-16:00"]
        
        # Pre-fetch all bookings for the week
        end_date = start_date + timedelta(days=5)  # Mon to Sat
        bookings = LabSchedule.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
            lab__in=labs
        ).select_related('lab')
        
        # Build booking lookup: {(lab_id, date_str, slot): booking}
        booking_map = {}
        for b in bookings:
            key = (b.lab_id, b.date.isoformat(), b.slot)
            booking_map[key] = {'booked_by': b.booked_by, 'purpose': b.purpose or ''}
        
        # Pre-fetch all timetable entries for the college
        if request.user.college:
            timetable_entries = LabTimetable.objects.filter(college=request.user.college).select_related('lab')
        else:
            timetable_entries = LabTimetable.objects.none()
        
        # Build timetable lookup: {(lab_id, day_of_week, slot): subject}
        timetable_map = {}
        for t in timetable_entries:
            key = (t.lab_id, t.day_of_week, t.slot)
            timetable_map[key] = t.subject
        
        # Build response
        labs_data = []
        for lab in labs:
            lab_info = {
                'lab_id': lab.id,
                'lab_name': lab.name,
                'days': []
            }
            
            for day_offset in range(6):  # Mon(0) to Sat(5)
                current_date = start_date + timedelta(days=day_offset)
                # Pick day-specific slots
                if current_date.weekday() == 4:  # Friday
                    day_slots = FRIDAY_SLOTS
                else:
                    day_slots = STANDARD_SLOTS
                
                day_info = {
                    'date': current_date.isoformat(),
                    'day_name': current_date.strftime('%a'),
                    'day_of_week': current_date.weekday(),
                    'slot_list': day_slots,
                    'slots': []
                }
                
                for slot in day_slots:
                    booking_key = (lab.id, current_date.isoformat(), slot)
                    timetable_key = (lab.id, current_date.weekday(), slot)
                    
                    booking = booking_map.get(booking_key)
                    timetable_subject = timetable_map.get(timetable_key)
                    
                    slot_info = {
                        'slot': slot,
                        'is_booked': booking is not None,
                        'booked_by': booking['booked_by'] if booking else None,
                        'purpose': booking['purpose'] if booking else None,
                        'timetable_occupied': timetable_subject is not None,
                        'timetable_subject': timetable_subject or '',
                    }
                    day_info['slots'].append(slot_info)
                
                lab_info['days'].append(day_info)
            
            labs_data.append(lab_info)
        
        return JsonResponse({
            'success': True,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'labs': labs_data,
            'standard_slots': STANDARD_SLOTS,
            'friday_slots': FRIDAY_SLOTS,
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@student_required
def apply_to_drive_view(request, drive_id):
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    student = request.user.student # Get the logged-in student profile

    if request.method == 'POST':
        # Check if already applied
        if JobApplication.objects.filter(student=student, drive=drive).exists():
            messages.warning(request, "You have already applied for this drive.")
        else:
            # SAVE THE APPLICATION
            JobApplication.objects.create(student=student, drive=drive)
            messages.success(request, f"Successfully applied for {drive.drive_name}!")
            
        return redirect('student-dashboard')
        
    context = {
        'drive': drive,
        'student': student
    }
    return render(request, 'pages/application_form.html', context)


@tpc_admin_required
def update_application_status(request, app_id, status):
    application = get_object_or_404(JobApplication, id=app_id)
    
    # Ensure TPC admin can only update applications from their own college
    if application.student.user.college != request.user.college:
        messages.error(request, "You can only update applications from your own college.")
        return redirect('placement-applications')
        
    if status == 'approve':
        application.status = 'Approved'
        application.save()
        
        # --- SEND EMAIL TO STUDENT ---
        subject = f"Application Approved: {application.drive.drive_name}"
        message = f"""
        Dear {application.student.user.first_name},

        Great news! Your application for the placement drive '{application.drive.drive_name}' has been approved by the TPC Admin.

        Your profile has now been forwarded to the company ({application.drive.user.username}) for further review.
        
        Good luck!
        - TPC Team
        """
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [application.student.user.email],
                fail_silently=False,
            )
            messages.success(request, f"Application approved and email sent to {application.student.user.first_name}.")
        except Exception as e:
            messages.warning(request, f"Application approved, but email failed: {e}")
            
        Notification.objects.create(
            user=application.student.user,
            title="Application Forwarded",
            message=f"Your application for {application.drive.drive_name} was approved and forwarded to the company.",
            link="/student/drives/"
        )

    elif status == 'reject':
        application.status = 'Rejected'
        application.save()
        messages.error(request, "Application rejected.")
    
    return redirect('placement-applications')


@student_required
def resume_builder_view(request):
    student = request.user.student
    
    # Try to get existing resume or create a new instance
    try:
        resume = StudentResume.objects.get(student=student)
    except StudentResume.DoesNotExist:
        resume = None

    if request.method == 'POST':
        form = ResumeForm(request.POST, instance=resume)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.student = student
            obj.save()
            messages.success(request, "Resume updated successfully!")
            return redirect('resume-builder')
    else:
        form = ResumeForm(instance=resume)

    return render(request, 'pages/resume_builder.html', {'form': form})



def generate_resume_pdf(request, student_id):
    # 1. Fetch Data
    student = get_object_or_404(Student, user__id=student_id)
    try:
        resume = student.resume.first() # Access the resume via reverse relation
    except:
        resume = None

    # 2. Create an in-memory buffer for the PDF
    buffer = io.BytesIO()

    # 3. Initialize Canvas
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50  # Start position from top

    # --- HEADER SECTION ---
    p.setFont("Helvetica-Bold", 24)
    p.drawString(50, y, f"{student.user.first_name} {student.user.last_name}")
    y -= 25
    
    p.setFont("Helvetica", 12)
    p.setFillColor(colors.gray)
    p.drawString(50, y, f"Email: {student.user.email} | Roll No: {student.roll_no}")
    p.setFillColor(colors.black)
    y -= 40
    
    p.line(50, y + 15, width - 50, y + 15) # Horizontal line

    if resume:
        # --- SUMMARY SECTION ---
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y, "Professional Summary")
        y -= 20
        p.setFont("Helvetica", 11)
        
        # Wrap text so it doesn't go off screen
        text_object = p.beginText(50, y)
        wrapper = wrap(resume.summary, 90) # Wrap at 90 characters
        for line in wrapper:
            text_object.textLine(line)
        p.drawText(text_object)
        y -= (len(wrapper) * 15) + 20

        # --- SKILLS SECTION ---
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y, "Technical Skills")
        y -= 20
        p.setFont("Helvetica", 11)
        p.drawString(50, y, resume.technical_skills)
        y -= 40

        # --- PROJECTS SECTION ---
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y, "Projects")
        y -= 20
        p.setFont("Helvetica", 11)
        
        text_object = p.beginText(50, y)
        wrapper = wrap(resume.projects, 90)
        for line in wrapper:
            text_object.textLine(line)
        p.drawText(text_object)
        y -= (len(wrapper) * 15) + 20

        # --- EDUCATION SECTION ---
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y, "Education")
        y -= 20
        p.setFont("Helvetica", 11)
        
        text_object = p.beginText(50, y)
        wrapper = wrap(resume.education, 90)
        for line in wrapper:
            text_object.textLine(line)
        p.drawText(text_object)
        y -= (len(wrapper) * 15) + 20

    else:
        p.drawString(50, y, "No resume details added yet.")

    # 4. Save PDF to the buffer
    p.showPage()
    p.save()
    buffer.seek(0)

    # 5. Return as FileResponse with proper filename
    filename = f"Resume_{student.user.first_name}_{student.user.last_name}.pdf"
    return FileResponse(buffer, as_attachment=True, filename=filename, content_type='application/pdf')


@login_required
@tpc_admin_required
def manage_training(request):
    if request.method == 'POST':
        form = TrainingSessionForm(request.POST)
        if form.is_valid():
            # 1. Save the training session with college
            session = form.save(commit=False)
            session.college = request.user.college
            session.save()
            form.save_m2m() # Required if form has m2m fields and commit=False
            
            # 2. Get all students of this college to notify them
            students = Student.objects.filter(user__college=request.user.college).select_related('user')
            
            if students.exists():
                print(f"--- Sending Training Notification to {students.count()} students in {request.user.college} ---")
                email_messages = []
                
                for student in students:
                    if student.user.email:
                        subject = f"📢 New Placement Training: {session.topic}"
                        message = f"""Hi {student.user.first_name},

A new placement training session has been scheduled by the TPC!

📚 Topic: {session.topic}
🧑‍🏫 Trainer: {session.trainer_name}
🗓️ Date & Time: {session.date.strftime('%B %d, %Y at %I:%M %p')}
🏷️ Category: {session.get_category_display()}

Details:
{session.description}

Please check your Student Dashboard for more information and resources.

Best regards,
Training and Placement Cell
Launch Pad
"""
                        email_messages.append((
                            subject, 
                            message, 
                            'noreply@launchpad.com', 
                            [student.user.email]
                        ))
                
                # 3. Send the mass email
                send_mass_mail(tuple(email_messages), fail_silently=False)
                print("✅ Training emails sent successfully!")

                # 4. Create in-app Notifications for all students in the college
                Notification.objects.bulk_create([
                    Notification(
                        user=student.user,
                        title=f"New Training: {session.topic}",
                        message=f"A new {session.get_category_display()} training session has been scheduled for {session.date.strftime('%B %d, %Y')}.",
                        link="/student-training/"
                    ) for student in students
                ])
                print("✅ In-app training notifications created successfully!")

            messages.success(request, f"Training session '{session.topic}' scheduled and students notified!")
            return redirect('manage-training')
        else:
            messages.error(request, "Error creating session. Please check the form.")
    else:
        form = TrainingSessionForm()

    # Fetch existing sessions for this college to display in a table
    sessions = TrainingSession.objects.filter(college=request.user.college).order_by('-date')
    
    return render(request, 'pages/manage_training.html', {'form': form, 'sessions': sessions})


@login_required
def student_training_view(request):
    student = request.user.student 
    
    if request.method == 'POST':
        action = request.POST.get('action')
        session_id = request.POST.get('session_id')
        session = get_object_or_404(TrainingSession, id=session_id)
        
        # LOGIC 1: Student clicks "Register"
        if action == 'register':
            
            # 👉 ENFORCE BLACKLIST CHECK HERE:
            if student.is_blacklisted:
                messages.error(request, "Your account is blacklisted. You cannot register for training sessions.")
                return redirect('student-training')
                
            if session.date > timezone.now():
                session.registered_students.add(student)
                messages.success(request, f"Successfully registered for {session.topic}!")
            else:
                messages.error(request, "You cannot register for a session that has already passed.")
                
        # LOGIC 2: Student submits "Feedback"
        elif action == 'feedback':
            rating = request.POST.get('rating')
            comments = request.POST.get('comments')
            
            if TrainingFeedback.objects.filter(session=session, student=student).exists():
                messages.error(request, "You have already submitted feedback for this session.")
            else:
                TrainingFeedback.objects.create(session=session, student=student, rating=rating, comments=comments)
                messages.success(request, "Thank you! Your feedback has been recorded.")
        
        return redirect('student-training')

    # --- GET REQUEST LOGIC (Displaying the page) ---
    sessions = TrainingSession.objects.filter(college=student.user.college).order_by('-date')
    
    reviewed_session_ids = TrainingFeedback.objects.filter(student=student).values_list('session_id', flat=True)
    registered_session_ids = student.registered_trainings.values_list('id', flat=True)
    
    context = {
        'sessions': sessions,
        'reviewed_session_ids': reviewed_session_ids,
        'registered_session_ids': registered_session_ids,
        'now': timezone.now(),
    }
    return render(request, 'pages/student_training.html', context)


@login_required
@tpc_admin_required
def download_training_report(request, session_id):
    session = get_object_or_404(TrainingSession, id=session_id)
    feedbacks = session.feedbacks.all()
    registered_students = session.registered_students.select_related('user').all()
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Training_Report_{session.topic.replace(" ", "_")}.pdf"'
    
    doc = SimpleDocTemplate(response, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    elements = []
    styles = getSampleStyleSheet()
    
    # --- 1. Report Header ---
    elements.append(Paragraph(f"Placement Training Report", styles['Title']))
    elements.append(Paragraph(f"Topic: {session.topic}", styles['Heading2']))
    elements.append(Spacer(1, 12))
    
    # --- 2. Session Statistics ---
    avg_rating = feedbacks.aggregate(Avg('rating'))['rating__avg']
    avg_str = f"{avg_rating:.1f} / 5.0" if avg_rating else "N/A"

    elements.append(Paragraph(f"<b>Trainer:</b> {session.trainer_name}", styles['Normal']))
    local_time = timezone.localtime(session.date)
    elements.append(Paragraph(f"<b>Date:</b> {local_time.strftime('%B %d, %Y at %I:%M %p')}", styles['Normal']))
    elements.append(Paragraph(f"<b>Total Registered Students:</b> {registered_students.count()}", styles['Normal']))
    elements.append(Paragraph(f"<b>Average Feedback Rating:</b> {avg_str}", styles['Normal']))
    elements.append(Spacer(1, 20))
    
    # --- 3. Registered Students Table ---
    elements.append(Paragraph("Registered Students", styles['Heading3']))
    elements.append(Spacer(1, 10))

    if registered_students.exists():
        # Table Headers
        student_data = [['Roll No.', 'Name', 'Branch', 'Email']]
        
        # Table Rows
        for student in registered_students:
            name = student.user.get_full_name() or student.user.username
            roll_no = student.roll_no or "N/A"
            branch = student.branch or "N/A"
            email = student.user.email
            student_data.append([roll_no, name, branch, email])
        
        # Draw Table
        student_table = Table(student_data, colWidths=[80, 150, 100, 200])
        student_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#4f46e5')), # Indigo header
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,0), 10),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8fafc')),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(student_table)
    else:
        elements.append(Paragraph("No students have registered for this session yet.", styles['Italic']))

    elements.append(Spacer(1, 30))

    # --- 4. Feedback Table ---
    elements.append(Paragraph("Student Feedback", styles['Heading3']))
    elements.append(Spacer(1, 10))

    if feedbacks.exists():
        feedback_data = [['Student', 'Rating', 'Comments']]
        for f in feedbacks:
            student_name = f.student.user.get_full_name() or f.student.user.username
            comment_paragraph = Paragraph(f.comments or "No comments.", styles['Normal'])
            feedback_data.append([student_name, f"{f.rating} Stars", comment_paragraph])
        
        feedback_table = Table(feedback_data, colWidths=[120, 60, 350])
        feedback_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#10b981')), # Emerald header
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,0), 10),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8fafc')),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#e2e8f0')),
            ('VALIGN',(0,0),(-1,-1),'TOP'),
        ]))
        elements.append(feedback_table)
    else:
        elements.append(Paragraph("No feedback has been submitted for this session yet.", styles['Italic']))
        
    # Build PDF
    doc.build(elements)
    return response


@login_required
@tpc_admin_required
def manage_announcements(request):
    if request.method == 'POST':
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.college = request.user.college
            announcement.save()
            
            # Create a Notification for all students in the college
            students_in_college = CustomUser.objects.filter(role='STUDENT', college=request.user.college)
            Notification.objects.bulk_create([
                Notification(
                    user=student,
                    title=f"New Announcement: {announcement.title}",
                    message=announcement.message,
                    link="#"
                ) for student in students_in_college
            ])
            
            messages.success(request, f"Announcement posted successfully! Students from {request.user.college.college.college_name} can now see it.")
            return redirect('manage-announcements')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = AnnouncementForm()

    announcements = Announcement.objects.filter(college=request.user.college).order_by('-date_posted')
    
    return render(request, 'pages/manage_announcements.html', {'form': form, 'announcements': announcements})






@login_required
def student_drives_board(request):
    today = timezone.now().date()
    
    # FIX: Changed 'date' to 'drive_date' to match your database!
    # FIX: Filter by the student's college AND ensure the drive is approved
    college = request.user.college
    try:
        from django.db.models import Max
        student_profile = request.user.student
        
        # Calculate highest LPA
        p_max = student_profile.placements.aggregate(m=Max('package'))['m'] or 0
        o_max = student_profile.offers.filter(status='Accepted').aggregate(m=Max('package'))['m'] or 0
        highest_lpa = float(max(p_max, o_max))

        base_qs = PlacementDrive.objects.filter(
            colleges=college, status='Approved',
            allowed_supplies__gte=student_profile.supply
        ).filter(
            Q(minimum_cgpa__isnull=True) | Q(minimum_cgpa__lte=student_profile.cgpa)
        )

        # Apply LPA Filtering
        if highest_lpa > 0:
            applied_drive_ids = student_profile.applications.values_list('drive_id', flat=True)
            valid_ids = []
            for d in base_qs:
                # Bypassing criteria if already applied
                if d.id in applied_drive_ids:
                    valid_ids.append(d.id)
                elif d.placed_student_criteria == 'All':
                    valid_ids.append(d.id)
                elif d.placed_student_criteria == 'Twice' and d.drive_lpa:
                    if float(d.drive_lpa) >= float(highest_lpa) * 2:
                        valid_ids.append(d.id)
                elif d.placed_student_criteria == 'Thrice' and d.drive_lpa:
                    if float(d.drive_lpa) >= float(highest_lpa) * 3:
                        valid_ids.append(d.id)
                elif d.placed_student_criteria == 'Custom' and d.custom_lpa_threshold:
                    if float(highest_lpa) <= float(d.custom_lpa_threshold):
                        valid_ids.append(d.id)
            base_qs = base_qs.filter(id__in=valid_ids)

        upcoming_drives = base_qs.filter(drive_date__gte=today).order_by('drive_date')
        past_drives = base_qs.filter(drive_date__lt=today).order_by('-drive_date')
    except Exception:
        upcoming_drives = PlacementDrive.objects.none()
        past_drives = PlacementDrive.objects.none()
    
    # 2. Find out which drives the student has already applied to
    user_applications = JobApplication.objects.filter(student__user=request.user)
    applied_drive_ids = user_applications.values_list('drive_id', flat=True)
    
    # 3. Find out which past drives the student has already reviewed
    user_feedbacks = DriveFeedback.objects.filter(student=request.user)
    feedback_drive_ids = user_feedbacks.values_list('drive_id', flat=True)

    context = {
        'upcoming_drives': upcoming_drives,
        'past_drives': past_drives,
        'applied_drive_ids': applied_drive_ids,
        'feedback_drive_ids': feedback_drive_ids,
    }
    return render(request, 'pages/student_drives.html', context)

@login_required
def apply_for_drive(request, drive_id):
    if request.method == 'POST':
        # 1. Enforce Blacklist Check IMMEDIATELY
        if request.user.student.is_blacklisted:
            messages.error(request, "Your account is blacklisted. You cannot apply for placement drives.")
            return redirect('student-drives')

        # 2. Fetch the drive
        drive = get_object_or_404(PlacementDrive, id=drive_id)
        
        # 2.5 Check if drive has already ended
        if drive.drive_date < timezone.now().date():
            messages.error(request, f"The application period for {drive.drive_name} has ended.")
            return redirect('student-dashboard')
        
        # 3. Check Eligibility (CGPA and Supplies)
        student = request.user.student
        if drive.minimum_cgpa is not None and student.cgpa < drive.minimum_cgpa:
            messages.error(request, f"Not Eligible: Minimum CGPA required is {drive.minimum_cgpa}.")
            return redirect('student-drives')
            
        if student.supply > drive.allowed_supplies:
            messages.error(request, f"Not Eligible: Maximum allowed active supplies is {drive.allowed_supplies}.")
            return redirect('student-drives')

        # 4. Check LPA Criteria for already placed students
        from django.db.models import Max
        p_max = student.placements.aggregate(m=Max('package'))['m'] or 0
        o_max = student.offers.filter(status='Accepted').aggregate(m=Max('package'))['m'] or 0
        hlpa = float(max(p_max, o_max))

        if hlpa > 0:
            # Check if student already applied - if so, allow them to view/access even if LPA criteria changed
            already_applied = JobApplication.objects.filter(student=student, drive=drive).exists()
            
            if not already_applied:
                is_eligible = False
                if drive.placed_student_criteria == 'All':
                    is_eligible = True
                elif drive.placed_student_criteria == 'Twice' and drive.drive_lpa:
                    if float(drive.drive_lpa) >= float(hlpa) * 2:
                        is_eligible = True
                elif drive.placed_student_criteria == 'Thrice' and drive.drive_lpa:
                    if float(drive.drive_lpa) >= float(hlpa) * 3:
                        is_eligible = True
                elif drive.placed_student_criteria == 'Custom' and drive.custom_lpa_threshold:
                    if float(hlpa) <= float(drive.custom_lpa_threshold):
                        is_eligible = True
                
                if not is_eligible:
                    messages.error(request, "Not Eligible: You do not meet the criteria for already placed students for this drive.")
                    return redirect('student-drives')

        # 5. Check if they already applied (prevent double-clicking)
        if not JobApplication.objects.filter(student__user=request.user, drive=drive).exists():
            JobApplication.objects.create(
                student=request.user.student, 
                drive=drive,
                status='Pending'
            )
            messages.success(request, f"Successfully applied to {drive.drive_name}!")
        else:
            messages.warning(request, "You have already applied to this drive.")
            
    # 4. Universal Return: Guarantees the function NEVER returns 'None'
    return redirect('student-drives')

@login_required
def submit_drive_feedback(request, drive_id):
    if request.method == 'POST':
        drive = get_object_or_404(PlacementDrive, id=drive_id)
        rating = request.POST.get('rating')
        comments = request.POST.get('comments')
        
        DriveFeedback.objects.update_or_create(
            student=request.user,
            drive=drive,
            defaults={'rating': rating, 'comments': comments}
        )
        messages.success(request, "Thank you! Your feedback has been submitted.")
        
    return redirect('student-drives')



import io
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
# Make sure to import your models
from .models import PlacementDrive, DriveFeedback

@login_required
@tpc_admin_required
def download_drive_feedback_pdf(request, drive_id):
    # Fetch the specific drive and its feedback
    drive = get_object_or_404(PlacementDrive, id=drive_id)
    feedbacks = DriveFeedback.objects.filter(drive=drive).select_related('student')

    # Create an in-memory buffer for the PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=18)
    elements = []
    styles = getSampleStyleSheet()

    # --- 1. Document Title ---
    title_style = styles['Title']
    elements.append(Paragraph(f"Student Feedback Report", title_style))
    elements.append(Paragraph(f"<b>Drive:</b> {drive.drive_name}", styles['Normal']))
    elements.append(Paragraph(f"<b>Date:</b> {drive.drive_date}", styles['Normal']))
    elements.append(Spacer(1, 20))

    # --- 2. Table Data Setup ---
    # We wrap the comments in a Paragraph so long text wraps to the next line instead of running off the page
    table_data = [['Student', 'Rating', 'Comments', 'Date Submitted']]
    
    for f in feedbacks:
        student_name = f.student.get_full_name() or f.student.username
        date_str = f.submitted_at.strftime("%b %d, %Y") if f.submitted_at else "N/A"
        
        # Wrap the comments text
        comment_text = f.comments if f.comments else "No comments provided."
        comment_paragraph = Paragraph(comment_text, styles['Normal'])
        
        table_data.append([
            student_name, 
            f"{f.rating} / 5", 
            comment_paragraph, 
            date_str
        ])

    # --- 3. Draw the Table ---
    if len(table_data) > 1:
        # Define column widths so the Comments section gets the most space
        feedback_table = Table(table_data, colWidths=[100, 60, 270, 90])
        
        # Add styling to make it look professional
        feedback_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')), # Indigo header
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'), # Align text to the top of the cell
        ]))
        elements.append(feedback_table)
    else:
        elements.append(Paragraph("No feedback has been submitted for this drive yet.", styles['Italic']))

    # --- 4. Build and Return ---
    doc.build(elements)
    buffer.seek(0)
    
    filename = f"FeedbackReport_{drive.drive_name.replace(' ', '')}.pdf"
    return FileResponse(buffer, as_attachment=True, filename=filename)


@login_required
@tpc_admin_required
def upload_alumni_data(request):
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        
        try:
            df = pd.read_excel(excel_file)
            accounts_created = 0
            
            for index, row in df.iterrows():
                email = str(row['Email']).strip()
                first_name = str(row['First Name']).strip()
                last_name = str(row['Last Name']).strip()
                
                # Check if user already exists
                if not CustomUser.objects.filter(email=email).exists():
                    temp_password = get_random_string(length=8)
                    
                    # Create the Alumni User, linked to the same college as the TPC admin
                    user = CustomUser.objects.create_user(
                        username=email.split('@')[0], 
                        email=email,
                        password=temp_password,
                        first_name=first_name,
                        last_name=last_name,
                        role='ALUMNI',  # Matches your exact role definition
                        college=request.user.college  # Inherit college from the TPC Admin
                    )
                    
                    # Send the Welcome Email
                    # Send the Welcome Email
                    subject = 'Welcome to LaunchPad Alumni Connect!'
                    message = f"""
Hello {first_name},

Your Alumni account for LaunchPad has been successfully created. 
Students are eager to connect with you and hear about your industry experience!

Here are your login credentials:
Username: {email.split('@')[0]}   <-- CHANGED THIS LINE
Password: {temp_password}

Please log in and change your password as soon as possible.

Best Regards,
The TPC Admin Team
                    """
                    # This will print the email and password to your VS Code terminal!
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [email],
                        fail_silently=False,
                    )
                    accounts_created += 1
            
            messages.success(request, f"Successfully created {accounts_created} Alumni accounts and sent welcome emails!")
            
        except Exception as e:
            messages.error(request, f"Error processing file. Make sure columns are 'First Name', 'Last Name', and 'Email'. Error: {str(e)}")
            
        return redirect('upload-alumni')

    return render(request, 'pages/upload_alumni.html')


@login_required
@role_required(CustomUser.Role.STUDENT, CustomUser.Role.ALUMNI)
def alumni_connect_view(request):
    user_college = request.user.college
    posts = AlumniPost.objects.filter(college=user_college).select_related('author', 'college').prefetch_related(
        'replies__author', 'replies__college'
    ).order_by('-created_at')
    return render(request, 'pages/alumni_connect.html', {'posts': posts})

@login_required
@role_required(CustomUser.Role.STUDENT, CustomUser.Role.ALUMNI)
def create_alumni_post(request):
    if request.method == 'POST':
        content = request.POST.get('content')
        if content and content.strip():
            AlumniPost.objects.create(
                author=request.user,
                content=content.strip(),
                college=request.user.college
            )
            messages.success(request, "Your post has been published!")
        else:
            messages.error(request, "Post content cannot be empty.")
    return redirect('alumni-connect')

@login_required
@role_required(CustomUser.Role.STUDENT, CustomUser.Role.ALUMNI)
def create_alumni_reply(request, post_id):
    if request.method == 'POST':
        post = get_object_or_404(AlumniPost, id=post_id)

        # Prevent cross-college replies
        if post.college_id and request.user.college_id != post.college_id:
            messages.error(request, "You can only reply to posts from your own college.")
            return redirect('alumni-connect')

        content = request.POST.get('content')
        if content and content.strip():
            AlumniReply.objects.create(
                post=post,
                author=request.user,
                content=content.strip(),
                college=request.user.college
            )
            messages.success(request, "Your reply has been added!")
        else:
            messages.error(request, "Reply cannot be empty.")
    return redirect('alumni-connect')


@company_required
def send_single_offer(request):
    if request.method == 'POST':
        # Grab the fields from the new HTML form
        student_email = request.POST.get('student_email').strip()
        drive_id = request.POST.get('drive_id')
        position = request.POST.get('position')
        package = request.POST.get('package')
        
        try:
            # 1. Get the specific drive belonging to this company
            drive = PlacementDrive.objects.get(id=drive_id, user=request.user)
            
            # 2. Find the student by their email address
            user = CustomUser.objects.filter(email=student_email, role='STUDENT').first()
            
            # 3. Validation: Does the student exist?
            if not user or not hasattr(user, 'student'):
                messages.error(request, f"No student account found matching the email: {student_email}")
                return redirect('company8')
                
            student = user.student
            
            # 4. Validation: Prevent duplicate offers
            if JobOffer.objects.filter(student=student, drive=drive).exists():
                messages.warning(request, f"An offer has already been sent to {student_email} for this drive.")
                return redirect('company8')
            
            # 5. Create the Offer record in the database
            JobOffer.objects.create(
                student=student,
                drive=drive,
                position=position,
                package=float(package)
            )
            
            # 6. Send the Email & Notification
            subject = f"Job Offer: {position} at {drive.user.username}"
            message = f"Dear {student.user.first_name},\n\nCongratulations! We are thrilled to offer you the position of {position}.\nYour compensation package will be ₹{package} LPA.\n\nPlease log in to your LaunchPad Student Dashboard to officially accept or reject this offer.\n\nBest Regards,\nThe {drive.user.username} Team"
            
            Notification.objects.create(
                user=student.user,
                title="New Job Offer!",
                message=f"You have received a job offer from {drive.user.username} for the {position} position (₹{package} LPA).",
                link="/student-dashboard/" 
            )

            # Notify the TPC Admins of the student's college
            if student.user.college:
                tpc_admins = CustomUser.objects.filter(role='TPC_ADMIN', college=student.user.college)
                for admin in tpc_admins:
                    Notification.objects.create(
                        user=admin,
                        title="New Student Placement!",
                        message=f"{student.user.first_name} received a job offer from {drive.user.username} for the {position} position ({package} LPA).",
                        link="/tpc-placed-students/"
                    )

            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [student.user.email], fail_silently=True)
            
            messages.success(request, f"Offer letter sent successfully to {student.user.first_name} ({student_email})!")
            
        except PlacementDrive.DoesNotExist:
            messages.error(request, "Invalid recruitment drive selected.")
        except Exception as e:
            messages.error(request, f"An error occurred while sending the offer: {e}")
            
    return redirect('company8')

@company_required
def send_bulk_offers(request):
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        drive_id = request.POST.get('drive_id')
        
        try:
            drive = PlacementDrive.objects.get(id=drive_id, user=request.user)
            df = pd.read_excel(excel_file)
            
            offers_sent = 0
            for index, row in df.iterrows():
                email = str(row['Email']).strip()
                position = str(row['Position']).strip()
                package = float(row['Package'])
                
                # Find the student by email
                user = CustomUser.objects.filter(email=email, role='STUDENT').first()
                if user and hasattr(user, 'student'):
                    student = user.student
                    
                    # Prevent sending duplicate offers for the same drive
                    if not JobOffer.objects.filter(student=student, drive=drive).exists():
                        JobOffer.objects.create(student=student, drive=drive, position=position, package=package)
                        
                        subject = f"Job Offer: {position} at {drive.user.username}"
                        message = f"Dear {user.first_name},\n\nCongratulations! We are thrilled to offer you the position of {position}.\nYour compensation package will be ₹{package} LPA.\n\nPlease log in to your LaunchPad Student Dashboard to officially accept or reject this offer.\n\nBest Regards,\nThe {drive.user.username} Team"
                        
                        Notification.objects.create(
                            user=student.user,
                            title="New Job Offer!",
                            message=f"You have received a job offer from {drive.user.username} for the {position} position (₹{package} LPA).",
                            link="/student-dashboard/" 
                        )

                        # Notify the TPC Admins of the student's college
                        if student.user.college:
                            tpc_admins = CustomUser.objects.filter(role='TPC_ADMIN', college=student.user.college)
                            for admin in tpc_admins:
                                Notification.objects.create(
                                    user=admin,
                                    title="New Student Placement!",
                                    message=f"{user.first_name} received a job offer from {drive.user.username} for the {position} position ({package} LPA).",
                                    link="/tpc-placed-students/"
                                )

                        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
                        offers_sent += 1
                        
            messages.success(request, f"Successfully processed and sent {offers_sent} offers via bulk upload!")
        except Exception as e:
            messages.error(request, f"Error processing file. Ensure columns are 'Email', 'Position', 'Package'. Error: {e}")
            
    return redirect('company8')


@login_required
def get_chat_messages(request, user_id):
    """Fetches chat history between the logged-in User and the selected User"""
    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver_id=user_id)) |
        (Q(sender_id=user_id) & Q(receiver=request.user))
    ).order_by('timestamp')

    msg_list = []
    for m in messages:
        msg_list.append({
            'id': m.id,
            'content': m.content if m.content else "",
            'file_url': m.attachment.url if m.attachment else None,  # 👉 Return File URL
            'file_name': m.attachment.name.split('/')[-1] if m.attachment else None, # 👉 Return File Name
            'timestamp': timezone.localtime(m.timestamp).strftime("%I:%M %p"),
            'is_me': m.sender == request.user
        })
    
    return JsonResponse({'messages': msg_list})

@login_required
def send_chat_message(request):
    """Saves a newly sent message (and optional file) to the database via AJAX"""
    if request.method == 'POST':
        # We use request.POST and request.FILES because frontend sends FormData
        receiver_id = request.POST.get('receiver_id')
        content = request.POST.get('content', '').strip()
        attachment = request.FILES.get('attachment')

        if receiver_id and (content or attachment): # Require either text OR a file
            msg = Message.objects.create(
                sender=request.user,
                receiver_id=receiver_id,
                content=content,
                attachment=attachment
            )
            return JsonResponse({
                'status': 'success',
                'message': {
                    'id': msg.id,
                    'content': msg.content,
                    'file_url': msg.attachment.url if msg.attachment else None,
                    'file_name': msg.attachment.name.split('/')[-1] if msg.attachment else None,
                    'timestamp': timezone.localtime(msg.timestamp).strftime("%I:%M %p"),
                    'is_me': True
                }
            })
    return JsonResponse({'status': 'error'}, status=400)


@login_required
@tpc_admin_required
def tpc_communications_view(request):
    """Dedicated page for TPC Admins to chat with Companies"""
    
    # Fetch all Company users to populate the contact list
    companies = CustomUser.objects.filter(role='COMPANY')
    
    context = {
        'companies': companies,
    }
    return render(request, 'pages/tpc_communications.html', context)
@login_required
@require_http_methods(["POST"])
def mark_notifications_read(request):
    """AJAX endpoint to mark all notifications as read for TPC Admins, Students, and Companies."""
    if request.user.role in ['TPC_ADMIN', 'STUDENT', 'COMPANY']:
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)



# =================================================================
# LAUNCHPAD ADMINISTRATOR VIEWS
# =================================================================

@login_required
def launchpad_admin_view(request):
    """Main dashboard for the System Administrator"""
    # Security Check: Only LaunchPad Admins allowed!
    if request.user.role != 'LAUNCHPAD_ADMIN':
        messages.error(request, "Unauthorized access.")
        return redirect('landing')
        
    # Fetch all Pending Requests
    pending_colleges = CollegeRequest.objects.filter(status='Pending').order_by('-requested_on')
    pending_companies = CompanyRequest.objects.filter(status='Pending').order_by('-requested_on')
    
    # Calculate some quick stats
    context = {
        'pending_colleges': pending_colleges,
        'pending_companies': pending_companies,
        'total_colleges': CollegePartner.objects.count(),
        'total_companies': CustomUser.objects.filter(role='COMPANY').count(),
        'total_students': CustomUser.objects.filter(role='STUDENT').count()
    }
    return render(request, 'pages/launchpad_admin.html', context)


@login_required
def process_college_request(request, req_id, action):
    """Approves/Rejects College. If Approved, creates a TPC Admin account."""
    if request.user.role != 'LAUNCHPAD_ADMIN': return redirect('landing')
    
    req = get_object_or_404(CollegeRequest, id=req_id)
    
    if action == 'approve':
        req.status = 'Approved'
        req.save()
        
        # 1. Generate Credentials
        temp_password = get_random_string(length=10)
        base_username = req.contact_email.split('@')[0]
        
        # 2. Create the TPC Admin User
        user = CustomUser.objects.create_user(
            username=f"tpc_{base_username}",
            email=req.contact_email,
            password=temp_password,
            first_name="TPC",
            last_name="Admin",
            role='TPC_ADMIN'
        )
        
        # 3. Create the CollegePartner link
        partner = CollegePartner.objects.create(
            college=req,
            contact_email=req.contact_email,
            contact_phone=req.contact_phone
        )
        user.college = partner
        user.save()
        
        # 4. Send Welcome Email
        subject = "College Registration Approved - LaunchPad"
        message = f"Welcome to LaunchPad!\n\nYour college '{req.college_name}' has been approved.\n\nHere are your TPC Admin credentials:\nUsername: {user.username}\nPassword: {temp_password}\n\nPlease log in and change your password immediately."
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [req.contact_email], fail_silently=True)
        
        messages.success(request, f"Approved! TPC Admin credentials sent to {req.contact_email}.")
        
    elif action == 'reject':
        req.status = 'Rejected'
        req.save()
        messages.warning(request, f"Request from {req.college_name} was rejected.")
        
    return redirect('launchpad-admin')


@login_required
def process_company_request(request, req_id, action):
    """Approves/Rejects Company. If Approved, creates a Company account."""
    if request.user.role != 'LAUNCHPAD_ADMIN': return redirect('landing')
    
    req = get_object_or_404(CompanyRequest, id=req_id)
    
    if action == 'approve':
        req.status = 'Approved'
        req.save()
        
        # 1. Generate Credentials
        temp_password = get_random_string(length=10)
        base_username = req.contact_email.split('@')[0]
        
        # 2. Create the Company User
        CustomUser.objects.create_user(
            username=f"hr_{base_username}",
            email=req.contact_email,
            password=temp_password,
            first_name=req.contact_name,
            last_name=req.company_name, # Storing company name in last_name for easy access
            role='COMPANY'
        )
        
        # 3. Send Welcome Email
        subject = "Company Registration Approved - LaunchPad"
        message = f"Hello {req.contact_name},\n\nYour company '{req.company_name}' has been approved to recruit on LaunchPad.\n\nHere are your Recruiter credentials:\nUsername: hr_{base_username}\nPassword: {temp_password}\n\nPlease log in and change your password immediately."
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [req.contact_email], fail_silently=True)
        
        messages.success(request, f"Approved! Recruiter credentials sent to {req.contact_email}.")
        
    elif action == 'reject':
        req.status = 'Rejected'
        req.save()
        messages.warning(request, f"Request from {req.company_name} was rejected.")
        
    return redirect('launchpad-admin')


import random
from django.contrib.auth import update_session_auth_hash

# =================================================================
# STUDENT PROFILE & PASSWORD SECURITY
# =================================================================

@login_required
@student_required
def student_profile_view(request):
    """Displays the student profile and handles profile picture uploads."""
    student = request.user.student
    
    if request.method == 'POST' and 'profile_pic' in request.FILES:
        student.profile_image = request.FILES['profile_pic']
        student.save()
        messages.success(request, "Profile picture updated successfully!")
        return redirect('student-profile')
        
    return render(request, 'pages/student_profile.html', {'student': student})


@login_required
def request_otp_view(request):
    """Generates a 6-digit OTP and emails it to the user."""
    if request.method == 'POST':
        user = request.user
        otp_code = str(random.randint(100000, 999999))
        
        # Create or update the OTP record for this user
        otp_record, created = OTPVerification.objects.get_or_create(user=user)
        otp_record.otp = otp_code
        otp_record.save()
        
        # Send Email
        subject = "LaunchPad - Your Password Reset OTP"
        message = f"Hello {user.first_name},\n\nYour OTP to change your password is: {otp_code}\n\nThis OTP is valid for 10 minutes. If you did not request this, please ignore this email."
        
        try:
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
            return JsonResponse({'status': 'success', 'message': 'OTP sent successfully to your email.'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': 'Failed to send email. Please try again.'})
            
    return JsonResponse({'status': 'error'}, status=400)


@login_required
def verify_otp_and_change_password(request):
    """Verifies the OTP and securely changes the password."""
    if request.method == 'POST':
        data = json.loads(request.body)
        otp_entered = data.get('otp')
        new_password = data.get('new_password')
        
        if len(new_password) < 8:
            return JsonResponse({'status': 'error', 'message': 'Password must be at least 8 characters long.'})
            
        try:
            otp_record = OTPVerification.objects.get(user=request.user)
            
            # Check if OTP matches and hasn't expired
            if otp_record.otp == otp_entered and otp_record.is_valid():
                # Update password
                request.user.set_password(new_password)
                request.user.save()
                
                # VERY IMPORTANT: Keep user logged in after password change
                update_session_auth_hash(request, request.user) 
                
                # Delete OTP so it can't be used again
                otp_record.delete()
                
                return JsonResponse({'status': 'success', 'message': 'Password updated successfully!'})
            else:
                return JsonResponse({'status': 'error', 'message': 'Invalid or expired OTP.'})
                
        except OTPVerification.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Please request an OTP first.'})
            
    return JsonResponse({'status': 'error'}, status=400)



@login_required
@tpc_admin_required
def tpc_student_profile_view(request, student_id):
    """Allows TPC Admin to edit a student's profile and manage blacklist status"""
    # Security: Ensure the student belongs to the TPC Admin's college
    student = get_object_or_404(Student, user__id=student_id, user__college=request.user.college)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'edit_profile':
            student.user.first_name = request.POST.get('first_name')
            student.user.last_name = request.POST.get('last_name')
            student.roll_no = request.POST.get('roll_no')
            student.branch = request.POST.get('branch')
            student.cgpa = request.POST.get('cgpa')
            
            supply_val = request.POST.get('supply')
            if supply_val is not None:
                try:
                    student.supply = int(supply_val)
                except ValueError:
                    pass
            
            student.user.save()
            student.save()
            messages.success(request, f"Profile for {student.user.first_name} updated successfully.")

        elif action == 'toggle_blacklist':
            student.is_blacklisted = not student.is_blacklisted
            student.save()
            
            # Send Notification Email
            subject = "Important Update Regarding Your LaunchPad Account"
            if student.is_blacklisted:
                messages.warning(request, f"{student.user.first_name} has been BLACKLISTED.")
                message = f"Dear {student.user.first_name},\n\nYou have been blacklisted by your TPC Admin. You are temporarily restricted from applying to new placement drives and training sessions.\n\nPlease contact your placement cell immediately for more information."
            else:
                messages.success(request, f"{student.user.first_name} has been UNBLACKLISTED.")
                message = f"Dear {student.user.first_name},\n\nYour account has been unblacklisted by your TPC Admin. You may now resume applying for drives and training sessions."
                
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [student.user.email], fail_silently=True)
            return redirect('tpc-student-profile', student_id=student.user.id)

        elif action == 'delete_student':
            student_name = f"{student.user.first_name} {student.user.last_name}"
            user_account = student.user  # grab reference before deleting
            student.delete()  # delete Student profile first
            user_account.delete()  # then delete the CustomUser account
            messages.success(request, f"Student '{student_name}' has been permanently deleted.")
            return redirect('manage-students')

        return redirect('tpc-student-profile', student_id=student.user.id)

    return render(request, 'pages/tpc_student_profile.html', {'student': student})



# =================================================================
# PLACED STUDENTS VIEWS (TPC ADMIN)
# =================================================================

from django.contrib.auth.decorators import login_required
from .decorators import tpc_admin_required
from .models import PlacementDrive, JobOffer
from django.shortcuts import render, get_object_or_404

@login_required
@tpc_admin_required
def tpc_placed_students_view(request):
    """
    Shows a list of all placement drives for the TPC Admin's college.
    Clicking on a drive will show the students placed in that drive.
    """
    drives = PlacementDrive.objects.filter(colleges=request.user.college).order_by('-drive_date').prefetch_related('offers')
    
    context = {
        'drives': drives
    }
    return render(request, 'pages/tpc_placed_students.html', context)
# --- STATISTICS VIEW ---
@login_required
@tpc_admin_required
def statistics_view(request):
    """
    View for displaying placement statistics dashboard.
    DB-driven using PlacementStatistic model.
    """
    latest_year_dict = PlacementStatistic.objects.filter(college=request.user.college).aggregate(Max('passing_year'))
    latest_year = latest_year_dict['passing_year__max']

    context = {'latest_year': latest_year}

    if latest_year:
        # --- 1. Data for the Current Year (Bar & Doughnut Charts) ---
        stats = PlacementStatistic.objects.filter(passing_year=latest_year, college=request.user.college).select_related('branch')

        branches = []
        placed_students_list = []
        total_placed = 0
        total_students = 0
        max_package = 0.0
        sum_avg_package = 0.0
        count_branches = 0

        for stat in stats:
            branches.append(stat.branch.code)
            placed_students_list.append(stat.placed_students)
            total_placed += stat.placed_students
            total_students += stat.total_students

            if stat.highest_package and float(stat.highest_package) > max_package:
                max_package = float(stat.highest_package)
            if stat.average_package:
                sum_avg_package += float(stat.average_package)
                count_branches += 1

        overall_avg = round(sum_avg_package / count_branches, 2) if count_branches > 0 else 0
        unplaced_students = total_students - total_placed

        # --- 2. Data for the Historical Trend (Line Chart) ---
        yearly_stats = PlacementStatistic.objects.filter(college=request.user.college).values('passing_year').annotate(
            yearly_total_placed=Sum('placed_students')
        ).order_by('passing_year')

        trend_years = []
        trend_placed = []

        for yearly in yearly_stats:
            trend_years.append(str(yearly['passing_year']))
            trend_placed.append(yearly['yearly_total_placed'])

        # --- 3. Pass everything to the template ---
        context.update({
            'has_data': True,
            'total_placed': total_placed,
            'max_package': max_package,
            'overall_avg': overall_avg,
            'unplaced_students': unplaced_students,

            # JSON for Charts
            'branches_json': branches,
            'placed_students_json': placed_students_list,
            'trend_years_json': trend_years,
            'trend_placed_json': trend_placed,
        })
    else:
        context['has_data'] = False

    return render(request, 'pages/statistics.html', context)


@login_required
@tpc_admin_required
def tpc_drive_placed_students_view(request, drive_id):
    """Shows the job offers (placed students) for a specific drive."""
    drive = get_object_or_404(PlacementDrive, id=drive_id, colleges=request.user.college)
    offers = JobOffer.objects.filter(drive=drive).select_related('student__user').order_by('-package', '-sent_on')
    
    context = {
        'drive': drive,
        'offers': offers
    }
    return render(request, 'pages/tpc_drive_placed_students.html', context)
@login_required
@tpc_admin_required
def upload_statistics(request):
    if request.method == 'POST' and request.FILES.get('excel_file'):
        import openpyxl
        excel_file = request.FILES['excel_file']
        try:
            wb = openpyxl.load_workbook(excel_file)
            ws = wb.active
            headers = [str(cell.value).strip() if cell.value else '' for cell in ws[1]]

            required = ['Year', 'Branch Code', 'Branch Name', 'Total Students', 'Placed Students', 'Highest Package', 'Average Package']
            missing = [h for h in required if h not in headers]
            if missing:
                messages.error(request, f"Missing columns: {', '.join(missing)}")
                return redirect('upload-statistics')

            idx = {h: headers.index(h) for h in required}
            created, updated = 0, 0

            for row in ws.iter_rows(min_row=2, values_only=True):
                if not any(row):
                    continue
                try:
                    year        = int(row[idx['Year']])
                    branch_code = str(row[idx['Branch Code']]).strip()
                    branch_name = str(row[idx['Branch Name']]).strip()
                    total       = int(row[idx['Total Students']] or 0)
                    placed      = int(row[idx['Placed Students']] or 0)
                    highest     = float(row[idx['Highest Package']] or 0)
                    average     = float(row[idx['Average Package']] or 0)

                    branch, _ = Branch.objects.get_or_create(
                        code=branch_code,
                        defaults={'name': branch_name}
                    )

                    stat, was_created = PlacementStatistic.objects.update_or_create(
                        branch=branch,
                        passing_year=year,
                        college=request.user.college,
                        defaults={
                            'total_students': total,
                            'placed_students': placed,
                            'highest_package': highest,
                            'average_package': average,
                        }
                    )
                    if was_created:
                        created += 1
                    else:
                        updated += 1

                except Exception as row_err:
                    messages.warning(request, f"Skipped a row due to error: {row_err}")

            messages.success(request, f"Upload complete! {created} records created, {updated} records updated.")
        except Exception as e:
            messages.error(request, f"Failed to process file: {e}")

        return redirect('upload-statistics')

    all_stats = PlacementStatistic.objects.filter(college=request.user.college).select_related('branch').order_by('-passing_year', 'branch__code')
    return render(request, 'pages/upload_statistics.html', {'stats': all_stats})
