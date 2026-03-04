from rest_framework import serializers
from .models import CustomUser, Student, PlacementDrive, JobApplication, StudentResume, Lab, LabSchedule, TrainingSession, AlumniPost, AlumniReply, Notification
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

class TrainingSessionSerializer(serializers.ModelSerializer):
    is_registered = serializers.SerializerMethodField()

    class Meta:
        model = TrainingSession
        fields = ['id', 'topic', 'description', 'trainer_name', 'date', 'category', 'study_material_link', 'assessment_link', 'created_at', 'is_registered']

    def get_is_registered(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                # We need to check if the student associated with the user is in the registered_students list
                student = Student.objects.get(user=request.user)
                return obj.registered_students.filter(user=student.user).exists()
            except Student.DoesNotExist:
                return False
        return False

class AlumniReplySerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', read_only=True)
    author_profile_image = serializers.SerializerMethodField()

    class Meta:
        model = AlumniReply
        fields = ['id', 'content', 'author_name', 'author_profile_image', 'created_at']

    def get_author_profile_image(self, obj):
        try:
            student = Student.objects.get(user=obj.author)
            if student.profile_image and hasattr(student.profile_image, 'url'):
                request = self.context.get('request')
                if request:
                    return request.build_absolute_uri(student.profile_image.url)
                return student.profile_image.url
        except Student.DoesNotExist:
            pass
        return None

class AlumniPostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', read_only=True)
    author_profile_image = serializers.SerializerMethodField()
    replies = AlumniReplySerializer(many=True, read_only=True)

    class Meta:
        model = AlumniPost
        fields = ['id', 'content', 'author_name', 'author_profile_image', 'created_at', 'replies']

    def get_author_profile_image(self, obj):
        try:
            student = Student.objects.get(user=obj.author)
            if student.profile_image and hasattr(student.profile_image, 'url'):
                request = self.context.get('request')
                if request:
                    return request.build_absolute_uri(student.profile_image.url)
                return student.profile_image.url
        except Student.DoesNotExist:
            pass
        return None

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'title', 'message', 'is_read', 'created_at', 'link']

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
