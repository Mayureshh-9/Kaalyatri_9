# Deploying the Kaalyatri website on Hostinger

This guide sets up the site on a Hostinger **VPS** running Ubuntu 24.04. The site needs Python, PostgreSQL and a long-running process, which shared hosting does not provide reliably.

What runs where:

| Part | Tool | Port |
|---|---|---|
| Website and API | Flask app, served by Gunicorn | 8000 (internal only) |
| Public entry point | nginx, with HTTPS | 80 and 443 |
| Database | PostgreSQL | 5432 (internal only) |
| Keeps the app running | systemd | — |

Flask also serves the built Angular site, so one service covers the whole website.

Commands marked **[local]** run on your Windows PC. Commands marked **[server]** run on the VPS over SSH.

---

## Part 1: Prepare on your PC

### 1.1 Run the tests
From `Kaalyatri_9\backend`, against a **scratch** database (the tests write data, so never point them at the live one):

```
TEST_DATABASE_URL=postgresql://postgres:PASSWORD@localhost:5432/kaalyatri_scratch python -m unittest discover -s tests -v
```

Expected: `OK`, 63 tests.

### 1.2 Build the website
From `Kaalyatri_9\frontend`:

```
npx ng build
```

Expected: `Application bundle generation complete` with no warnings. The output is in `frontend\dist\kaalyatri\browser`.

### 1.3 Generate a new secret key
This key signs admin logins. **Do not reuse the one in your local `.env`** — it is on the weak list in `config.py`.

```
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Save the output somewhere safe (a password manager). You will paste it into the server's `.env` in Part 4.

### 1.4 Back up the live database
Take a dump now. Keep it safe; it is your rollback point.

```
pg_dump --dbname="postgresql://USER:PASSWORD@localhost:5432/kaalyatri" --format=custom --file="C:\Projects\Kaalyatri\_backup_pre_deploy\kaalyatri_pre_deploy.dump"
```

---

## Part 2: Buy and prepare the server

### 2.1 Get a VPS
1. In hPanel, go to **VPS** and buy a plan. 2 GB RAM is a comfortable minimum for this site.
2. Choose **Ubuntu 24.04** as the operating system and set a root password (or add your SSH key).
3. Wait until the status shows running, then note the **IP address**.

### 2.2 Point your domain at the server
1. In hPanel, open **Domains** → your domain → **DNS zone**.
2. Add an **A record** with name `@` pointing to the VPS IP, and another with name `www` pointing to the same IP.
3. DNS changes can take up to a few hours. Continue meanwhile.

> Labels in hPanel change from time to time. If a menu name differs, look for the closest match.

### 2.3 Connect and install the software
**[local]** Connect to the server:

```
ssh root@YOUR_SERVER_IP
```

**[server]** Install everything:

```
apt update && apt upgrade -y
apt install -y python3 python3-venv python3-pip postgresql nginx certbot python3-certbot-nginx ufw
```

Open only the ports the site needs:

```
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw enable
```

Create the service user and folders:

```
adduser --system --group --home /srv/kaalyatri kaalyatri
mkdir -p /srv/kaalyatri/backend /srv/kaalyatri/browser /var/lib/kaalyatri/uploads /var/cache/kaalyatri/media
chown -R kaalyatri:www-data /var/lib/kaalyatri /var/cache/kaalyatri
chown -R kaalyatri:kaalyatri /srv/kaalyatri
```

### 2.4 Create the database
Pick a strong password and replace `STRONG_DB_PASSWORD`:

```
sudo -u postgres psql -c "CREATE USER kaalyatri WITH PASSWORD 'STRONG_DB_PASSWORD';"
sudo -u postgres psql -c "CREATE DATABASE kaalyatri OWNER kaalyatri;"
```

---

## Part 3: Upload the files

**[local]** Upload the backend (without the virtual environment, caches or secrets) and the built website:

```
scp -r backend\app.py backend\config.py backend\models.py backend\catalog.py backend\admin_content.py backend\site_content.py backend\site_server.py backend\utils.py backend\security.py backend\auth.py backend\seed.py backend\create_admin.py backend\requirements.txt backend\alembic.ini backend\alembic backend\deploy backend\itinerary_parser.py backend\populate_itinerary_spots.py backend\.env.example root@YOUR_SERVER_IP:/srv/kaalyatri/backend/
scp -r frontend\dist\kaalyatri\browser\* root@YOUR_SERVER_IP:/srv/kaalyatri/browser/
```

> Do **not** upload `backend\.env`, `backend\.venv`, `backend\.media_cache`, `backend\uploads`, or any `.dump` file. The `.env` on the server is created fresh in Part 4.

> Tip: if you prefer one command, install WinSCP (free) and drag the folders across instead.

**[server]** Fix ownership:

```
chown -R kaalyatri:kaalyatri /srv/kaalyatri
```

Copy your database dump to the server (**[local]**, then **[server]** to restore it):

```
scp "C:\Projects\Kaalyatri\_backup_pre_deploy\kaalyatri_pre_deploy.dump" root@YOUR_SERVER_IP:/tmp/
```

```
sudo -u postgres pg_restore --dbname=kaalyatri --no-owner --no-privileges /tmp/kaalyatri_pre_deploy.dump
sudo -u postgres psql -d kaalyatri -c "REASSIGN OWNED BY postgres TO kaalyatri;"
rm /tmp/kaalyatri_pre_deploy.dump
```

Check the database is at the latest migration (it should show `0005_cover_photo_credits (head)`):

```
cd /srv/kaalyatri/backend
sudo -u kaalyatri python3 -m venv .venv
sudo -u kaalyatri .venv/bin/pip install -r requirements.txt
sudo -u kaalyatri .venv/bin/alembic current
```

> If `alembic current` shows nothing or an older revision, stop and ask before continuing. Do not run new migrations on the live data without a backup first.

---

## Part 4: Configure the server

**[server]** Create the settings file. Use `nano /srv/kaalyatri/backend/.env` and paste this, then replace each `<...>` value:

```
FLASK_APP=app.py
APP_ENV=production
FLASK_DEBUG=0

SECRET_KEY=<the key from step 1.3>
ACCESS_TOKEN_EXPIRE_MINUTES=120

DATABASE_URL=postgresql://kaalyatri:<STRONG_DB_PASSWORD>@localhost:5432/kaalyatri

OWNER_EMAIL=<your owner email>
FRONTEND_ORIGIN=https://<yourdomain.com>,https://www.<yourdomain.com>
SITE_URL=https://<yourdomain.com>

MAX_UPLOAD_MB=15
TRUSTED_PROXIES=1
RATE_LIMITS_ENABLED=1

# Online payment. Leave these empty until the Razorpay account is set up (see docs/PAYMENTS.md).
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=

FRONTEND_DIST=/srv/kaalyatri/browser
UPLOAD_ROOT=/var/lib/kaalyatri/uploads
MEDIA_CACHE_ROOT=/var/cache/kaalyatri/media
```

Lock the file down so only the service can read it:

```
chown kaalyatri:kaalyatri /srv/kaalyatri/backend/.env
chmod 600 /srv/kaalyatri/backend/.env
```

The app refuses to start in production if the secret key is missing, too short, or on the weak list. If it won't start, that is why.

---

## Part 5: Create the admin account and start the site

### 5.1 Create your admin account
**[server]**

```
cd /srv/kaalyatri/backend
sudo -u kaalyatri .venv/bin/python create_admin.py you@example.com "Your Name" admin
```

Enter a strong password (at least 8 characters) when asked. The password is not shown or saved.

Then **change the existing admin passwords** too: sign in to the admin panel and use **My Account**, or re-run `create_admin.py` with each existing staff email. Old passwords from development must not be used on the live site.

### 5.2 Install and start the service
```
cp /srv/kaalyatri/backend/deploy/kaalyatri.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now kaalyatri
systemctl status kaalyatri --no-pager
```

Expected: `active (running)`. Test the app directly on the server:

```
curl -s http://127.0.0.1:8000/api/health
```

Expected: a JSON reply with a healthy status.

### 5.3 Connect nginx
```
cp /srv/kaalyatri/backend/deploy/nginx.conf /etc/nginx/sites-available/kaalyatri
```

Edit `/etc/nginx/sites-available/kaalyatri` and replace `example.com` with your domain (both lines), then:

```
ln -s /etc/nginx/sites-available/kaalyatri /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
```

### 5.4 Turn on HTTPS
```
certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

Choose the option to redirect HTTP to HTTPS when asked. Certificates renew automatically.

---

## Part 6: Check the live site

Open `https://yourdomain.com` and check:

- [ ] Home page loads with photos, logo and the search bar.
- [ ] A tour page opens, and its itinerary photos show.
- [ ] `https://yourdomain.com/nope` shows the "not found" page, and the browser reports a 404.
- [ ] The phone layout looks right (open the site on your own phone).
- [ ] Booking form: send a test request, then check it appears in the admin dashboard. **Delete it afterwards.**
- [ ] `https://yourdomain.com/admin` — sign in with your new admin account.
- [ ] The WhatsApp button opens WhatsApp.

Useful server commands:

```
journalctl -u kaalyatri -n 100 --no-pager      # application log
tail -n 100 /var/log/nginx/error.log           # web server errors
systemctl restart kaalyatri                    # after a settings change
```

---

## Part 7: Backups (do this before you take real bookings)

Create a daily backup at 2:30 am, kept for 14 days:

```
mkdir -p /var/backups/kaalyatri && chown postgres:postgres /var/backups/kaalyatri
cat > /usr/local/bin/kaalyatri-backup.sh <<'EOF'
#!/bin/sh
set -e
sudo -u postgres pg_dump --format=custom --file=/var/backups/kaalyatri/kaalyatri-$(date +%F).dump kaalyatri
find /var/backups/kaalyatri -name 'kaalyatri-*.dump' -mtime +14 -delete
EOF
chmod +x /usr/local/bin/kaalyatri-backup.sh
(crontab -l 2>/dev/null; echo "30 2 * * * /usr/local/bin/kaalyatri-backup.sh") | crontab -
```

Also download a copy to your PC now and then. A backup only on the same server is lost if the server is.

---

## Updating the site later

1. **[local]** Run the tests and `npx ng build` as in Part 1.
2. **[local]** Upload the changed files (same `scp` as Part 3).
3. **[server]** If the backend changed, install packages and migrate. Back up the database first:
   ```
   /usr/local/bin/kaalyatri-backup.sh
   cd /srv/kaalyatri/backend
   sudo -u kaalyatri .venv/bin/pip install -r requirements.txt
   sudo -u kaalyatri .venv/bin/alembic upgrade head
   ```
4. **[server]** Restart: `systemctl restart kaalyatri`

---

## Known limits

- This guide was written on Windows. The Linux steps have not been run on a live server yet, so expect to fix small things on the first attempt. Check the logs if a step fails.
- The site sends no email. Booking requests appear only on the admin dashboard, so someone must check it.
- Payments are not taken online.
