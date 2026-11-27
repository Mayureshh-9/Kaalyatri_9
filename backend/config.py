import os
import secrets

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

APP_ENV = (os.environ.get("APP_ENV") or os.environ.get("FLASK_ENV") or "development").lower()
IS_PRODUCTION = APP_ENV == "production"

# Values that have appeared in this repository and must never sign tokens in production.
KNOWN_WEAK_SECRETS = {
    "",
    "change-this-to-a-random-secret-key",
    "kaalyatri-time-travel-secret-2026",
}


def _secret_key() -> str:
    value = os.environ.get("SECRET_KEY", "")
    if IS_PRODUCTION and (value in KNOWN_WEAK_SECRETS or len(value) < 32):
        raise RuntimeError("SECRET_KEY must be set to a random value of at least 32 characters in production.")
    # Without a configured key, development gets a throwaway one: tokens simply stop working on restart.
    return value or secrets.token_urlsafe(48)


def _database_url() -> str:
    value = os.environ.get("DATABASE_URL")
    if not value:
        raise RuntimeError("DATABASE_URL is not set. Copy backend/.env.example to backend/.env and configure it.")
    return value


def _origins() -> list:
    raw = os.environ.get("FRONTEND_ORIGIN", "http://localhost:4200")
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


class Config:
    APP_ENV = APP_ENV
    IS_PRODUCTION = IS_PRODUCTION
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1" and not IS_PRODUCTION

    SECRET_KEY = _secret_key()
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))

    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    OWNER_EMAIL = os.environ.get("OWNER_EMAIL", "")
    FRONTEND_ORIGINS = _origins()
    # Public address of the site, used in the sitemap and canonical links.
    SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")

    COMPANY_NAME = "Kaalyatri Tours & Travels"
    COMPANY_TAGLINE = "Journeys Beyond Destinations"

    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "15")) * 1024 * 1024

    # New uploads are written here. Existing images keep being served from the frontend assets folder.
    UPLOAD_ROOT = os.environ.get("UPLOAD_ROOT") or os.path.join(BASE_DIR, "uploads")
    FRONTEND_ASSETS_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend", "src", "assets"))
    MEDIA_CACHE_ROOT = os.environ.get("MEDIA_CACHE_ROOT") or os.path.join(BASE_DIR, ".media_cache")
    # Built Angular app. When it exists, Flask serves the whole site from one process.
    FRONTEND_DIST = os.environ.get("FRONTEND_DIST") or os.path.abspath(
        os.path.join(BASE_DIR, "..", "frontend", "dist", "kaalyatri", "browser")
    )

    # Where /assets files are looked up, in order. A deployed server may only have the built site.
    ASSET_ROOTS = (UPLOAD_ROOT, FRONTEND_ASSETS_ROOT, os.path.join(FRONTEND_DIST, "assets"))

    # Razorpay. Online payment is switched on only when the key pair is set, so the site keeps working without it.
    RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "").strip()
    RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
    RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()
    PAYMENTS_ENABLED = bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET)

    # Cloudflare R2 bucket for admin uploads, for hosts whose disk is wiped on restart. See storage.py.
    R2_ACCOUNT_ID = os.environ.get("R2_ACCOUNT_ID", "").strip()
    R2_ACCESS_KEY_ID = os.environ.get("R2_ACCESS_KEY_ID", "").strip()
    R2_SECRET_ACCESS_KEY = os.environ.get("R2_SECRET_ACCESS_KEY", "").strip()
    R2_BUCKET = os.environ.get("R2_BUCKET", "").strip()
    R2_ENABLED = bool(R2_ACCOUNT_ID and R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY and R2_BUCKET)

    # How many reverse proxies (nginx, a load balancer) sit in front of this app.
    TRUSTED_PROXIES = int(os.environ.get("TRUSTED_PROXIES", "0"))

    RATE_LIMITS_ENABLED = os.environ.get("RATE_LIMITS_ENABLED", "1") == "1"
