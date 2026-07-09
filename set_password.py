import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'scriet_attendance.settings')
django.setup()

from django.contrib.auth.models import User

u = User.objects.get(username='admin')
u.set_password('admin123')
u.save()
print('✓ Password set successfully: admin123')
