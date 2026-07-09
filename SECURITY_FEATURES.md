# SCRIET Attendance System - Security Features

## 🔐 Security Features Implemented

### 1. **Password Reset**
- Users can reset forgotten passwords via email link
- Password reset token expires after 1 hour
- Secure password reset flow using Django's built-in views
- URL: `/password-reset/`

### 2. **Email Verification**
- Users must verify email before first login
- Verification link sent via email
- Token-based verification with 24-hour expiry
- Email verification status tracked in Profile model
- URL: `/verify-email/`

### 3. **Role-Based Permissions**
- Three user roles: Admin, Teacher, Student
- Each role has restricted access to specific views and features
- Permissions enforced via `@user_passes_test()` decorator
- Role-based dashboard access control
- Admin users can manage all resources

### 4. **CSRF Protection**
- Django CSRF middleware enabled by default
- CSRF tokens required in all forms
- CSRF cookie secure and HTTP-only
- Trusted origins configured for local development

### 5. **Login Attempt Limiting**
- Tracks failed login attempts per username and IP address
- Account automatically locks after 5 failed attempts within 30 minutes
- Account unlock after 30-minute lockout period
- Failed attempts logged in database via `LoginAttempt` model
- Users notified of account lockout

## 📋 Database Models for Security

### Profile Model (Enhanced)
- `email_verified`: Boolean flag for email verification status
- `is_locked`: Boolean flag for account lockout
- `locked_until`: DateTime for lockout expiration
- `is_account_locked()`: Method to check if account is currently locked

### EmailVerification Model
- `user`: OneToOneField to User
- `token`: Unique verification token
- `created_at`: Timestamp of token creation
- `verified_at`: Timestamp of verification
- `is_verified`: Verification status
- `is_token_expired()`: Method to check token expiry (24 hours)

### LoginAttempt Model
- `user`: ForeignKey to User (null for unregistered users)
- `username`: Username attempted
- `ip_address`: IP address of login attempt
- `attempt_time`: Timestamp of attempt
- `success`: Boolean indicating success/failure
- Tracks all login attempts with detailed logging

## 🔑 Security Features in Views

### Enhanced Login View
```python
- Checks account lock status
- Validates login attempt limits
- Tracks IP address and failed attempts
- Enforces email verification requirement
- Logs successful and failed attempts
```

### Change Password View
- Users can change their password while logged in
- Requires current password for verification
- Validates password confirmation
- Force re-login after password change

### Password Reset Flow
- Request form with email verification
- Token-based secure reset link
- Password validation and confirmation
- Expiration after 1 hour

### Email Verification Flow
- Send verification email with unique token
- Verify email with token
- 24-hour token expiration
- Block login until verified

## 🛡️ Settings Configuration

### Email Backend
```python
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'  # For testing
EMAIL_HOST = 'smtp.gmail.com'  # Production
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = 'noreply@scriet.edu'
PASSWORD_RESET_TIMEOUT = 3600  # 1 hour
```

### CSRF Settings
```python
CSRF_COOKIE_SECURE = False  # True in production
CSRF_COOKIE_HTTPONLY = True
CSRF_TRUSTED_ORIGINS = ['http://localhost:8000']
```

## 📱 User Interface Features

### Updated Navigation
- User dropdown menu in navbar (when authenticated)
- Links to change password
- Links to password reset
- Secure logout option

### Security Templates
1. `change_password.html` - Change password form
2. `password_reset.html` - Request password reset
3. `password_reset_done.html` - Confirmation after reset request
4. `password_reset_confirm.html` - New password entry
5. `password_reset_complete.html`   - Success confirmation
6. `verify_email_request.html` - Request email verification
7. `password_reset_email.html` - Email template for reset link

## ⚙️ Environment Variables (for Production)

```bash
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_FROM_NUMBER=+1234567890
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
```

## 🔒 Security Best Practices Implemented

✅ Password hashing using Django's built-in algorithms
✅ CSRF token validation on all forms
✅ Secure password reset with email verification
✅ Login attempt throttling and account lockout
✅ Email verification before account activation
✅ IP-based attack detection
✅ Role-based access control
✅ Secure session management
✅ HTTPOnly cookies for CSRF protection
✅ Comprehensive security logging

## 🧪 Testing the Security Features

### 1. Test Password Reset
- Go to `/password-reset/`
- Enter email address
- Check console for password reset link
- Click link and set new password

### 2. Test Email Verification
- Go to `/verify-email/`
- Enter username
- Check console for verification link
- Click link to verify

### 3. Test Login Attempt Limiting
- Try to login 5 times with wrong password
- Account will lock after 5 attempts
- Try again after 30 minutes

### 4. Test Change Password
- Login with a test account
- Click "Change Password" in user menu
- Enter current and new password
- Verify password changed after logout/login

## 📚 Admin Interface

### New Admin Screens
- **EmailVerification** - View all pending/verified emails
- **LoginAttempt** - Track login attempts and security incidents
- **Profile** - Enhanced with email verification and lock status

Access admin at: `/admin/`

## 🚀 Next Steps

1. **For Production**:
   - Set `DEBUG = False`
   - Configure proper email service (Gmail, SendGrid, etc.)
   - Set `CSRF_COOKIE_SECURE = True`
   - Configure `ALLOWED_HOSTS`
   - Use PostgreSQL/MySQL instead of SQLite

2. **Additional Security**:
   - Implement Two-Factor Authentication (2FA)
   - Add rate limiting with `django-ratelimit`
   - Implement session timeout
   - Add audit logging
   - Configure SSL/HTTPS
