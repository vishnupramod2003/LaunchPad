from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .forms import CollegeRequestForm, CollegePartnerForm, ResumeForm
from .models import CollegePartner, PlacementDrive, JobApplication, StudentResume
from django.contrib.auth import logout, authenticate, login
from django.contrib.auth.decorators import login_required
import io
from django.db import transaction, IntegrityError
from .forms import StudentDataUploadForm, PlacementDriveForm, TrainingSessionForm
from .models import Student, CustomUser, TrainingSession
import csv
from django.contrib.auth.forms import UserCreationForm
from django.core.mail import send_mail, send_mass_mail
from django.contrib.auth.forms import AuthenticationForm
from .decorators import tpc_admin_required, student_required, company_required
from django.conf import settings
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from textwrap import wrap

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

    # --- 4. Render Template ---
    context = {
        'form': form,
        'drives': drives,
        'candidates': candidates,
        'all_colleges': all_colleges,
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
                        # ... (Extract data from row as before) ...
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
                                branch=branch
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
                        # --- End of email sending code ---
                        
                        created_count += 1

                    # ... (Keep your existing except blocks for error handling) ...
                    except IntegrityError as e:
                         errors.append(f"Row {i+2}: Error creating user '{user_id}'. Likely duplicate username or email. ({e})")
                    except IndexError:
                        errors.append(f"Row {i+2}: Incorrect number of columns.")
                    except ValueError as e:
                         errors.append(f"Row {i+2}: Invalid data format (e.g., CGPA). ({e})")
                    except Exception as e:
                        errors.append(f"Row {i+2}: An unexpected error occurred: {e}")

                # ... (Keep your feedback messages code) ...

            except Exception as e:
                messages.error(request, f"Error reading or processing CSV file: {e}")
            
            return redirect('manage-students')

    # ... (Keep the GET request handling) ...
    students = Student.objects.filter(user__college=request.user.college).select_related('user').prefetch_related('resume')
    context = { 'students': students, 'upload_form': upload_form }
    return render(request, 'pages/manage-students.html', context)

@tpc_admin_required
def placement_applications_view(request):
    # Fetch all applications, ordered by newest first, filtered by college
    applications = JobApplication.objects.filter(student__user__college=request.user.college).select_related('student__user', 'drive')
    
    context = {
        'applications': applications
    }
    return render(request, 'pages/placement-applications.html', context)

@student_required
def student_dashboard_view(request):
    # Fetch approved drives that target the student's college
    approved_drives = PlacementDrive.objects.filter(
        status='Approved', colleges=request.user.college
    ).order_by('-created_at').distinct()
    return render(request, 'pages/studentdashboard.html', {'drives': approved_drives})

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

@tpc_admin_required
def tpc_admin_view(request):
    # Only show pending drives that target this TPC admin's college
    pending_drives = PlacementDrive.objects.filter(
        status='Pending', colleges=request.user.college
    ).order_by('-created_at').distinct()
    return render(request, 'pages/tpc-admin.html', {'pending_drives': pending_drives})

def logout_view(request):
    # 1. Add the message to the session FIRST
    messages.info(request, "You have been successfully logged out.")
    
    # 2. Then, log the user out
    logout(request)
    
    # 3. Finally, redirect
    return redirect('landing')




def landing_redirect_view(request):
    if request.user.is_authenticated:
        # Redirect based on user role
        if request.user.role == CustomUser.Role.STUDENT:
            return redirect('student-dashboard')
        elif request.user.role == CustomUser.Role.TPC_ADMIN:
            return redirect('tpc-admin')
        elif request.user.role == CustomUser.Role.COMPANY:
            return redirect('company8')
        else:
            # Fallback to student dashboard
            return redirect('student-dashboard')
    else:
        # If they are not logged in, show the normal landing page
        return render(request, 'pages/sample22.html')
    

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            # Redirect to login page after successful registration
            return redirect('login') 
    else:
        form = UserCreationForm()
    # Assuming you have a register.html template
    return render(request, 'pages/register.html', {'form': form})


def custom_login_view(request):
    """
    Custom login view with role-based redirection.
    Redirects users to different dashboards based on their role.
    """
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
                else:
                    # Default fallback
                    return redirect('student-dashboard')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    
    return render(request, 'pages/login.html', {'form': form})


@login_required
@tpc_admin_required
def approve_drive_view(request, drive_id):
    """
    View to approve or reject a recruitment drive.
    Only accessible by TPC admins.
    """
    try:
        drive = PlacementDrive.objects.get(id=drive_id)
    except PlacementDrive.DoesNotExist:
        messages.error(request, "Recruitment drive not found.")
        return redirect('tpc-admin')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            drive.status = 'Approved'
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

        # --- 1. Send Email Notification to the COMPANY ---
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
                eligible_students = Student.objects.filter(
                    cgpa__gte=drive.minimum_cgpa,
                    user__college__in=drive.colleges.all()
                ).select_related('user')
                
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
                    messages.success(request, f"Notified {eligible_students.count()} eligible students via email.")
                    
            except Exception as e:
                print(f"❌ Error sending emails to students: {e}")
                messages.error(request, f"Drive approved, but an error occurred while notifying students.")

    return redirect('tpc-admin')


def poster_generation_view(request):
    """
    View for generating placement posters with database-driven student data.
    Fetches placement records and prepares data for the poster template.
    """
    from .models import Placement
    from urllib.parse import quote_plus
    
    # Fetch all placements from database
    placement_records = Placement.objects.select_related('student__user').all()
    
    placements = []
    for i, p in enumerate(placement_records):
        # Use student's actual data
        name = f"{p.student.user.first_name} {p.student.user.last_name}"
        
        # Improved image URL handling
        if p.profile_image:
            # Build absolute URL for the image
            if hasattr(p.profile_image, 'url'):
                image = request.build_absolute_uri(p.profile_image.url)
            else:
                image = str(p.profile_image)
        else:
            # More reliable fallback with proper encoding
            encoded_name = quote_plus(name)
            image = f"https://ui-avatars.com/api/?name={encoded_name}&background=0d9488&color=fff&size=200"
        
        # Extract year from placement date
        # Note: Student model doesn't have branch field, using 'CSE' as placeholder
        placements.append({
            'id': i,
            'name': name,
            'company': p.company_name,
            'role': p.role,
            'package': float(p.package),
            'branch': 'CSE',  # Placeholder - add branch field to Student model if needed
            'year': p.placed_date.year,
            'image': image
        })
    
    # Sort by package desc to ensure highest packages appear first
    placements.sort(key=lambda x: x['package'], reverse=True)
    
    return render(request, 'pages/poster.html', {'placements': placements})


def statistics_view(request):
    """
    View for displaying placement statistics dashboard.
    Data is hardcoded in the template.
    """
    return render(request, 'pages/statistics.html')


# ============ LAB MANAGEMENT API ENDPOINTS ============

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from .models import Lab, LabSchedule
from .serializers import serialize_lab, serialize_lab_schedule
from datetime import datetime
import json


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
            labs = Lab.objects.filter(id=lab_id)
        else:
            labs = Lab.objects.all()
        
        # Define available slots
        available_slots = [
            "09:00-11:00",
            "11:00-13:00",
            "14:00-16:00",
            "16:00-18:00",
            "18:00-20:00"
        ]
        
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
            lab = Lab.objects.get(id=lab_id)
        except Lab.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': f'Lab with ID {lab_id} does not exist'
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
                'booked_by': existing_booking.booked_by
            }, status=409)  # 409 Conflict
        
        # Create the booking
        booking = LabSchedule.objects.create(
            lab=lab,
            date=date,
            slot=slot,
            booked_by=booked_by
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
            lab = Lab.objects.get(id=lab_id)
        except Lab.DoesNotExist:
            return JsonResponse({
                'error': f'Lab with ID {lab_id} does not exist'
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
        labs = Lab.objects.all().order_by('id')
        labs_data = [serialize_lab(lab) for lab in labs]
        
        return JsonResponse({
            'success': True,
            'labs': labs_data
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)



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

    # 2. Create Response Object (PDF)
    response = HttpResponse(content_type='application/pdf')
    filename = f"Resume_{student.user.first_name}_{student.user.last_name}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    # 3. Initialize Canvas
    p = canvas.Canvas(response, pagesize=letter)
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

    # 4. Save and Return
    p.showPage()
    p.save()
    return response


@login_required
@tpc_admin_required
def manage_training(request):
    if request.method == 'POST':
        form = TrainingSessionForm(request.POST)
        if form.is_valid():
            # 1. Save the training session
            session = form.save()
            
            # 2. Get all students to notify them
            students = Student.objects.select_related('user').all()
            
            if students.exists():
                print(f"--- Sending Training Notification to {students.count()} students ---")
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

            messages.success(request, f"Training session '{session.topic}' scheduled and students notified!")
            return redirect('manage-training')
        else:
            messages.error(request, "Error creating session. Please check the form.")
    else:
        form = TrainingSessionForm()

    # Fetch existing sessions to display in a table
    sessions = TrainingSession.objects.all().order_by('-date')
    
    return render(request, 'pages/manage_training.html', {'form': form, 'sessions': sessions})