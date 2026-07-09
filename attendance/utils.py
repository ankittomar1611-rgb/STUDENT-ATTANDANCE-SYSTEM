from django.conf import settings
from twilio.rest import Client
from .models import Notification

TWILIO_ENABLED = bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_FROM_NUMBER)

class NotificationService:
    @staticmethod
    def send_message(parent_mobile: str, message: str, attendance=None) -> Notification:
        notification = Notification.objects.create(
            attendance=attendance,
            parent_mobile=parent_mobile,
            message=message,
            status='pending',
        )

        if not TWILIO_ENABLED:
            notification.status = 'failed'
            notification.response = 'Twilio credentials are not configured.'
            notification.save()
            return notification

        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        try:
            response = client.messages.create(
                body=message,
                from_=settings.TWILIO_FROM_NUMBER,
                to=parent_mobile,
            )
            notification.status = 'sent'
            notification.response = response.sid
            notification.sent_at = response.date_created
        except Exception as exc:
            notification.status = 'failed'
            notification.response = str(exc)
        notification.save()
        return notification

    @staticmethod
    def build_attendance_message(student, attendance):
        return (
            f"Dear Parent,\n"
            f"Your child {student.name} is present in class today.\n\n"
            f"College:\nSir Chhotu Ram Institute of Engineering Technology (SCRIET)\n\n"
            f"Date:\n{attendance.date.strftime('%d-%m-%Y')}\n\n"
            f"Time:\n{attendance.time.strftime('%I:%M %p')}\n\n"
            f"Thank You."
        )

    @staticmethod
    def build_absent_message(student, attendance):
        return (
            f"Dear Parent,\n"
            f"Your child {student.name} is absent in class today.\n\n"
            f"College:\nSir Chhotu Ram Institute of Engineering Technology (SCRIET)\n\n"
            f"Date:\n{attendance.date.strftime('%d-%m-%Y')}\n\n"
            f"Time:\n{attendance.time.strftime('%I:%M %p')}\n\n"
            f"Thank You."
        )

    @staticmethod
    def build_daily_summary_message(student, summary):
        return (
            f"Dear Parent,\n\n"
            f"Student Name:\n{student.name}\n\n"
            f"Today's Attendance Report:\n\n"
            f"Total Lectures:\n{summary['total']}\n\n"
            f"Present:\n{summary['present']}\n\n"
            f"Absent:\n{summary['absent']}\n\n"
            f"Attendance Percentage:\n{summary['percentage']}%\n\n"
            f"Last Lecture Time:\n{summary['last_time']}\n\n"
            f"College:\nSCRIET"
        )
