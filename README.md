# Kaalyatri Tours & Travels

Website and admin panel for a tour operator. Customers browse destinations and tours, read full itineraries, and send booking requests and enquiries. Staff manage all of this, and the website's content, from the admin panel.

| Part | Technology |
|---|---|
| Frontend | Angular 17 |
| Backend | Python, Flask, SQLAlchemy |
| Database | PostgreSQL |
| Migrations | Alembic |

```
backend/
  app.py            App setup, auth, bookings, enquiries, older admin routes
  catalog.py        Public read APIs (home, destinations, tours, search)
  admin_content.py  Admin APIs for destinations, dates, photos, reviews and enquiries
  site_server.py    Images, resized media, sitemap, robots.txt, serving the built site
  site_content.py   Site settings and their defaults
  security.py       Login checks and the role policy
  models.py         Database tables
  alembic/          Database migrations
  tests/            API tests
frontend/src/app/   Angular pages, components and services
docs/               Audit report
```

## Local setup

You need Python 3.10+, Node.js 18+ and PostgreSQL 14+.

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then edit DATABASE_URL and SECRET_KEY
```

Generate a secret key and put it in `.env`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 2. Database

**New, empty database:**

```bash
psql -U postgres -c "CREATE DATABASE kaalyatri;"
alembic upgrade head
python seed.py                  # optional starter content; refuses to run if tours or bookings exist
python create_admin.py you@example.com "Your Name" admin
```

**Database created before Alembic was set up** (it has tables but no `alembic_version` table). Back it up, then tell Alembic the existing tables are already there:

```bash
pg_dump --format=custom --file=backup.dump "$DATABASE_URL"
alembic stamp 0001_baseline
alembic upgrade head
```

### 3. Run

```bash
# Terminal 1: API on http://localhost:5000
cd backend && python app.py

# Terminal 2: site on http://localhost:4200
cd frontend && npm install && npm start
```

The admin panel is at `/admin`.

## Staff roles

| Role | Can do |
|---|---|
| `admin` | Everything |
| `editor` | Tours and website content. No customer records or staff accounts. |
| `sales` | Bookings, enquiries, calls and quotations. Read-only access to tours. |

Create a staff account, or reset a forgotten password, with:

```bash
python create_admin.py person@example.com "Their Name" sales
```

Staff can change their own password under **My Account** in the admin panel.

## How booking works

A form submission creates a **request**, not a booking. It gets a reference such as `KY-26-4DW2N9`, and the customer is told plainly that it is not confirmed. No seat is held and no payment is taken.

Staff then follow up and set the status: New request → Contacted → Confirmed → Completed, or Cancelled. Departure seats are counted only when a booking is Confirmed, and confirming warns if a departure would be oversold.

There is no payment gateway and no email sending. New requests appear on the admin dashboard, so someone needs to check it.

## Itinerary photos

Spot photos in `frontend/src/assets/images/spots/` come from Wikimedia Commons. Their licences require credit, so tour pages show each photographer and licence, and the full list is in `docs/PHOTO_CREDITS.md`. Changing a spot's photo in the admin panel removes the old credit automatically.

## Tests

The tests write data, so they refuse to run unless the database name contains `test` or `scratch`:

```bash
cd backend
createdb kaalyatri_test
DATABASE_URL=postgresql://user:pass@localhost:5432/kaalyatri_test alembic upgrade head
DATABASE_URL=postgresql://user:pass@localhost:5432/kaalyatri_test python seed.py
TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/kaalyatri_test python -m unittest discover -s tests -v
```

## Production

```bash
cd frontend && npm run build    # outputs to frontend/dist/kaalyatri/browser
cd ../backend && gunicorn -w 4 -b 127.0.0.1:5000 app:app
```

Flask serves the built site, the API, images, `sitemap.xml` and `robots.txt` from one process, and adds page titles and link-preview tags to the HTML for each tour and destination. Put nginx or a similar proxy in front of it for HTTPS.

Set these in `.env` on the server:

| Variable | Value |
|---|---|
| `APP_ENV` | `production`. The app then refuses to start with a weak or published `SECRET_KEY`. |
| `SECRET_KEY` | A new random value |
| `DATABASE_URL` | The production database |
| `SITE_URL` | The public address, such as `https://www.example.com` |
| `FRONTEND_ORIGIN` | The same public address |
| `TRUSTED_PROXIES` | `1` behind one proxy. Rate limits need this to see real visitor addresses. |
| `UPLOAD_ROOT` | A folder that survives deployments, and is included in backups |

Rate limits are counted per server process, so with 4 workers the effective limit can be up to 4 times higher.

Never run `seed_itinerary_spots_table.py` or `update_itineraries.py` against a live database. They are one-off content scripts that replace existing rows.
