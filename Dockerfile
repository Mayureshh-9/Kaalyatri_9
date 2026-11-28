# Builds the whole website into one image: the Angular site is compiled first,
# then served by the Flask app together with the API. Used by Render (see render.yaml).

# ---- Stage 1: build the Angular site ----
FROM node:20-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npx ng build

# ---- Stage 2: the Flask app ----
FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    FRONTEND_DIST=/app/frontend/dist/kaalyatri/browser \
    UPLOAD_ROOT=/app/data/uploads \
    MEDIA_CACHE_ROOT=/app/data/media-cache

WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
COPY --from=frontend /app/frontend/dist/kaalyatri/browser /app/frontend/dist/kaalyatri/browser

# Runs as an unprivileged user. Uploads and resized images go to /app/data, which is temporary
# on Render's free plan: uploads are kept safe in R2, and resized images are simply rebuilt.
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /app/data/uploads /app/data/media-cache \
    && chown -R app:app /app/data
USER app

# Resizes every shipped image now, on the build machine, so visitors never wait for it and a
# restart keeps the results. The settings are placeholders: this step never touches a database.
RUN DATABASE_URL=postgresql://build@localhost/unused \
    SECRET_KEY=build-only-placeholder-not-used-at-runtime-0123456789 \
    python prewarm_media.py

# Brings the database schema up to date, then starts the web server on Render's $PORT.
CMD ["sh", "-c", "alembic upgrade head && exec gunicorn -c deploy/gunicorn.render.py app:app"]
