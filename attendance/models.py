import uuid
from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

ROLE_CHOICES = [
    ('admin', 'Admin'),
    ('teacher', 'Teacher'),
    ('student', 'Student'),
]

STATUS_CHOICES = [
    ('present', 'Present'),
    ('absent', 'Absent'),
]

NOTIFICATION_STATUS = [
    ('sent', 'Sent'),
    ('failed', 'Failed'),
    ('pending', 'Pending'),
]

class ClassRoom(models.Model):
    name = models.CharField(max_length=120)
    branch = models.CharField(max_length=120)
    year_semester = models.CharField(max_length=120)

    def __str__(self):
        return f"{self.name} - {self.branch} ({self.year_semester})"

class Subject(models.Model):
    name = models.CharField(max_length=120)
    classroom = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name='subjects')

    def __str__(self):
        return f"{self.name} ({self.classroom.name})"

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    email_verified = models.BooleanField(default=False)
    is_locked = models.BooleanField(default=False)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

    def is_account_locked(self):
        if not self.is_locked:
            return False
        if self.locked_until and timezone.now() > self.locked_until:
            self.is_locked = False
            self.locked_until = None
            self.save()
            return False
        return True

class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    mobile_number = models.CharField(max_length=20)
    assigned_class = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.name

class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=150)
    roll_number = models.CharField(max_length=50, unique=True)
    enrollment_number = models.CharField(max_length=50, unique=True)
    branch = models.CharField(max_length=120)
    year_semester = models.CharField(max_length=120)
    student_class = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True, blank=True)
    student_mobile = models.CharField(max_length=20)
    parent_name = models.CharField(max_length=150)
    parent_mobile = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.name} ({self.roll_number})"

class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True)
    classroom = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True)
    date = models.DateField()
    time = models.TimeField()
    lecture_number = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'date', 'lecture_number', 'subject')
        ordering = ['-date', '-time']

    def __str__(self):
        return f"{self.student.name} - {self.subject.name} - {self.date}"

class Notification(models.Model):
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name='notifications')
    parent_mobile = models.CharField(max_length=20)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=NOTIFICATION_STATUS, default='pending')
    response = models.TextField(blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Notification for {self.attendance.student.name} - {self.status}"


class PendingStudent(models.Model):
    """Temporary store for student signup awaiting OTP verification and admin approval."""
    full_name = models.CharField(max_length=200)
    roll_number = models.CharField(max_length=50)
    enrollment_number = models.CharField(max_length=50, unique=True)
    email = models.EmailField()
    student_mobile = models.CharField(max_length=20)
    parent_name = models.CharField(max_length=150)
    parent_mobile = models.CharField(max_length=20)
    branch = models.CharField(max_length=120)
    year = models.CharField(max_length=50)
    semester = models.CharField(max_length=50)
    profile_photo = models.ImageField(upload_to='profile_photos/', null=True, blank=True)
    username = models.CharField(max_length=150, unique=True)
    password_hash = models.CharField(max_length=256)
    is_verified = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f"Pending {self.full_name} ({self.enrollment_number})"


class RegistrationOTP(models.Model):
    pending = models.ForeignKey(PendingStudent, on_delete=models.CASCADE, related_name='otps')
    otp = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    verified = models.BooleanField(default=False)

    def is_expired(self):
        from django.utils import timezone
        return timezone.now() > self.expires_at


class RegistrationLog(models.Model):
    pending = models.ForeignKey(PendingStudent, on_delete=models.SET_NULL, null=True, blank=True)
    username = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    action = models.CharField(max_length=100)
    message = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.action} - {self.username or self.email} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"

class EmailVerification(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    token = models.CharField(max_length=100, unique=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Email Verification for {self.user.username}"

    def is_token_expired(self):
        expiry_hours = 24
        return (timezone.now() - self.created_at).total_seconds() > (expiry_hours * 3600)

class LoginAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    username = models.CharField(max_length=150)
    ip_address = models.GenericIPAddressField()
    attempt_time = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.username} - {self.attempt_time}"

    class Meta:
        ordering = ['-attempt_time']
