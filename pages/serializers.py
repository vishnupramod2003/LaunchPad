from rest_framework import serializers
from .models import CustomUser, Student, PlacementDrive, JobApplication, StudentResume, Lab, LabSchedule
from django.contrib.auth import authenticate

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'role']

class StudentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Student
        fields = ['user', 'roll_no', 'cgpa', 'resume_url', 'profile_picture_url']

class PlacementDriveSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='user.first_name', read_only=True)
    is_applied = serializers.SerializerMethodField()
    
    class Meta:
        model = PlacementDrive
        fields = ['id', 'drive_name', 'company_name', 'drive_date', 'position', 'minimum_cgpa', 'job_description', 'status', 'created_at', 'is_applied']

    def get_is_applied(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            # Check if current user (student) has applied
            try:
                # We need to access the Student object related to the User
                return JobApplication.objects.filter(student__user=request.user, drive=obj).exists()
            except:
                return False
        return False

class JobApplicationSerializer(serializers.ModelSerializer):
    drive = PlacementDriveSerializer(read_only=True)
    
    class Meta:
        model = JobApplication
        fields = ['id', 'drive', 'applied_on', 'status']

class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentResume
        fields = ['summary', 'technical_skills', 'projects', 'education', 'achievements', 'updated_at']

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(**data)
        if user and user.is_active:
            return user
        raise serializers.ValidationError("Incorrect Credentials")

def serialize_lab(lab):
    return {
        'id': lab.id,
        'name': lab.name,
    }

def serialize_lab_schedule(schedule):
    return {
        'id': schedule.id,
        'lab_id': schedule.lab.id,
        'lab_name': schedule.lab.name,
        'date': schedule.date.isoformat(),
        'slot': schedule.slot,
        'booked_by': schedule.booked_by,
        'created_at': schedule.created_at.isoformat()
    }
