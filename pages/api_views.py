from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from django.shortcuts import get_object_or_404
from .models import PlacementDrive, JobApplication, Student, StudentResume, CustomUser, TrainingSession, AlumniPost, AlumniReply, Notification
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
            return PlacementDrive.objects.filter(status='Approved', colleges=self.request.user.college).order_by('-created_at')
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
            
        serializer = AlumniPostSerializer(posts, many=True)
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
