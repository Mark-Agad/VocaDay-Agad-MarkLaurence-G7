# VocaDay

VocaDay is a web-based vocabulary-building platform for students and self-learners. Instead of looking up a word once and forgetting it, users can search any English word, save it to a personal list, and come back to it later.

Built with Python, Django (templates for the frontend) and PostgreSQL hosted on Supabase.

## Core Feature: Word Search and Saved Words

A logged-in member can:

- **Search** any English word and see its definition, phonetics, example sentences and audio, using the Free Dictionary API.
- **Save** the word to a personal vocabulary list. A word cannot be saved twice by the same user.
- **View** saved words on the My Words page and in the Recently Saved Words card on the member dashboard.
- **Remove** a word from the saved list.

Every successful search is stored (each word once) and logged. If a word is not found, or the Free Dictionary API cannot be reached, a clear error message is shown.

## Account Features (Project Development 1)

- Registration with validation and hashed passwords
- Login and logout
- Role-based dashboards: **Member** and **Admin** (the admin sees system-wide totals only, never a user's saved words)
- User profile: view and edit your own details

## Setup

1. Clone the repository:

   ```
   git clone https://github.com/Mark-Agad/VocaDay-Agad-MarkLaurence-G7.git
   cd VocaDay-Agad-MarkLaurence-G7
   ```

2. Create and activate a virtual environment:

   ```
   python -m venv venv
   venv\Scripts\activate
   ```

   On Mac or Linux, use `source venv/bin/activate` instead.

3. Install the packages:

   ```
   pip install -r requirements.txt
   ```

4. Create a `.env` file next to `manage.py` with your own Supabase database details (Supabase project, then **Connect**, then **Session pooler**):

   ```
   SECRET_KEY=your-django-secret-key
  DEBUG=True
  ALLOWED_HOSTS=127.0.0.1,localhost
  DB_NAME=postgres
  DB_USER=your-supabase-user
  DB_PASSWORD=your-database-password
  DB_HOST=your-supabase-host
  DB_PORT=5432
   ```
   Set DEBUG=False when testing the custom error pages or deploying.

   The `.env` file is not committed to the repository.

5. Create the database tables:

   ```
   python manage.py migrate
   ```

6. Create an admin account (it automatically gets the Admin role):

   ```
   python manage.py createsuperuser
   ```

7. Start the server:

   ```
   python manage.py runserver
   ```

8. Open `http://127.0.0.1:8000/`. Members register from the Register page.

## Branches

- `main`: stable code only
- `develop`: integration branch
- `feature/*`: one branch per feature (Project Development 2)
- `fix/*`, `hardening/*`, `test/*`: fixes, hardening and tests (Project Development 3)

All work branches are merged into `develop` by Pull Request.

## Running the tests

With the virtual environment active and `.env` set up:

```
python manage.py test 

(if error try)
python manage.py test --keepdb

```

The tests use mocked dictionary responses, so no internet connection is needed.
Django creates a temporary test database (`test_<DB_NAME>`) and removes it afterwards.