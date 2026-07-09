from django.contrib import admin
from .models import Profile, Teacher, Student, ClassRoom, Subject, Attendance, Notification, EmailVerification, LoginAttempt, PendingStudent, RegistrationOTP, RegistrationLog

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'email_verified', 'is_locked')
    search_fields = ('user__username', 'role')
    list_filter = ('role', 'email_verified', 'is_locked')

@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('name', 'mobile_number', 'assigned_class')
    search_fields = ('name', 'mobile_number')
    list_filter = ('assigned_class',)

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'roll_number', 'enrollment_number', 'branch', 'year_semester', 'student_class')
    search_fields = ('name', 'roll_number', 'enrollment_number')
    list_filter = ('branch', 'year_semester', 'student_class')

@admin.register(ClassRoom)
class ClassRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'branch', 'year_semester')
    search_fields = ('name', 'branch', 'year_semester')

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'classroom')
    search_fields = ('name',)

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'date', 'time', 'status', 'teacher')
    list_filter = ('date', 'status', 'subject')
    search_fields = ('student__name', 'subject__name')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('attendance', 'parent_mobile', 'status', 'sent_at')
    list_filter = ('status',)
    search_fields = ('parent_mobile', 'attendance__student__name')

@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_verified', 'verified_at', 'created_at')
    search_fields = ('user__username', 'user__email')
    list_filter = ('is_verified',)
    readonly_fields = ('token', 'created_at')

@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ('username', 'ip_address', 'success', 'attempt_time')
    search_fields = ('username', 'ip_address')
    list_filter = ('success', 'attempt_time')
    readonly_fields = ('username', 'ip_address', 'attempt_time', 'success')


@admin.register(PendingStudent)
class PendingStudentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'enrollment_number', 'email', 'student_mobile', 'is_verified', 'is_approved', 'created_at')
    search_fields = ('full_name', 'enrollment_number', 'email')
    list_filter = ('is_verified', 'is_approved', 'created_at')


@admin.register(RegistrationOTP)
class RegistrationOTPAdmin(admin.ModelAdmin):
    list_display = ('pending', 'otp', 'created_at', 'expires_at', 'verified')
    search_fields = ('pending__username', 'otp')


@admin.register(RegistrationLog)
class RegistrationLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'username', 'email', 'ip_address', 'timestamp')
    search_fields = ('username', 'email', 'action')
