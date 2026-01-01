from datetime import timedelta
from functools import lru_cache
import json
import secrets
from urllib import request as urllib_request
from urllib.error import HTTPError, URLError

from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.utils import timezone

from .models import OneTimeCode


@lru_cache(maxsize=1)
def get_language_choices():
    try:
        import pycountry
    except Exception:
        return getattr(settings, 'LANGUAGES', [('en', 'English')])

    items = {}
    for lang in pycountry.languages:
        if getattr(lang, 'alpha_2', None):
            name = getattr(lang, 'name', lang.alpha_2)
            safe_name = name.encode('ascii', 'ignore').decode('ascii') or name
            items[lang.alpha_2] = safe_name
    return sorted(items.items(), key=lambda item: item[1].lower())


def generate_code(length=6):
    digits = '0123456789'
    return ''.join(secrets.choice(digits) for _ in range(length))


def create_one_time_code(user, email, purpose):
    expires_at = timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)
    code = generate_code(6)
    OneTimeCode.objects.create(
        user=user,
        email=email,
        code=code,
        purpose=purpose,
        expires_at=expires_at,
    )
    return code


def send_code_email(email, code, purpose, username=None):
    subject_map = {
        'verify_email': 'Verify your email address',
        'password_reset': 'Reset your Yuuverse password',
        'login_otp': 'Confirm your login',
    }
    subject = subject_map.get(purpose, 'Your verification code')
    expiry_minutes = getattr(settings, 'OTP_EXPIRY_MINUTES', 10)
    lines = [
        f"Hello {username or ''}".strip(),
        '',
        f"Your code is: {code}",
        f"This code expires in {expiry_minutes} minutes.",
        '',
        'If you did not request this, you can ignore this email.',
    ]
    text_body = '\n'.join(lines)
    if _send_email_via_api(email, subject, text_body):
        return
    send_mail(subject, text_body, settings.EMAIL_FROM, [email])


def _send_email_via_api(to_email, subject, text_body):
    provider = getattr(settings, 'EMAIL_API_PROVIDER', '')
    api_key = getattr(settings, 'EMAIL_API_KEY', '')
    if not provider or not api_key:
        return False
    if provider == 'resend':
        return _send_via_resend(to_email, subject, text_body, api_key)
    return False


def _send_via_resend(to_email, subject, text_body, api_key):
    payload = json.dumps(
        {
            'from': settings.EMAIL_FROM,
            'to': [to_email],
            'subject': subject,
            'text': text_body,
        }
    ).encode('utf-8')
    request = urllib_request.Request(
        'https://api.resend.com/emails', data=payload, method='POST'
    )
    request.add_header('Authorization', f'Bearer {api_key}')
    request.add_header('Content-Type', 'application/json')
    try:
        with urllib_request.urlopen(request, timeout=10) as response:
            response.read()
        return True
    except (HTTPError, URLError, ValueError):
        return False


def get_client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', 'unknown')


def rate_limit(request, key, limit=10, window=60):
    ip = get_client_ip(request)
    cache_key = f"rate:{key}:{ip}"
    current = cache.get(cache_key, 0)
    if current >= limit:
        return False
    if current == 0:
        cache.set(cache_key, 1, timeout=window)
    else:
        try:
            cache.incr(cache_key)
        except ValueError:
            cache.set(cache_key, current + 1, timeout=window)
    return True


def is_moderator(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return user.groups.filter(name='moderator').exists()
