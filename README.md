# Yuuverse Forum

A simple forum inspired by Wikipedia. Posts are organized by topic, have a primary language, and can be translated by moderators (with optional AI translation labels).

## Features
- Topics (categories), tags, posts, comments
- Login, registration, password reset
- Email verification with 6-digit code (expires in 10 minutes)
- Admin/mod login requires email code every time
- Language selector saved per account and session
- Light/dark theme toggle with account preference
- Rate limits on login, registration, posting, and comments

## Quick start (local)
1) Create a virtual environment
2) Install dependencies
   - `pip install -r requirements.txt`
3) Configure environment variables (optional)
4) Run migrations
   - `python manage.py migrate`
5) Create a superuser
   - `python manage.py createsuperuser`
6) Start the server
   - `python manage.py runserver`

Default topics are seeded after migrations, and the `moderator` group is created automatically.

## Environment variables
- `SECRET_KEY`: Django secret key
- `DEBUG`: `1` for dev, `0` for prod
- `ALLOWED_HOSTS`: comma-separated hosts (example: `forum.yukki.site`)
- `CSRF_TRUSTED_ORIGINS`: comma-separated origins (example: `https://forum.yukki.site`)
- `SITE_NAME`: display name (default: `Yuuverse`)
- `SITE_DOMAIN`: domain name (default: `forum.yukki.site`)
- `EMAIL_FROM`: sender address (default: `noreply@yukki.site`)
- `OTP_EXPIRY_MINUTES`: default 10

## Email settings (SMTP)
Set these for production email delivery:
- `EMAIL_BACKEND`: `django.core.mail.backends.smtp.EmailBackend`
- `EMAIL_HOST`, `EMAIL_PORT`
- `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
- `EMAIL_USE_TLS` or `EMAIL_USE_SSL`

## Admin/mod login OTP
Admins and moderators (staff or users in the `moderator` group) must confirm every login with an email code. Ensure they have a verified email.

## Language list
The language selector uses `pycountry` to list ISO 639-1 languages. If `pycountry` is unavailable, it falls back to Django's `LANGUAGES`. You can override `LANGUAGES` in `yuuverse/settings.py` if needed.

## Deployment notes (Ubuntu)
- Run `python manage.py collectstatic` when `DEBUG=0`.
- Use Gunicorn behind Nginx or Caddy.
- Consider a production cache backend (Redis) for rate limiting and performance.

Example Gunicorn command:
`gunicorn yuuverse.wsgi:application --bind 0.0.0.0:8000 --workers 4`

## Paths
- App code: `forum/`
- Templates: `forum/templates/forum/`
- Static assets: `forum/static/forum/`

Copyright yuka 2026
