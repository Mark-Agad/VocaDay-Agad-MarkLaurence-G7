# VocaDay

VocaDay is a web-based vocabulary-building platform for students and self-learners. Instead of looking up a word once and forgetting it, users can search any English word, save it to a personal list, and come back to it later.

Built with Python, Django (templates for the frontend), PostgreSQL hosted on Supabase, and deployed on Render.

## Live Deployment

- **Deployment Link:** https://vocaday-agad-marklaurence-g7.onrender.com
- **GitHub Repository:** https://github.com/Mark-Agad/VocaDay-Agad-MarkLaurence-G7

*(Note: Free Render hosting sleeps after inactivity, so the first page load may take up to a minute.)*

## Test Accounts

| Role | Username | Password |
|---|---|---|
| Admin | `TestAdmin1` | `Admin2026` |
| Member | `TestMember` | `Test2026` |

## Core Feature: Word Search and Saved Words

A logged-in member can:

- **Search** any English word and see its definition, phonetics, example sentences, and audio using the Free Dictionary API.
- **Save** the word to a personal vocabulary list. A word cannot be saved twice by the same user.
- **View** saved words on the My Words page and in the Recently Saved Words card on the member dashboard.
- **Remove** a word from the saved list.

Every successful search is stored (each word once) and logged. If a word is not found, or the Free Dictionary API cannot be reached, a clear error message is shown.

## Account Features (Project Development 1)

- Registration with validation and hashed passwords
- Login and logout
- Role-based dashboards: **Member** and **Admin** (the admin sees system-wide totals only, never a user's saved words)
- User profile: view and edit your own details

## Local Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/Mark-Agad/VocaDay-Agad-MarkLaurence-G7.git
   cd VocaDay-Agad-MarkLaurence-G7
   ```

2. Create and activate a virtual environment:

   ```bat
   python -m venv venv
   venv\Scripts\activate
   ```

   On Mac or Linux, use `source venv/bin/activate` instead.

3. Install the packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file next to `manage.py` with your Supabase database details (Supabase project → **Connect** → **Session pooler**):

   ```env
   SECRET_KEY=your-django-secret-key
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost
   CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
   DB_NAME=postgres
   DB_USER=your-supabase-user
   DB_PASSWORD=your-database-password
   DB_HOST=your-supabase-host
   DB_PORT=5432
   ```

   Set `DEBUG=False` when testing the custom error pages or deploying. The `.env` file is not committed to the repository.

5. Create the database tables:

   ```bash
   python manage.py migrate
   ```

6. Create an admin account (it automatically gets the Admin role):

   ```bash
   python manage.py createsuperuser
   ```

7. Start the server:

   ```bash
   python manage.py runserver
   ```

8. Open `http://127.0.0.1:8000/`. Members register from the Register page.

## Deployment Steps (Render + Supabase)

1. Added `gunicorn` and `whitenoise` to `requirements.txt`.
2. Configured `STATIC_ROOT`, `WhiteNoiseMiddleware`, `CompressedStaticFilesStorage`, `CSRF_TRUSTED_ORIGINS`, and Render HTTPS proxy/cookie settings in `vocaday_project/settings.py`.
3. Merged the deployment configuration through `develop` into `main`.
4. Created a Free **Web Service** on Render connected to the `main` branch of this repository:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate`
   - **Start Command:** `gunicorn vocaday_project.wsgi:application`
5. Configured environment variables on Render: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=vocaday-agad-marklaurence-g7.onrender.com`, `CSRF_TRUSTED_ORIGINS=https://vocaday-agad-marklaurence-g7.onrender.com`, and Supabase Session Pooler credentials (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
6. Verified the live site over HTTPS in an incognito browser (login/logout, role access control, search, audio, save/remove, Django Admin static files, and custom 404 page).

## Branches

- `main`: stable / deployed code only
- `develop`: integration branch
- `feature/*`: one branch per feature (Project Development 2)
- `fix/*`, `hardening/*`, `test/*`: fixes, hardening, and tests (Project Development 3)
- `deploy/*`: deployment configuration and documentation (Project Development 4)

All work branches are merged into `develop` by Pull Request, then released from `develop` into `main`.

## Running the Tests

With the virtual environment active and `.env` set up:

```bash
python manage.py test --keepdb
```

The tests use mocked dictionary responses, so no internet connection is needed. `--keepdb` reuses the temporary test database (`test_<DB_NAME>`) cleanly with Supabase's Session pooler.