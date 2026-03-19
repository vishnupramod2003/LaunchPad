from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from django.shortcuts import get_object_or_404
from django.db.models import Q
from .models import PlacementDrive, JobApplication, Student, StudentResume, CustomUser, TrainingSession, AlumniPost, AlumniReply, Notification, OTPVerification
import random
from .utils import send_mail_async as send_mail
from django.conf import settings as django_settings
from .serializers import (
    LoginSerializer, PlacementDriveSerializer, JobApplicationSerializer, 
    ResumeSerializer, StudentSerializer, TrainingSessionSerializer,
    AlumniPostSerializer, AlumniReplySerializer, NotificationSerializer
)

class LoginAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data
            print(f"DEBUG: Login attempt for user: {user.username}, Role: {user.role}")
            if user.role != CustomUser.Role.STUDENT:
                print("DEBUG: Role validation failed")
                return Response(
                    {"error": "Only students can use the mobile app"}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            token, created = Token.objects.get_or_create(user=user)
            print(f"DEBUG: Token generated: {token.key}")
            
            # Get or Create Student Profile to avoid 404 errors
            # NOTE: roll_no is UNIQUE. We must generate a unique fallback.
            defaults = {
                'roll_no': f'PENDING_{user.id}', 
                'cgpa': 0.0
            }
            
            student, created = Student.objects.get_or_create(
                user=user,
                defaults=defaults
            )
            
            return Response({
                "token": token.key,
                "user_id": user.pk,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "roll_no": student.roll_no
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class StudentDashboardAPI(generics.ListAPIView):
    """
    Returns list of all APPROVED placement drives.
    """
    serializer_class = PlacementDriveSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        student = get_object_or_404(Student, user=self.request.user)
        # If the student is linked to a college (via custom user), filter drives by college.
        # Otherwise, if for some reason they aren't, return none or all. Usually, they are.
        # Following the web dashboard logic: 
        if self.request.user.college:
            return PlacementDrive.objects.filter(
                status='Approved', 
                colleges=self.request.user.college,
                allowed_supplies__gte=student.supply
            ).filter(
                Q(minimum_cgpa__isnull=True) | Q(minimum_cgpa__lte=student.cgpa)
            ).order_by('-created_at')
        # Fallback if college is not set but student exists? Let's just return all approved or none.
        # Returning none is safer to prevent leaking other college drives.
        return PlacementDrive.objects.none()

class ApplyDriveAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, drive_id):
        drive = get_object_or_404(PlacementDrive, id=drive_id)
        student = get_object_or_404(Student, user=request.user)

        # Check for duplication
        if JobApplication.objects.filter(student=student, drive=drive).exists():
            return Response(
                {"error": "You have already applied for this drive"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check CGPA eligibility
        if drive.minimum_cgpa is not None and student.cgpa < drive.minimum_cgpa:
            return Response(
                {"error": f"Not Eligible. Minimum CGPA required is {drive.minimum_cgpa}, but your CGPA is {student.cgpa}."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # Check active supplies eligibility
        if student.supply > drive.allowed_supplies:
            return Response(
                {"error": f"Not Eligible. Maximum allowed supplies is {drive.allowed_supplies}, but you have {student.supply}."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create application
        application = JobApplication.objects.create(student=student, drive=drive)
        serializer = JobApplicationSerializer(application)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class MyApplicationsAPI(generics.ListAPIView):
    """
    Returns list of applications made by the logged-in student.
    """
    serializer_class = JobApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        student = get_object_or_404(Student, user=self.request.user)
        return JobApplication.objects.filter(student=student).order_by('-applied_on')

class ResumeAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        student = get_object_or_404(Student, user=request.user)
        resume, created = StudentResume.objects.get_or_create(student=student)
        serializer = ResumeSerializer(resume)
        return Response(serializer.data)

    def put(self, request):
        student = get_object_or_404(Student, user=request.user)
        resume, created = StudentResume.objects.get_or_create(student=student)
        serializer = ResumeSerializer(resume, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class StudentTrainingAPI(generics.ListAPIView):
    """
    Returns list of all available training sessions.
    """
    serializer_class = TrainingSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.college:
            return TrainingSession.objects.filter(college=self.request.user.college).order_by('-date')
        return TrainingSession.objects.none()

class RegisterTrainingAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, session_id):
        student = get_object_or_404(Student, user=request.user)
        session = get_object_or_404(TrainingSession, id=session_id)

        # Check college mismatch just in case
        if session.college and session.college != request.user.college:
            return Response(
                {"error": "This training session does not belong to your college."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Register the student
        if session.registered_students.filter(user=student.user).exists():
            return Response(
                {"message": "You are already registered for this session."},
                status=status.HTTP_200_OK
            )

        session.registered_students.add(student)
        return Response(
            {"message": "Successfully registered for the training session."},
            status=status.HTTP_201_CREATED
        )

class AlumniPostAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.college:
            posts = AlumniPost.objects.filter(college=request.user.college).prefetch_related('replies').order_by('-created_at')
        else:
            posts = AlumniPost.objects.none()
            
        serializer = AlumniPostSerializer(posts, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        serializer = AlumniPostSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user, college=request.user.college)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class AlumniReplyAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, post_id):
        # Verify post belongs to the user's college
        if request.user.college:
            post = get_object_or_404(AlumniPost, id=post_id, college=request.user.college)
        else:
            return Response({"error": "You do not belong to a college."}, status=status.HTTP_403_FORBIDDEN)
            
        serializer = AlumniReplySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user, post=post, college=request.user.college)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class NotificationListAPI(generics.ListAPIView):
    """
    Returns list of notifications for the logged-in student.
    """
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')

class MarkNotificationReadAPI(APIView):
    """
    Marks all notifications for the logged-in student as read.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({"status": "success"})


class ProfilePhotoAPI(APIView):
    """
    GET: Returns the current profile photo URL.
    POST: Accepts a multipart file upload ('profile_pic') and saves it.
    """
    permission_classes = [permissions.IsAuthenticated]
    # Allow multipart file uploads
    from rest_framework.parsers import MultiPartParser, FormParser
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        student = get_object_or_404(Student, user=request.user)
        profile_image_url = None
        if student.profile_image:
            if hasattr(student.profile_image, 'url'):
                profile_image_url = request.build_absolute_uri(student.profile_image.url)
            else:
                profile_image_url = str(student.profile_image)
        return Response({"profile_image_url": profile_image_url})

    def post(self, request):
        student = get_object_or_404(Student, user=request.user)
        if 'profile_pic' not in request.FILES:
            return Response(
                {"error": "No file provided. Send 'profile_pic' as a file field."},
                status=status.HTTP_400_BAD_REQUEST
            )
        student.profile_image = request.FILES['profile_pic']
        student.save()
        profile_image_url = request.build_absolute_uri(student.profile_image.url)
        return Response({
            "message": "Profile picture updated successfully!",
            "profile_image_url": profile_image_url
        })


class RequestOTPAPI(APIView):
    """Generates a 6-digit OTP and emails it to the authenticated user."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        otp_code = str(random.randint(100000, 999999))

        # Create or update OTP record
        otp_record, created = OTPVerification.objects.get_or_create(user=user)
        otp_record.otp = otp_code
        otp_record.save()

        # Send Email
        subject = "LaunchPad - Your Password Reset OTP"
        message = (
            f"Hello {user.first_name},\n\n"
            f"Your OTP to change your password is: {otp_code}\n\n"
            "This OTP is valid for 10 minutes. If you did not request this, please ignore this email."
        )

        try:
            send_mail(subject, message, django_settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
            return Response({"status": "success", "message": "OTP sent successfully to your email."})
        except Exception:
            return Response(
                {"status": "error", "message": "Failed to send email. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ChangePasswordAPI(APIView):
    """Verifies the OTP and changes the user's password."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        otp_entered = request.data.get('otp', '')
        new_password = request.data.get('new_password', '')

        if len(new_password) < 8:
            return Response(
                {"status": "error", "message": "Password must be at least 8 characters long."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            otp_record = OTPVerification.objects.get(user=request.user)

            if otp_record.otp == otp_entered and otp_record.is_valid():
                request.user.set_password(new_password)
                request.user.save()

                # Re-generate token so the app stays authenticated
                Token.objects.filter(user=request.user).delete()
                new_token = Token.objects.create(user=request.user)

                # Delete OTP so it can't be reused
                otp_record.delete()

                return Response({
                    "status": "success",
                    "message": "Password updated successfully!",
                    "new_token": new_token.key
                })
            else:
                return Response(
                    {"status": "error", "message": "Invalid or expired OTP."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except OTPVerification.DoesNotExist:
            return Response(
                {"status": "error", "message": "Please request an OTP first."},
                status=status.HTTP_400_BAD_REQUEST
            )

class ForgotPasswordAPI(APIView):
    """Generates a password reset link and emails it to the user. Same logic as web app."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email', '').strip()
        
        # We always respond with success to prevent email enumeration
        response_data = {"status": "success", "message": "If an account with that email exists, we have sent a password reset link."}
        
        from .models import PasswordResetToken
        from django.utils.crypto import get_random_string
        
        try:
            user = CustomUser.objects.get(email=email)

            # Invalidate any previous unused tokens for this user
            PasswordResetToken.objects.filter(user=user, is_used=False).delete()

            # Create a new secure token
            token = get_random_string(48)
            PasswordResetToken.objects.create(user=user, token=token)

            # Build the reset URL - this requires BASE_URL or request context
            # Flutter app hits /api/v1/forgot-password/
            # We want to send them the web app link: /reset-password/<token>/
            reset_url = request.build_absolute_uri(f'/reset-password/{token}/')

            # Send the email
            subject = 'LaunchPad – Password Reset Request'
            body = (
                f"Hi {user.first_name or user.username},\n\n"
                f"We received a request to reset your LaunchPad password.\n\n"
                f"Please click the link below to verify your email and set a new password:\n"
                f"{reset_url}\n\n"
                f"If you did not request this, you can safely ignore this email.\n\n"
                f"Best regards,\nThe LaunchPad Team"
            )

            send_mail(subject, body, django_settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)

        except CustomUser.DoesNotExist:
            pass  # Fail silently to prevent user enumeration
        except Exception as e:
            print(f"Error in ForgotPasswordAPI sending email: {e}")
            
        return Response(response_data)

