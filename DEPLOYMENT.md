# Yuuverse Forum Deployment (Cloudflared + Gunicorn)

This guide assumes:
- VPS reachable only via Tailscale
- Cloudflared Tunnel for public access
- Email via HTTPS API (no SMTP)

## 0) Safety note
If you ever pasted a Tailscale auth key in chat, rotate it in the Tailscale admin console.

## 1) SSH into VPS via Tailscale
From your local machine:

```
ssh root@100.106.130.80
```

If you use a custom key:

```
ssh -i ~/.ssh/yuuverse_forum root@100.106.130.80
```

## 2) Install system packages
On the VPS (Ubuntu):

```
apt update
apt install -y git python3-venv python3-pip build-essential
```

## 3) Clone the repo

```
mkdir -p /root/yuuverse
git clone https://github.com/yukkisensei/Yuuverseforum /root/yuuverse
cd /root/yuuverse
```

If repo already exists:

```
cd /root/yuuverse
git pull
```

## 4) Create virtualenv + install deps

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 5) Create .env
Create `/root/yuuverse/.env` with your real values:

```
DEBUG=0
SECRET_KEY=CHANGE_ME
ALLOWED_HOSTS=forum.yukki.site
CSRF_TRUSTED_ORIGINS=https://forum.yukki.site
SITE_NAME=Yuuverse
SITE_DOMAIN=forum.yukki.site
TIME_ZONE=Asia/Ho_Chi_Minh
OTP_EXPIRY_MINUTES=10
EMAIL_FROM=noreply@yukki.site
EMAIL_API_PROVIDER=resend
EMAIL_API_KEY=YOUR_API_KEY_HERE
DEFAULT_ADMIN_USERNAME=yuu
DEFAULT_ADMIN_PASSWORD=Yukki_1802
DEFAULT_ADMIN_EMAIL=YOUR_ADMIN_EMAIL
DEFAULT_MOD1_USERNAME=kuzei13
DEFAULT_MOD1_PASSWORD=Lammk36
DEFAULT_MOD1_EMAIL=YOUR_MOD1_EMAIL
DEFAULT_MOD2_USERNAME=namdev
DEFAULT_MOD2_PASSWORD=Vps123@
DEFAULT_MOD2_EMAIL=YOUR_MOD2_EMAIL
RESET_DEFAULT_PASSWORDS=0
```

To generate a secret key:

```
python3 - <<'PY'
import secrets
print(secrets.token_urlsafe(48))
PY
```

Database options:
- SQLite (simple):
  - no extra env needed
- Postgres (recommended):
  - add `DATABASE_URL=postgres://USER:PASS@localhost:5432/DBNAME`

## 6) Django setup

```
source .venv/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput
```

The default admin/mod accounts are created during `migrate`. You can skip
`createsuperuser` unless you want extra accounts.

## 6.1) Default accounts (auto bootstrap)
Accounts are created on first `migrate` if they do not exist:
- Admin: `yuu`
- Mods: `kuzei13`, `namdev`

If you need to reset their passwords later, set:
```
RESET_DEFAULT_PASSWORDS=1
```
Run `python manage.py migrate` again, then set it back to `0`.

## 7) Systemd service (Gunicorn)
Create `/etc/systemd/system/yuuverse.service`:

```
[Unit]
Description=Yuuverse Forum
After=network.target

[Service]
User=root
WorkingDirectory=/root/yuuverse
EnvironmentFile=/root/yuuverse/.env
ExecStart=/root/yuuverse/.venv/bin/gunicorn yuuverse.wsgi:application --bind 127.0.0.1:8000 --workers 4
Restart=always
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

Enable and start:

```
systemctl daemon-reload
systemctl enable --now yuuverse
systemctl status yuuverse
```

## 8) Cloudflared tunnel
If cloudflared is not installed, install it from Cloudflare docs.

Edit `/root/.cloudflared/config.yml`:

```
tunnel: YOUR_TUNNEL_NAME_OR_ID
credentials-file: /root/.cloudflared/YOUR_TUNNEL_ID.json

ingress:
  - hostname: forum.yukki.site
    service: http://127.0.0.1:8000
  - service: http_status:404
```

Map DNS to tunnel (if not done yet):

```
cloudflared tunnel route dns YOUR_TUNNEL_NAME_OR_ID forum.yukki.site
```

Run cloudflared as a service:

```
cloudflared service install
systemctl enable --now cloudflared
systemctl status cloudflared
```

## 9) Email API (Resend example)
- Verify `yukki.site` in Resend
- Create API key
- Set in `.env`:
  - `EMAIL_API_PROVIDER=resend`
  - `EMAIL_API_KEY=...`
- Resend has a free tier and works over HTTPS (443)

## 10) Health check
- Visit `https://forum.yukki.site`
- Test register/login and email code

## Notes
- Admin/mod login always requires email code.
- Set real inboxes for `DEFAULT_ADMIN_EMAIL`, `DEFAULT_MOD1_EMAIL`, `DEFAULT_MOD2_EMAIL`
  so OTP codes can be received.
- Rate limits are in-memory by default; for production, consider Redis.
