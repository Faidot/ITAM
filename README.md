## ITAM (IT Asset Management)

Modern Django-based IT Asset Management system with asset categories, dynamic asset fields, asset assignment/return, activity logging, and an admin-focused UI.

### Features
- Administrator area: user management, settings, companies, departments
- Assets app:
  - Asset categories and dynamic custom fields
  - Asset creation/editing with bulk handling (quantity vs serial)
  - Auto-generated asset IDs (e.g., HEX-LP-001)
  - Assignment to users or departments (supports quantities for bulk)
  - Returns, status changes (Available, Assigned, Maintenance, Retired, Sold, For Sale)
  - Sale receipt (printable)
  - Activity log on asset detail
  - Asset requests workflow (request, approve/reject, auto-assign)
- UI/UX: Bootstrap 5, compact sidebar, dark mode, tooltips, pagination, search

### Tech Stack
- Python 3.13
- Django 5.2
- SQLite (default)
- Bootstrap 5.3 + Bootstrap Icons

---

## Quick Start (Windows PowerShell)

```powershell
git clone <your-repo-url> ITAM
cd ITAM

# Create virtual env
python -m venv venv
venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Environment (development defaults are safe). Optional .env example shown below.

# Database migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run server on LAN (adjust host/port as needed)
python manage.py runserver 0.0.0.0:8000

# Visit from your machine: http://127.0.0.1:8000
# Visit from another device on LAN: http://<your-ip>:8000
```

## Quick Start (macOS/Linux)

```bash
git clone <your-repo-url> ITAM
cd ITAM

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000

# open http://127.0.0.1:8000
```

---

## Environment Variables

The project reads settings from environment variables with safe development defaults:

- `DJANGO_SECRET_KEY` – secret key (default: dev-insecure-key)
- `DJANGO_DEBUG` – `True` or `False` (default: `True`)
- `DJANGO_ALLOWED_HOSTS` – comma-separated list used only when `DEBUG=False`

Example `.env` (optional, if you use a loader such as `python-dotenv` or export in shell):

```env
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=True
# Only needed when DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your.domain.com,192.168.22.51,localhost,127.0.0.1
```

Note: In development (`DEBUG=True`) all hosts are allowed. For production set `DJANGO_DEBUG=False` and configure `DJANGO_ALLOWED_HOSTS`.

---

## Common Commands

```bash
# Run migrations after model changes
python manage.py makemigrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# Collect static (for production)
python manage.py collectstatic --noinput
```

---

## Login & Roles

- Access admin: `/admin/`
- Application login: `/login/`
- Superuser sees administration links (User Management, Companies, Departments, Asset Categories, Add/Assign/Return, Settings)

---

## Project Structure (high-level)

```text
core/                # Django project settings and urls
accounts/            # Auth, profiles, admin pages, companies, departments
assets/              # Asset models, forms, views, urls, tests
templates/           # HTML templates (base, accounts, assets, requests, etc.)
static/              # CSS/JS assets (Bootstrap, custom)
```

---

## Troubleshooting

- DisallowedHost: add your IP/host to `DJANGO_ALLOWED_HOSTS` when `DJANGO_DEBUG=False`. With `DEBUG=True`, all hosts are allowed.
- Static files not loading in production: ensure `collectstatic` ran and your web server serves `STATIC_ROOT`.
- Database locked (SQLite): stop any other processes using the DB; consider Postgres in multi-user/production setups.

---

## Contributing

Pull requests are welcome. Please open an issue for major changes.

---

## License

MIT (or update accordingly).


