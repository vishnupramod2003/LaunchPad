from django.test import TestCase, Client
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from .models import CustomUser, Student, PlacementDrive, JobApplication
from rest_framework.authtoken.models import Token
import datetime

class StudentAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        
        # Create Student User
        self.student_user = CustomUser.objects.create_user(
            username='student1', password='password123', role=CustomUser.Role.STUDENT,
            first_name='John', last_name='Doe'
        )
        self.student = Student.objects.create(user=self.student_user, roll_no='CS101', cgpa=8.5)
        
        # Create Company User and Drive
        self.company_user = CustomUser.objects.create_user(
            username='google', password='password123', role=CustomUser.Role.COMPANY,
            first_name='Google'
        )
        self.drive = PlacementDrive.objects.create(
            user=self.company_user, drive_name='Summer Internship', 
            drive_date=datetime.date.today(), position='SDE', minimum_cgpa=8.0, 
            status='Approved', job_description='Coding'
        )
        
        # URLS
        self.login_url = reverse('api-login')
        self.dashboard_url = reverse('api-dashboard')
        self.apply_url = reverse('api-apply', args=[self.drive.id])
        self.my_apps_url = reverse('api-my-applications')
        self.resume_url = reverse('api-resume')

    def test_login_success(self):
        data = {'username': 'student1', 'password': 'password123'}
        response = self.client.post(self.login_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertIn('user_id', response.data)

    def test_student_dashboard_access(self):
        # Authenticate
        user = self.student_user
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)
        
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['drive_name'], 'Summer Internship')

    def test_apply_drive(self):
        # Authenticate
        token = Token.objects.create(user=self.student_user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)
        
        # Apply
        response = self.client.post(self.apply_url)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(JobApplication.objects.filter(student=self.student, drive=self.drive).exists())
        
        # Duplicate Apply
        response = self.client.post(self.apply_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resume_create_update(self):
        # Authenticate
        token = Token.objects.create(user=self.student_user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)
        
        data = {
            'summary': 'I am a coder',
            'technical_skills': 'Python, Django',
            'projects': 'Library System',
            'education': 'B.Tech',
            'achievements': 'Hackathon Winner'
        }
        
        # PUT (Create/Update)
        response = self.client.put(self.resume_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['summary'], 'I am a coder')
