from datetime import date
from django.core.management.base import BaseCommand
from attendance.models import Attendance, Notification, Student
from attendance.utils import NotificationService

class Command(BaseCommand):
    help = 'Send daily attendance summary notifications to parents for all students.'

    def handle(self, *args, **options):
        today = date.today()
        students = Student.objects.all()
        for student in students:
            records = Attendance.objects.filter(student=student, date=today)
            total = records.count()
            present = records.filter(status='present').count()
            absent = records.filter(status='absent').count()
            percentage = int((present / total) * 100) if total else 0
            last_record = records.order_by('-time').first()
            last_time = last_record.time.strftime('%I:%M %p') if last_record else 'N/A'
            summary = {
                'total': total,
                'present': present,
                'absent': absent,
                'percentage': percentage,
                'last_time': last_time,
            }
            message = NotificationService.build_daily_summary_message(student, summary)
            notification = NotificationService.send_message(student.parent_mobile, message)
            self.stdout.write(f'{student.name}: {notification.status}')
