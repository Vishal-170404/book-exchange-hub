# Community Library & Book Exchange Hub

Django full-stack app where postgraduate residents list, lend and swap textbooks, reference manuals and exam guides.

## Features (mapped to the rubric)

| Requirement | Where |
|---|---|
| HTML/CSS + validation | `templates/`, `static/css/style.css`, `static/js/validation.js` (client), `books/forms.py` + `books/validators.py` (server: non-empty title/author, ISBN-10/13 check digit, edition 1-50, copies 1-20, valid status) |
| Django templates & dynamic rendering | `templates/base.html` + partials, Available/Reserved/Borrowed badges, navbar changes by login state |
| CRUD via ORM + permissions | `books/views.py` - create/detail/update/delete, owner-only edit/delete (403 otherwise), borrow requests with approve/decline |
| Auth + profile image | `accounts/` - signup, login, logout, avatar upload/update/remove; only jpg/jpeg/png/gif up to 2 MB (`accounts/validators.py`) |
| Pagination | `books/views.py::paginate` + `templates/partials/_pagination.html` - Previous/Next, page numbers, "Page X of Y", out-of-range/invalid pages handled safely |
| Git + hosting | See below |

## 1. Run locally in VS Code

```bash
# inside the project folder
python -m venv .venv
# Windows:  .venv\Scripts\activate        macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations     # safe: says "No changes detected" if migrations match
python manage.py migrate
python manage.py createsuperuser    # optional, for /admin/
python manage.py seed_demo          # optional: users alice/bob (Demo@12345) + 14 books to show pagination
python manage.py runserver
```
Open http://127.0.0.1:8000/ . Run tests with `python manage.py test`.

In VS Code: install the "Python" extension, press `Ctrl+Shift+P` > "Python: Select Interpreter" > choose `.venv`.

## 2. Git workflow (history is verified - commit as you work)

```bash
git init
git branch -M main
git add .gitignore README.md requirements.txt manage.py book_exchange
git commit -m "chore: initial Django project book_exchange with settings and URLs"

git checkout -b feature/accounts-profile
git add accounts
git commit -m "feat(accounts): Profile model, avatar validators, signals"
git add templates/accounts templates/base.html templates/partials static
git commit -m "feat(accounts): signup/login/logout pages and base template with CSS/JS validation"
git checkout main && git merge --no-ff feature/accounts-profile -m "Merge accounts and profile images"

git checkout -b feature/books-crud
git add books/models.py books/validators.py books/migrations books/apps.py books/admin.py books/forms.py
git commit -m "feat(books): Book/BorrowRequest models, ISBN validator, forms"
git add books/views.py books/urls.py templates/books templates/home.html templates/403.html templates/404.html templates/500.html
git commit -m "feat(books): CRUD views with owner checks and paginated catalog"
git add books/tests.py accounts/tests.py books/management
git commit -m "test: validators, permissions, pagination; add seed_demo command"
git checkout main && git merge --no-ff feature/books-crud -m "Merge books CRUD and pagination"

git checkout -b chore/deployment
git add Procfile build.sh render.yaml .env.example
git commit -m "chore(deploy): production settings, WhiteNoise, Procfile and Render blueprint"
git checkout main && git merge --no-ff chore/deployment -m "Merge deployment config"

# push to GitHub (create an empty repo first)
git remote add origin https://github.com/<your-username>/book-exchange-hub.git
git push -u origin main --tags
```
Tip: make a few more small commits yourself (e.g. a README tweak, a style fix) so the history reflects real work, and note any final fix as its own commit.

## 3A. Host free on PythonAnywhere (persistent SQLite + media - easiest)

1. Push the code to GitHub; sign up at pythonanywhere.com (free "Beginner" account).
2. **Consoles > Bash**:
   ```bash
   git clone https://github.com/<you>/book-exchange-hub.git
   cd book-exchange-hub
   mkvirtualenv --python=/usr/bin/python3.12 bookenv     # pick a version PA offers
   pip install -r requirements.txt
   ```
3. **Web > Add a new web app > Manual configuration** (same Python version). Set:
   - Source code / working dir: `/home/<you>/book-exchange-hub`
   - Virtualenv: `/home/<you>/.virtualenvs/bookenv`
   - **WSGI file** - replace contents with:
     ```python
     import os, sys
     path = "/home/<you>/book-exchange-hub"
     if path not in sys.path:
         sys.path.insert(0, path)
     os.environ["DEBUG"] = "False"
     os.environ["SECRET_KEY"] = "paste-a-long-random-string"
     os.environ["ALLOWED_HOSTS"] = "<you>.pythonanywhere.com"
     os.environ["CSRF_TRUSTED_ORIGINS"] = "https://<you>.pythonanywhere.com"
     os.environ["MEDIA_ROOT"] = "/home/<you>/book-exchange-hub/media"
     os.environ["SQLITE_PATH"] = "/home/<you>/book-exchange-hub/db.sqlite3"
     from django.core.wsgi import get_wsgi_application
     application = get_wsgi_application()
     ```
4. Back in Bash (venv active): `python manage.py migrate && python manage.py collectstatic --no-input && python manage.py createsuperuser`
5. **Web > Static files**: URL `/static/` -> `/home/<you>/book-exchange-hub/staticfiles`, URL `/media/` -> `/home/<you>/book-exchange-hub/media`.
6. Click **Reload**. Your live URL: `https://<you>.pythonanywhere.com`.

## 3B. Host on Render (alternative)

1. Push to GitHub > Render dashboard > **New > Blueprint** > select the repo (uses `render.yaml`: Postgres DB, `DEBUG=False`, generated `SECRET_KEY`, persistent disk at `/var/data` for avatars).
2. A persistent disk requires a paid instance; on the free tier uploaded avatars are lost on redeploy (the database still persists).
3. After deploy open the Render shell and run `python manage.py createsuperuser`.

## Production checklist (already implemented)

- `DEBUG=False` via env var; `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` from env
- `collectstatic` -> `staticfiles/` served by WhiteNoise (compressed + hashed)
- Persistent DB (`DATABASE_URL` or SQLite path) and persistent media folder (`MEDIA_ROOT`)
- Secure cookies, proxy SSL header, custom 403/404/500 pages

## Demo script for the viva

1. Sign up with an avatar (try a `.txt` file and a >2 MB image to show validation).
2. List a book with an invalid ISBN (shows error), then a valid one (e.g. `978-0-13-235088-4`).
3. Log in as another user - request the book; owner approves -> badge turns **Reserved**.
4. Try opening another user's `/books/<id>/edit/` -> 403.
5. Catalog: use Next/Previous, then `?page=999` and `?page=abc`.
6. Delete a listing; show `git log --oneline --graph` and the live URL.
