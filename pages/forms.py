from django import forms
from .models import CollegeRequest, CollegePartner, PlacementDrive, StudentResume
from django.core.exceptions import ValidationError
from django.contrib.auth.forms import AuthenticationForm
from .models import Student, TrainingSession, Announcement

# Define your CSS classes in a variable for easy reuse. 
# We use custom utility classes or inject them directly. To support the global theme, 
# we rely on CSS variables for background and text.
tailwind_input_classes = "w-full px-4 py-2 rounded-xl focus:outline-none focus:ring-1 transition-all"
tailwind_input_style = "background-color: var(--bg-primary); border: 1px solid var(--border-color); color: var(--text-primary);"

common_attrs = {
    'class': tailwind_input_classes,
    'style': tailwind_input_style + ' margin-top: 0.5rem;'
}

class CollegeRequestForm(forms.ModelForm):
    class Meta:
        model = CollegeRequest
        fields = ['college_name', 'contact_email', 'contact_phone', 'aicte_number']
        widgets = {
            'college_name': forms.TextInput(attrs=common_attrs),
            'contact_email': forms.EmailInput(attrs=common_attrs),
            'contact_phone': forms.TextInput(attrs=common_attrs),
            'aicte_number': forms.TextInput(attrs=common_attrs),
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
        widget=forms.Select(attrs=common_attrs)
    )
    contact_email = forms.EmailField(
        widget=forms.EmailInput(attrs=common_attrs)
    )
    contact_phone = forms.CharField(
        widget=forms.TextInput(attrs=common_attrs)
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
        fields = ['drive_name', 'drive_date', 'position', 'drive_lpa', 'minimum_cgpa', 'allowed_supplies', 'job_description']
        widgets = {
            'drive_name': forms.TextInput(attrs={**common_attrs, 'placeholder': 'e.g., Summer Internship 2025'}),
            'drive_date': forms.DateInput(attrs={**common_attrs, 'type': 'date'}),
            'position': forms.TextInput(attrs={**common_attrs, 'placeholder': 'e.g., Software Engineer'}),
            'drive_lpa': forms.NumberInput(attrs={**common_attrs, 'step': '0.01', 'min': '0', 'placeholder': 'e.g., 10.5'}),
            'minimum_cgpa': forms.NumberInput(attrs={**common_attrs, 'step': '0.01', 'min': '0', 'max': '10', 'placeholder': 'e.g., 7.5'}),
            'allowed_supplies': forms.NumberInput(attrs={**common_attrs, 'min': '0', 'placeholder': 'e.g., 0 for no active backlogs'}),
            'job_description': forms.Textarea(attrs={**common_attrs, 'rows': 4, 'placeholder': 'Describe the role, requirements, and responsibilities...'}),
        }
        labels = {
            'drive_name': 'Drive Name',
            'drive_date': 'Drive Date',
            'position': 'Position',
            'drive_lpa': 'Package (LPA)',
            'minimum_cgpa': 'Minimum CGPA',
            'allowed_supplies': 'Max Allowed Supplies',
            'job_description': 'Job Description',
        }


class ResumeForm(forms.ModelForm):
    class Meta:
        model = StudentResume
        fields = ['summary', 'technical_skills', 'projects', 'education', 'achievements']
        
        widgets = {
            'summary': forms.Textarea(attrs={**common_attrs, 'rows': 3}),
            'technical_skills': forms.Textarea(attrs={**common_attrs, 'rows': 2, 'placeholder': 'e.g. Python, Java, Django'}),
            'projects': forms.Textarea(attrs={**common_attrs, 'rows': 5}),
            'education': forms.Textarea(attrs={**common_attrs, 'rows': 3}),
            'achievements': forms.Textarea(attrs={**common_attrs, 'rows': 3}),
        }


class TrainingSessionForm(forms.ModelForm):
    class Meta:
        model = TrainingSession
        fields = ['topic', 'category', 'trainer_name', 'date', 'description', 'study_material_link', 'assessment_link']
        widgets = {
            'topic': forms.TextInput(attrs={**common_attrs, 'placeholder': 'e.g., Advanced Python Interview Prep'}),
            'category': forms.Select(attrs=common_attrs),
            'trainer_name': forms.TextInput(attrs={**common_attrs, 'placeholder': 'e.g., John Doe'}),
            # 'datetime-local' gives us a native calendar/clock picker in the browser
            'date': forms.DateTimeInput(attrs={**common_attrs, 'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={**common_attrs, 'rows': 3, 'placeholder': 'What will be covered?'}),
            'study_material_link': forms.URLInput(attrs={**common_attrs, 'placeholder': 'Google Drive / Meeting Link'}),
            'assessment_link': forms.URLInput(attrs={**common_attrs, 'placeholder': 'HackerRank / Google Form Link'}),
        }


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'message']
        widgets = {
            'title': forms.TextInput(attrs={**common_attrs, 'placeholder': 'e.g., Important: Infosys Drive Tomorrow'}),
            'message': forms.Textarea(attrs={**common_attrs, 'rows': 4, 'placeholder': 'Type your announcement here...'}),
        }
