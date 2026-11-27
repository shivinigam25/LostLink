# LostLink — Django Lost & Found Platform

A local-first Django application with SQLite for development and PostgreSQL support for deployment.

## Included features
- Account registration, login and role-aware access (regular user / staff admin).
- Lost and found reports with optional image uploads.
- Admin approval queue; unapproved reports are not publicly visible.
- Explainable automatic matching using category, text similarity and event-date proximity.
- Claim / handover requests with admin approval.
- Email OTP verification (console email backend locally; configure SMTP for production).
- Digital chain-of-custody events and permission-checked history.
- Django admin panel for database and operational management.

## Run locally in VS Code

Requires Python 3.10+.

### Windows PowerShell
```powershell
py -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000. Admin panel: http://127.0.0.1:8000/admin/

Local OTP codes are printed by Django's console email backend in the terminal where `runserver` is running.

## PostgreSQL deployment

1. Create a PostgreSQL database with your hosting provider.
2. Set `DATABASE_URL` to a PostgreSQL connection URL, for example:
   `postgresql://username:password@host:5432/lostlink`
3. Set `DEBUG=False`, a strong `SECRET_KEY`, and the correct `ALLOWED_HOSTS`.
4. Configure SMTP environment variables by changing `EMAIL_BACKEND` to `django.core.mail.backends.smtp.EmailBackend` and adding Django's `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` settings in `lostlink/settings.py` (or your deployment environment settings).
5. Run `python manage.py migrate` and `python manage.py collectstatic --noinput`.
6. Start with `gunicorn lostlink.wsgi:application`.

For production, use HTTPS, a managed persistent media-storage service, backups, secure secret management, and a real SMTP provider. Do not use SQLite for concurrent production workloads.

## Roles and admin access
- A regular account can submit reports and request claims.
- Staff users can access `/admin-review/` and the Django admin.
- Create the first staff account with `createsuperuser`.

## Important implementation notes
- Matching is a lightweight heuristic, not an AI identity determination. Admin review remains required.
- OTPs are hashed in the database, expire after 10 minutes, and are limited to five attempts.
- The current OTP is sent to the claimant's registered email. The local console backend prints it in the server terminal.
- Admin review links in this starter are protected by staff login and CSRF-safe POST should be used before a public production launch. Convert moderation actions to POST forms and add audit logging/rate limits as part of production hardening.
- Handover completion is recorded only after OTP verification. For a real-world deployment, confirm both parties' identity and consent before releasing property.
