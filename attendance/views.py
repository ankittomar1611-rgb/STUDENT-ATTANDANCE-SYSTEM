from datetime import date, timedelta
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView as DjangoLoginView, PasswordResetView, PasswordResetConfirmView
from django.core.mail import send_mail
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone

from .forms import LoginForm, AttendanceMarkForm, PasswordResetRequestForm, SetPasswordFormCustom, ChangePasswordForm
from .models import Attendance, ClassRoom, Notification, Profile, Student, Subject, Teacher, EmailVerification, LoginAttempt
from .utils import NotificationService


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_profile(user):
    try:
        return Profile.objects.get(user=user)
    except Profile.DoesNotExist:
        return None


def is_admin(user):
    profile = get_profile(user)
    return profile and profile.role == 'admin'


def is_teacher(user):
    profile = get_profile(user)
    if not profile or profile.role != 'teacher':
        return False
    return Teacher.objects.filter(user=user).exists()


def is_student(user):
    profile = get_profile(user)
    return profile and profile.role == 'student'


def check_login_attempts(username, ip_address, max_attempts=5, lockout_minutes=30):
    """Check if account should be locked based on failed login attempts."""
    time_threshold = timezone.now() - timedelta(minutes=lockout_minutes)
    failed_attempts = LoginAttempt.objects.filter(
        username=username,
        ip_address=ip_address,
        success=False,
        attempt_time__gte=time_threshold
    ).count()
    return failed_attempts >= max_attempts


def landing_page(request):
    from .forms import StudentSignupForm
    signup_form = StudentSignupForm()
    student_login_form = LoginForm()
    teacher_login_form = LoginForm()
    return render(request, 'attendance/landing.html', {
        'signup_form': signup_form,
        'student_login_form': student_login_form,
        'teacher_login_form': teacher_login_form,
    })


class LoginView(DjangoLoginView):
    template_name = 'attendance/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = False

    def user_role_allowed(self, user):
        return is_teacher(user)

    def post(self, request, *args, **kwargs):
        username = request.POST.get('username')
        password = request.POST.get('password')
        ip_address = get_client_ip(request)

        try:
            user = User.objects.get(username=username)
            profile = get_profile(user)
            if profile and profile.is_account_locked():
                messages.error(request, 'Your account has been locked due to too many failed login attempts. Try again later.')
                return self.form_invalid(self.get_form())
        except User.DoesNotExist:
            pass

        if check_login_attempts(username, ip_address):
            user = User.objects.filter(username=username).first()
            if user:
                profile = get_profile(user)
                if profile:
                    profile.is_locked = True
                    profile.locked_until = timezone.now() + timedelta(minutes=30)
                    profile.save()
            messages.error(request, 'Account locked. Try again in 30 minutes.')
            return self.form_invalid(self.get_form())

        user = authenticate(request, username=username, password=password)
        if user is not None:
            if not self.user_role_allowed(user):
                messages.error(request, 'Only students can log in using the student login page.')
                return self.form_invalid(self.get_form())

            email_verification = EmailVerification.objects.filter(user=user).first()
            if email_verification and not email_verification.is_verified:
                messages.warning(request, 'Please verify your email before logging in.')
                return redirect('verify_email_request')

            login(request, user)
            LoginAttempt.objects.create(username=username, ip_address=ip_address, user=user, success=True)
            return redirect(self.get_success_url())
        else:
            LoginAttempt.objects.create(username=username, ip_address=ip_address, success=False)
            messages.error(request, 'Invalid username or password.')
            return self.form_invalid(self.get_form())


class StudentLoginView(LoginView):
    template_name = 'attendance/student_login.html'

    def user_role_allowed(self, user):
        return is_student(user)


class TeacherLoginView(LoginView):
    template_name = 'attendance/login.html'

    def user_role_allowed(self, user):
        return is_teacher(user)


def logout_view(request):
    logout(request)
    return redirect('login')


def send_verification_email(user):
    """Send verification email to user."""
    email_verification, _ = EmailVerification.objects.get_or_create(user=user)
    verification_link = f"http://localhost:8000/verify-email/{user.username}/{email_verification.token}/"
    send_mail(
        'Verify Your SCRIET Account',
        f'Click the link to verify your email:\n{verification_link}',
        'noreply@scriet.edu',
        [user.email],
        fail_silently=True,
    )


def verify_email(request, username, token):
    """Verify user email with token."""
    user = get_object_or_404(User, username=username)
    email_verification = get_object_or_404(EmailVerification, user=user, token=token)

    if email_verification.is_token_expired():
        messages.error(request, 'Verification link expired. Request a new one.')
        return redirect('verify_email_request')

    email_verification.is_verified = True
    email_verification.verified_at = timezone.now()
    email_verification.save()

    profile = get_profile(user)
    if profile:
        profile.email_verified = True
        profile.save()

    messages.success(request, 'Email verified! You can now login.')
    return redirect('login')


def verify_email_request(request):
    """Request email verification."""
    if request.method == 'POST':
        username = request.POST.get('username')
        try:
            user = User.objects.get(username=username)
            send_verification_email(user)
            messages.success(request, 'Verification email sent. Check your inbox.')
            return redirect('login')
        except User.DoesNotExist:
            messages.error(request, 'User not found.')
    return render(request, 'attendance/verify_email_request.html')


@login_required
def dashboard(request):
    profile = get_profile(request.user)
    if not profile:
        return redirect('login')

    if profile.role == 'admin':
        total_students = Student.objects.count()
        total_teachers = Teacher.objects.count()
        total_classes = ClassRoom.objects.count()
        total_attendance = Attendance.objects.count()
        total_notifications = Notification.objects.count()
        context = {
            'total_students': total_students,
            'total_teachers': total_teachers,
            'total_classes': total_classes,
            'total_attendance': total_attendance,
            'total_notifications': total_notifications,
        }
        return render(request, 'attendance/admin_dashboard.html', context)

    if profile.role == 'teacher':
        teacher = Teacher.objects.filter(user=request.user).first()
        today = date.today()
        attendance_today = Attendance.objects.filter(teacher=teacher, date=today)
        present_count = attendance_today.filter(status='present').count()
        absent_count = attendance_today.filter(status='absent').count()
        total_count = attendance_today.count()
        percentage = int((present_count / total_count) * 100) if total_count else 0
        assigned_students = Student.objects.filter(student_class=teacher.assigned_class).count()
        pending_attendance = max(assigned_students - total_count, 0)
        context = {
            'teacher': teacher,
            'present_count': present_count,
            'absent_count': absent_count,
            'total_count': total_count,
            'percentage': percentage,
            'pending_attendance': pending_attendance,
        }
        return render(request, 'attendance/teacher_dashboard.html', context)

    if profile.role == 'student':
        student = Student.objects.filter(user=request.user).first()
        today = date.today()
        today_records = Attendance.objects.filter(student=student, date=today)
        present_today = today_records.filter(status='present').count()
        absent_today = today_records.filter(status='absent').count()
        total_today = today_records.count()
        today_percentage = int((present_today / total_today) * 100) if total_today else 0
        total_records = Attendance.objects.filter(student=student).count()
        present_records = Attendance.objects.filter(student=student, status='present').count()
        absent_records = Attendance.objects.filter(student=student, status='absent').count()
        overall_percentage = int((present_records / total_records) * 100) if total_records else 0
        context = {
            'student': student,
            'today_percentage': today_percentage,
            'overall_percentage': overall_percentage,
            'present_records': present_records,
            'absent_records': absent_records,
            'today_records': today_records,
        }
        return render(request, 'attendance/student_dashboard.html', context)

    if request.user.is_authenticated:
        messages.error(request, 'Account is not configured correctly. Please contact your administrator.')
        return render(request, 'attendance/account_not_configured.html')
    return redirect('login')


@login_required
@user_passes_test(is_admin)
def admin_students(request):
    students = Student.objects.select_related('student_class').all()
    return render(request, 'attendance/admin_students.html', {'students': students})


def signup(request):
    """Public student signup view that creates a PendingStudent and sends OTP."""
    from .forms import StudentSignupForm
    from .models import RegistrationOTP, RegistrationLog, PendingStudent
    import random
    from django.utils import timezone
    from datetime import timedelta

    if request.method == 'POST':
        form = StudentSignupForm(request.POST, request.FILES)
        if form.is_valid():
            ip = get_client_ip(request)
            pending = form.save(commit=True, ip_address=ip)
            # generate OTP
            otp_code = '%06d' % random.randint(0, 999999)
            expires = timezone.now() + timedelta(minutes=15)
            RegistrationOTP.objects.create(pending=pending, otp=otp_code, expires_at=expires)
            RegistrationLog.objects.create(pending=pending, username=pending.username, email=pending.email, ip_address=ip, action='signup', message='OTP sent')
            # send email (console backend by default)
            subject = 'SCRIET Registration OTP'
            message = f'Your OTP is {otp_code}. It expires in 15 minutes.'
            send_mail(subject, message, None, [pending.email], fail_silently=True)
            return redirect('verify_otp', pending_id=pending.id)
    else:
        form = StudentSignupForm()
    return render(request, 'attendance/signup.html', {'form': form})


def verify_otp(request, pending_id=None):
    """OTP verification page for pending student."""
    from .models import PendingStudent, RegistrationOTP, RegistrationLog
    from django.utils import timezone
    pending = get_object_or_404(PendingStudent, id=pending_id)
    if request.method == 'POST':
        otp = request.POST.get('otp')
        otp_obj = RegistrationOTP.objects.filter(pending=pending, otp=otp, verified=False).order_by('-created_at').first()
        if otp_obj and not otp_obj.is_expired():
            otp_obj.verified = True
            otp_obj.save()
            pending.is_verified = True
            pending.save()
            RegistrationLog.objects.create(pending=pending, username=pending.username, email=pending.email, ip_address=pending.ip_address, action='otp_verified')
            messages.success(request, 'OTP verified. Your registration is pending admin approval.')
            return redirect('login')
        else:
            messages.error(request, 'Invalid or expired OTP.')
    return render(request, 'attendance/verify_otp.html', {'pending': pending})


@login_required
@user_passes_test(is_admin)
def admin_pending_list(request):
    from .models import PendingStudent
    pendings = PendingStudent.objects.filter(is_approved=False).order_by('-created_at')
    return render(request, 'attendance/admin_pending_list.html', {'pendings': pendings})


@login_required
@user_passes_test(is_admin)
def admin_approve(request, pending_id):
    """Approve a pending student: create User, Student, Profile and send notifications."""
    from .models import PendingStudent, RegistrationLog
    pending = get_object_or_404(PendingStudent, id=pending_id)
    if pending.is_verified and not pending.is_approved:
        # create Django user
        user = User.objects.create_user(username=pending.username, email=pending.email)
        # set password from hashed stored: cannot reverse; instead set a random password and send password reset link
        user.set_unusable_password()
        user.save()
        # create Student profile
        student = Student.objects.create(
            user=user,
            name=pending.full_name,
            roll_number=pending.roll_number,
            enrollment_number=pending.enrollment_number,
            branch=pending.branch,
            year_semester=f"{pending.year} {pending.semester}",
            student_class=None,
            student_mobile=pending.student_mobile,
            parent_name=pending.parent_name,
            parent_mobile=pending.parent_mobile,
        )
        # create Profile
        Profile.objects.create(user=user, role='student', email_verified=True)
        pending.is_approved = True
        pending.save()
        RegistrationLog.objects.create(pending=pending, username=pending.username, email=pending.email, ip_address=pending.ip_address, action='approved')
        # send parent notification
        msg = f"Dear Parent,\n\nYour child has registered in SCRIET Attendance System.\n\nStudent Name:\n{pending.full_name}\n\nEnrollment Number:\n{pending.enrollment_number}\n\nAccount registration completed."
        NotificationService.send_message(pending.parent_mobile, msg)
        messages.success(request, 'Student approved and account created. User will need admin to set password via reset link.')
    else:
        messages.error(request, 'Pending not verified or already approved.')
    return redirect('admin_pending_list')


@login_required
@user_passes_test(is_admin)
def admin_reject(request, pending_id):
    from .models import PendingStudent, RegistrationLog
    pending = get_object_or_404(PendingStudent, id=pending_id)
    RegistrationLog.objects.create(pending=pending, username=pending.username, email=pending.email, ip_address=pending.ip_address, action='rejected')
    pending.delete()
    messages.success(request, 'Pending registration rejected and removed.')
    return redirect('admin_pending_list')


@login_required
@user_passes_test(is_admin)
def admin_teachers(request):
    teachers = Teacher.objects.select_related('assigned_class').all()
    return render(request, 'attendance/admin_teachers.html', {'teachers': teachers})


@login_required
@user_passes_test(is_admin)
def admin_classes(request):
    classes = ClassRoom.objects.all()
    return render(request, 'attendance/admin_classes.html', {'classes': classes})


@login_required
@user_passes_test(is_teacher, login_url='login')
def teacher_attendance(request):
    teacher = Teacher.objects.filter(user=request.user).first()
    if not teacher:
        messages.error(request, 'Teacher profile not found. Please contact your administrator.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = AttendanceMarkForm(request.POST)
        if form.is_valid():
            attendance = form.save(commit=False)
            attendance.teacher = teacher
            if not attendance.classroom:
                attendance.classroom = teacher.assigned_class
            attendance.save()
            message = NotificationService.build_attendance_message(attendance.student, attendance)
            if attendance.status == 'absent':
                message = NotificationService.build_absent_message(attendance.student, attendance)
            notification = NotificationService.send_message(attendance.student.parent_mobile, message, attendance)
            if notification.status == 'failed':
                attendance.delete()
                messages.error(request, 'Notification failed and attendance was not saved: %s' % notification.response)
            else:
                messages.success(request, 'Attendance marked and notification sent successfully.')
            return redirect('teacher_attendance')
    else:
        form = AttendanceMarkForm()
    return render(request, 'attendance/teacher_attendance.html', {'form': form, 'teacher': teacher})


@login_required
@user_passes_test(is_teacher, login_url='login')
def teacher_fast_attendance(request):
    """Fast attendance UI optimized for marking many students quickly via AJAX."""
    teacher = Teacher.objects.filter(user=request.user).first()
    if not teacher:
        messages.error(request, 'Teacher profile not found. Please contact your administrator.')
        return redirect('dashboard')
    # Show all students in the fast attendance list (ordered by class then roll number)
    students = Student.objects.all().select_related('student_class').order_by('student_class__name', 'roll_number')
    return render(request, 'attendance/teacher_attendance_fast.html', {'students': students, 'teacher': teacher})


@login_required
@user_passes_test(is_teacher, login_url='login')
def mark_attendance_ajax(request):
    """AJAX endpoint to mark attendance for one or multiple students.
    Accepts POST JSON: {"records": [{"student_id":1,"status":"present","lecture":1,"subject_id":2}], "date":"YYYY-MM-DD","time":"HH:MM"}
    """
    import json
    from django.http import JsonResponse
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=400)
    teacher = Teacher.objects.filter(user=request.user).first()
    payload = json.loads(request.body.decode('utf-8'))
    records = payload.get('records', [])
    date_str = payload.get('date')
    time_str = payload.get('time')
    subject_id = payload.get('subject_id')
    created = 0
    errors = []
    from datetime import datetime
    for r in records:
        try:
            student = Student.objects.get(id=r.get('student_id'))
            status = r.get('status')
            lecture = int(r.get('lecture', 1))
            subject = Subject.objects.filter(id=subject_id).first()
            at_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else datetime.today().date()
            at_time = datetime.strptime(time_str, '%H:%M').time() if time_str else datetime.now().time()
            att, created_flag = Attendance.objects.update_or_create(
                student=student, date=at_date, lecture_number=lecture, subject=subject,
                defaults={'teacher': teacher, 'classroom': student.student_class, 'time': at_time, 'status': status}
            )
            created += 1
            # send notification
            msg = NotificationService.build_attendance_message(student, att) if status == 'present' else NotificationService.build_absent_message(student, att)
            NotificationService.send_message(student.parent_mobile, msg, att)
        except Exception as exc:
            errors.append(str(exc))
    return JsonResponse({'created': created, 'errors': errors})


@login_required
@user_passes_test(is_teacher)
def teacher_attendance_history(request):
    teacher = Teacher.objects.filter(user=request.user).first()
    records = Attendance.objects.filter(teacher=teacher).select_related('student', 'subject').order_by('-date', '-time')[:100]
    return render(request, 'attendance/teacher_attendance_history.html', {'records': records})


@login_required
@user_passes_test(is_student)
def student_attendance(request):
    """Comprehensive student attendance page with statistics and subject-wise breakdown."""
    student = Student.objects.filter(user=request.user).first()
    if not student:
        messages.error(request, 'Student profile not found.')
        return redirect('dashboard')
    
    # Get all attendance records for this student
    all_records = Attendance.objects.filter(student=student).select_related('subject').order_by('-date', '-time')
    
    # Calculate overall statistics
    total_lectures = all_records.count()
    present_count = all_records.filter(status='present').count()
    absent_count = all_records.filter(status='absent').count()
    attendance_percentage = int((present_count / total_lectures) * 100) if total_lectures > 0 else 0
    
    # Subject-wise attendance statistics
    from django.db.models import Q, Count, Case, When, IntegerField
    subject_stats = []
    subjects = Subject.objects.filter(classroom=student.student_class).distinct()
    
    for subject in subjects:
        subject_records = all_records.filter(subject=subject)
        subject_total = subject_records.count()
        subject_present = subject_records.filter(status='present').count()
        subject_percentage = int((subject_present / subject_total) * 100) if subject_total > 0 else 0
        subject_stats.append({
            'subject': subject,
            'total': subject_total,
            'present': subject_present,
            'absent': subject_total - subject_present,
            'percentage': subject_percentage,
        })
    
    # Recent 50 records for the history table
    recent_records = all_records[:50]
    
    context = {
        'student': student,
        'total_lectures': total_lectures,
        'present_count': present_count,
        'absent_count': absent_count,
        'attendance_percentage': attendance_percentage,
        'subject_stats': subject_stats,
        'recent_records': recent_records,
    }
    return render(request, 'attendance/student_attendance.html', context)


@login_required
@user_passes_test(is_student)
def student_history(request):
    student = Student.objects.filter(user=request.user).first()
    records = Attendance.objects.filter(student=student).select_related('subject').order_by('-date', '-time')
    return render(request, 'attendance/student_history.html', {'records': records})


@login_required
@user_passes_test(is_student)
def student_profile(request):
    student = Student.objects.filter(user=request.user).first()
    recent_records = Attendance.objects.filter(student=student).order_by('-date', '-time')[:20]
    return render(request, 'attendance/student_profile.html', {'student': student, 'recent_records': recent_records})


@login_required
@user_passes_test(is_admin)
def notifications(request):
    notifications = Notification.objects.select_related('attendance__student').order_by('-sent_at')[:200]
    return render(request, 'attendance/notifications.html', {'notifications': notifications})


@login_required
def change_password(request):
    """Allow user to change their password."""
    if request.method == 'POST':
        form = ChangePasswordForm(request.POST)
        if form.is_valid():
            user = request.user
            current_password = form.cleaned_data.get('current_password')
            new_password = form.cleaned_data.get('new_password')

            if not user.check_password(current_password):
                messages.error(request, 'Current password is incorrect.')
            else:
                user.set_password(new_password)
                user.save()
                messages.success(request, 'Password changed successfully.')
                return redirect('dashboard')
    else:
        form = ChangePasswordForm()
    return render(request, 'attendance/change_password.html', {'form': form})


class CustomPasswordResetView(PasswordResetView):
    form_class = PasswordResetRequestForm
    template_name = 'attendance/password_reset.html'
    email_template_name = 'attendance/password_reset_email.html'
    success_url = reverse_lazy('password_reset_done')


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    form_class = SetPasswordFormCustom
    template_name = 'attendance/password_reset_confirm.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Password reset successful. Please login.')
        return response
