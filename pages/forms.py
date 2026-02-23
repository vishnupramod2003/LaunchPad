from django import forms
from .models import CollegeRequest, CollegePartner, PlacementDrive, StudentResume
from django.core.exceptions import ValidationError
from django.contrib.auth.forms import AuthenticationForm
from .models import Student, TrainingSession, Announcement

# Define your CSS classes in a variable for easy reuse
tailwind_input_classes = "w-full px-4 py-2 rounded-lg bg-[#1e293b] border border-[#334155] text-white focus:outline-none focus:ring-2 focus:ring-emerald-400"

class CollegeRequestForm(forms.ModelForm):
    class Meta:
        model = CollegeRequest
        fields = ['college_name', 'contact_email', 'contact_phone', 'aicte_number']
        widgets = {
            'college_name': forms.TextInput(attrs={'class': tailwind_input_classes}),
            'contact_email': forms.EmailInput(attrs={'class': tailwind_input_classes}),
            'contact_phone': forms.TextInput(attrs={'class': tailwind_input_classes}),
            'aicte_number': forms.TextInput(attrs={'class': tailwind_input_classes}),
        }

    def clean_contact_phone(self):
        phone_number = self.cleaned_data.get('contact_phone')
        if not phone_number.isdigit():
            raise ValidationError("Phone number must contain only digits.")
        if len(phone_number) != 10:
            raise ValidationError("Phone number must be exactly 10 digits long.")
        return phone_number
    


class CollegePartnerForm(forms.Form):
    college = forms.ModelChoiceField(
        queryset=CollegeRequest.objects.filter(status='Approved'),
        label="Choose Your College",
        empty_label="Select a college",
        widget=forms.Select(attrs={'class': tailwind_input_classes})
    )
    contact_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': tailwind_input_classes})
    )
    contact_phone = forms.CharField(
        widget=forms.TextInput(attrs={'class': tailwind_input_classes})
    )

    def clean(self):
        cleaned_data = super().clean()
        college = cleaned_data.get("college")
        email = cleaned_data.get("contact_email")
        phone = cleaned_data.get("contact_phone")

        if college and email and phone:
            # This validation logic is still correct
            if college.contact_email != email or college.contact_phone != phone:
                raise ValidationError(
                    "The contact email or phone number does not match the approved record for this college."
                )
        return cleaned_data
    


class StudentDataUploadForm(forms.Form):
    file = forms.FileField(label="Select CSV/Excel File", help_text="Upload a .csv file.")

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Basic check for CSV extension
            if not file.name.lower().endswith('.csv'):
                raise forms.ValidationError("Please upload a valid .csv file.")
        return file
    

class StudentAuthenticationForm(AuthenticationForm):
    def clean(self):
        cleaned_data = super().clean()
        user = self.user_cache # Get the authenticated user from the parent form

        if user is not None:
            # Check if a Student profile exists for this user
            try:
                student_profile = user.student # Assumes related_name is 'student' or default
            except Student.DoesNotExist:
                # If no Student profile exists, raise a validation error
                raise ValidationError(
                    "No student profile found for this account. Please contact administration.",
                    code='no_student_profile'
                )
        return cleaned_data


class PlacementDriveForm(forms.ModelForm):
    """Form for creating recruitment drives"""
    class Meta:
        model = PlacementDrive
        fields = ['drive_name', 'drive_date', 'position', 'minimum_cgpa', 'job_description']
        widgets = {
            'drive_name': forms.TextInput(attrs={'class': tailwind_input_classes, 'placeholder': 'e.g., Summer Internship 2025'}),
            'drive_date': forms.DateInput(attrs={'class': tailwind_input_classes, 'type': 'date'}),
            'position': forms.TextInput(attrs={'class': tailwind_input_classes, 'placeholder': 'e.g., Software Engineer'}),
            'minimum_cgpa': forms.NumberInput(attrs={'class': tailwind_input_classes, 'step': '0.01', 'min': '0', 'max': '10', 'placeholder': 'e.g., 7.5'}),
            'job_description': forms.Textarea(attrs={'class': tailwind_input_classes, 'rows': 4, 'placeholder': 'Describe the role, requirements, and responsibilities...'}),
        }
        labels = {
            'drive_name': 'Drive Name',
            'drive_date': 'Drive Date',
            'position': 'Position',
            'minimum_cgpa': 'Minimum CGPA',
            'job_description': 'Job Description',
        }


class ResumeForm(forms.ModelForm):
    class Meta:
        model = StudentResume
        fields = ['summary', 'technical_skills', 'projects', 'education', 'achievements']
        widgets = {
            'summary': forms.Textarea(attrs={'class': 'w-full p-3 rounded bg-gray-700 border border-gray-600 text-white', 'rows': 3}),
            'technical_skills': forms.Textarea(attrs={'class': 'w-full p-3 rounded bg-gray-700 border border-gray-600 text-white', 'rows': 2, 'placeholder': 'e.g. Python, Java, Django'}),
            'projects': forms.Textarea(attrs={'class': 'w-full p-3 rounded bg-gray-700 border border-gray-600 text-white', 'rows': 5}),
            'education': forms.Textarea(attrs={'class': 'w-full p-3 rounded bg-gray-700 border border-gray-600 text-white', 'rows': 3}),
            'achievements': forms.Textarea(attrs={'class': 'w-full p-3 rounded bg-gray-700 border border-gray-600 text-white', 'rows': 3}),
        }


class TrainingSessionForm(forms.ModelForm):
    class Meta:
        model = TrainingSession
        fields = ['topic', 'category', 'trainer_name', 'date', 'description', 'study_material_link', 'assessment_link']
        widgets = {
            'topic': forms.TextInput(attrs={'class': 'w-full p-2 border rounded', 'placeholder': 'e.g., Advanced Python Interview Prep'}),
            'category': forms.Select(attrs={'class': 'w-full p-2 border rounded'}),
            'trainer_name': forms.TextInput(attrs={'class': 'w-full p-2 border rounded', 'placeholder': 'e.g., John Doe'}),
            # 'datetime-local' gives us a native calendar/clock picker in the browser
            'date': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'w-full p-2 border rounded'}),
            'description': forms.Textarea(attrs={'class': 'w-full p-2 border rounded', 'rows': 3, 'placeholder': 'What will be covered?'}),
            'study_material_link': forms.URLInput(attrs={'class': 'w-full p-2 border rounded', 'placeholder': 'Google Drive / Meeting Link'}),
            'assessment_link': forms.URLInput(attrs={'class': 'w-full p-2 border rounded', 'placeholder': 'HackerRank / Google Form Link'}),
        }


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'message']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full p-2 border rounded', 'placeholder': 'e.g., Important: Infosys Drive Tomorrow'}),
            'message': forms.Textarea(attrs={'class': 'w-full p-2 border rounded', 'rows': 4, 'placeholder': 'Type your announcement here...'}),
        }
