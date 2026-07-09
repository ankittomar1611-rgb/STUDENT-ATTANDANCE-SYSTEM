# SCRIET College Attendance Management System

A Django-based attendance management system for Sir Chhotu Ram Institute of Engineering Technology (SCRIET).

## Features
- Admin, Teacher, and Student login portals
- Student registration and profile management
- Attendance marking with date/time, subject, lecture number
- Automatic parent SMS notification for present students
- Daily summary notification support
- Attendance history, reports, and dashboards
- Notification status and failure logging

## Stack
- Backend: Python Django
- Frontend: HTML, CSS, JavaScript, Bootstrap
- Database: SQLite by default (upgrade to MySQL/PostgreSQL in settings)
- SMS/WhatsApp Integration: Twilio

## Setup
1. Create a Python virtual environment and activate it.
2. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

3. Configure database in `scriet_attendance/settings.py`.

4. Set Twilio environment variables if you want SMS notifications:

```bash
set TWILIO_ACCOUNT_SID=your_account_sid
set TWILIO_AUTH_TOKEN=your_auth_token
set TWILIO_FROM_NUMBER=+1234567890
```

5. Run migrations:

```bash
python manage.py migrate
```

6. Create a superuser:

```bash
python manage.py createsuperuser
```

7. Start the server:

```bash
python manage.py runserver
```

## Notes
- Use the Django admin site for quick user and model management.
- Use the `send_daily_summary` management command to dispatch today's attendance summaries.
- Customize the database engine to MySQL or PostgreSQL in `scriet_attendance/settings.py`.
