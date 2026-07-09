from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.models import User
from .models import Student, Attendance
from .models import PendingStudent
import hashlib

class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'name', 'roll_number', 'enrollment_number', 'branch',
            'year_semester', 'student_class', 'student_mobile',
            'parent_name', 'parent_mobile'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'roll_number': forms.TextInput(attrs={'class': 'form-control'}),
            'enrollment_number': forms.TextInput(attrs={'class': 'form-control'}),
            'branch': forms.TextInput(attrs={'class': 'form-control'}),
            'year_semester': forms.TextInput(attrs={'class': 'form-control'}),
            'student_class': forms.Select(attrs={'class': 'form-control'}),
            'student_mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'parent_name': forms.TextInput(attrs={'class': 'form-control'}),
            'parent_mobile': forms.TextInput(attrs={'class': 'form-control'}),
        }

class AttendanceMarkForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['student', 'classroom', 'subject', 'date', 'time', 'lecture_number', 'status']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-control'}),
            'classroom': forms.Select(attrs={'class': 'form-control'}),
            'subject': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'lecture_number': forms.NumberInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

class PasswordResetRequestForm(PasswordResetForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}))

class SetPasswordFormCustom(SetPasswordForm):
    new_password1 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'New Password'}))
    new_password2 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'}))

class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Current Password'}))
    new_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'New Password'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'}))

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')
        if new_password and confirm_password and new_password != confirm_password:
            raise forms.ValidationError('Passwords do not match.')
        return cleaned_data


class StudentSignupForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'}))

    class Meta:
        model = PendingStudent
        fields = [
            'full_name', 'roll_number', 'enrollment_number', 'email', 'student_mobile',
            'parent_name', 'parent_mobile', 'branch', 'year', 'semester', 'profile_photo', 'username'
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'roll_number': forms.TextInput(attrs={'class': 'form-control'}),
            'enrollment_number': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'student_mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'parent_name': forms.TextInput(attrs={'class': 'form-control'}),
            'parent_mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'branch': forms.TextInput(attrs={'class': 'form-control'}),
            'year': forms.TextInput(attrs={'class': 'form-control'}),
            'semester': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_photo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
        }

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get('password')
        pw2 = cleaned.get('confirm_password')
        if pw != pw2:
            raise forms.ValidationError('Passwords do not match')
        # Basic strength
        if len(pw) < 8:
            raise forms.ValidationError('Password must be at least 8 characters long')
        # Duplicate checks
        from .models import PendingStudent, Student
        enrollment = cleaned.get('enrollment_number')
        email = cleaned.get('email')
        username = cleaned.get('username')
        student_mobile = cleaned.get('student_mobile')
        parent_mobile = cleaned.get('parent_mobile')
        if PendingStudent.objects.filter(enrollment_number=enrollment).exists() or Student.objects.filter(enrollment_number=enrollment).exists():
            raise forms.ValidationError('Enrollment number already registered')
        if PendingStudent.objects.filter(email=email).exists() or Student.objects.filter(user__email=email).exists():
            raise forms.ValidationError('Email already registered')
        if PendingStudent.objects.filter(username=username).exists() or User.objects.filter(username=username).exists():
            raise forms.ValidationError('Username already taken')
        if PendingStudent.objects.filter(student_mobile=student_mobile).exists() or Student.objects.filter(student_mobile=student_mobile).exists():
            raise forms.ValidationError('Student mobile already registered')
        if parent_mobile and (PendingStudent.objects.filter(parent_mobile=parent_mobile).exists() or Student.objects.filter(parent_mobile=parent_mobile).exists()):
            raise forms.ValidationError('Parent mobile already registered')
        return cleaned

    def save(self, commit=True, ip_address=None):
        instance = super().save(commit=False)
        # store hashed password temporarily
        pw = self.cleaned_data.get('password')
        instance.password_hash = hashlib.sha256(pw.encode('utf-8')).hexdigest()
        if ip_address:
            instance.ip_address = ip_address
        if commit:
            instance.save()
        return instance
