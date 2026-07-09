import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'scriet_attendance.settings')
django.setup()

from django.contrib.auth.models import User
from attendance.models import Profile, Teacher, Student, ClassRoom

# Create test classroom
classroom, _ = ClassRoom.objects.get_or_create(
    name='CSE-A',
    defaults={'branch': 'Computer Science', 'year_semester': '3rd Sem'}
)

# Admin (already created)
admin_user = User.objects.get(username='admin')
Profile.objects.get_or_create(user=admin_user, defaults={'role': 'admin'})
print('✓ Admin User: admin / admin123')

# Teacher user
teacher_user, _ = User.objects.get_or_create(
    username='teacher1',
    defaults={'email': 'teacher1@scriet.com', 'first_name': 'Mr.', 'last_name': 'Kumar'}
)
teacher_user.set_password('teacher123')
teacher_user.save()
Profile.objects.get_or_create(user=teacher_user, defaults={'role': 'teacher'})
Teacher.objects.get_or_create(
    user=teacher_user,
    defaults={'name': 'Mr. Kumar', 'mobile_number': '9876543210', 'assigned_class': classroom}
)
print('✓ Teacher User: teacher1 / teacher123')

# Student user
student_user, _ = User.objects.get_or_create(
    username='student1',
    defaults={'email': 'student1@scriet.com', 'first_name': 'Raj', 'last_name': 'Singh'}
)
student_user.set_password('student123')
student_user.save()
Profile.objects.get_or_create(user=student_user, defaults={'role': 'student'})
Student.objects.get_or_create(
    user=student_user,
    defaults={
        'name': 'Raj Singh',
        'roll_number': 'CSE001',
        'enrollment_number': 'EN12345001',
        'branch': 'Computer Science',
        'year_semester': '3rd Sem',
        'student_class': classroom,
        'student_mobile': '9123456789',
        'parent_name': 'Sh. Mohan Singh',
        'parent_mobile': '9111111111',
    }
)
print('✓ Student User: student1 / student123')
