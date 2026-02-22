from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from django.shortcuts import get_object_or_404
from .models import PlacementDrive, JobApplication, Student, StudentResume, CustomUser
from .serializers import (
    LoginSerializer, PlacementDriveSerializer, JobApplicationSerializer, 
    ResumeSerializer, StudentSerializer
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
        return PlacementDrive.objects.filter(status='Approved').order_by('-created_at')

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
