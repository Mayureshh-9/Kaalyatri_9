"""Shared helpers: request validation, rate limiting and URL normalisation."""
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import date, datetime
from functools import wraps
from threading import Lock

from email_validator import EmailNotValidError, validate_email
from flask import current_app, jsonify, request

PHONE_RE = re.compile(r"^\+?[0-9][0-9\-\s()]{6,19}$")
LOCAL_MEDIA_RE = re.compile(r"^https?://(?:localhost|127\.0\.0\.1)(?::\d+)?/", re.IGNORECASE)
REFERENCE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


def slugify(value: str, max_length: int = 150) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return slug[:max_length].strip("-") or "item"


def booking_reference() -> str:
    """Non-sequential so a reference does not reveal how many bookings exist."""
    suffix = "".join(secrets.choice(REFERENCE_ALPHABET) for _ in range(6))
    return f"KY-{datetime.utcnow():%y}-{suffix}"


def clean_media(url):
    """Older rows stored full http://localhost:5000/ URLs, which break outside development."""
    if not url:
        return url
    return LOCAL_MEDIA_RE.sub("", url.strip())


def whatsapp_digits(number) -> str:
    digits = re.sub(r"\D", "", str(number or ""))
    # wa.me needs the country code; ten-digit numbers on this site are Indian mobiles.
    return f"91{digits}" if len(digits) == 10 else digits


class ValidationError(Exception):
    """Raised by the helpers below and rendered as HTTP 400 by the app-level handler."""

    def __init__(self, fields):
        super().__init__("Validation failed")
        self.fields = fields if isinstance(fields, dict) else {"_": str(fields)}


class Validator:
    """Collects every problem in a payload so a form can show them together."""

    def __init__(self, data):
        self.data = data if isinstance(data, dict) else {}
        self.errors = {}

    def has(self, *keys) -> bool:
        return any(key in self.data for key in keys)

    def _raw(self, key):
        return self.data.get(key)

    def text(self, key, label=None, required=False, min_len=0, max_len=None, default=None):
        label = label or key
        raw = self._raw(key)
        if raw is None or raw == "":
            if required:
                self.errors[key] = f"{label} is required."
            return default
        if not isinstance(raw, (str, int, float)) or isinstance(raw, bool):
            self.errors[key] = f"{label} must be text."
            return default
        value = str(raw).strip()
        if not value:
            if required:
                self.errors[key] = f"{label} is required."
            return default
        if len(value) < min_len:
            self.errors[key] = f"{label} must be at least {min_len} characters."
        elif max_len and len(value) > max_len:
            self.errors[key] = f"{label} must be {max_len} characters or fewer."
        return value

    def integer(self, key, label=None, required=False, minimum=None, maximum=None, default=None):
        label = label or key
        raw = self._raw(key)
        if raw is None or raw == "":
            if required:
                self.errors[key] = f"{label} is required."
            return default
        if isinstance(raw, bool):
            self.errors[key] = f"{label} must be a whole number."
            return default
        try:
            value = int(str(raw).strip())
        except (TypeError, ValueError):
            self.errors[key] = f"{label} must be a whole number."
            return default
        if minimum is not None and value < minimum:
            self.errors[key] = f"{label} must be at least {minimum}."
        elif maximum is not None and value > maximum:
            self.errors[key] = f"{label} must be at most {maximum}."
        return value

    def number(self, key, label=None, required=False, minimum=None, maximum=None, default=None):
        label = label or key
        raw = self._raw(key)
        if raw is None or raw == "":
            if required:
                self.errors[key] = f"{label} is required."
            return default
        if isinstance(raw, bool):
            self.errors[key] = f"{label} must be a number."
            return default
        try:
            value = float(str(raw).strip())
        except (TypeError, ValueError):
            self.errors[key] = f"{label} must be a number."
            return default
        if value != value or value in (float("inf"), float("-inf")):
            self.errors[key] = f"{label} must be a number."
            return default
        if minimum is not None and value < minimum:
            self.errors[key] = f"{label} must be at least {minimum:g}."
        elif maximum is not None and value > maximum:
            self.errors[key] = f"{label} must be at most {maximum:g}."
        return value

    def boolean(self, key, default=False):
        raw = self._raw(key)
        if raw is None:
            return default
        if isinstance(raw, str):
            return raw.strip().lower() in ("1", "true", "yes", "on")
        return bool(raw)

    def email(self, key, label="Email", required=True):
        value = self.text(key, label, required=required, max_len=150)
        if not value or key in self.errors:
            return value
        try:
            validate_email(value, check_deliverability=False)
        except EmailNotValidError:
            self.errors[key] = "Please enter a valid email address."
        return value

    def phone(self, key, label="Phone", required=True):
        value = self.text(key, label, required=required, max_len=30)
        if not value or key in self.errors:
            return value
        if not PHONE_RE.match(value) or len(re.sub(r"\D", "", value)) < 7:
            self.errors[key] = "Please enter a valid phone number."
        return value

    def choice(self, key, options, label=None, required=False, default=None):
        label = label or key
        raw = self.text(key, label, required=required, default=default)
        if raw is not None and raw not in options:
            self.errors[key] = f"{label} must be one of: {', '.join(options)}."
        return raw

    def date(self, key, label=None, required=False, default=None) -> date:
        label = label or key
        raw = self.text(key, label, required=required)
        if raw is None:
            return default
        try:
            return datetime.strptime(raw[:10], "%Y-%m-%d").date()
        except ValueError:
            self.errors[key] = f"{label} must be a valid date (YYYY-MM-DD)."
            return default

    def string_list(self, key, label=None, max_items=60, max_len=300):
        """Accepts a JSON array, or text with one item per line, as the admin forms send either."""
        label = label or key
        raw = self._raw(key)
        if raw is None or raw == "":
            return []
        if isinstance(raw, str):
            raw = raw.splitlines()
        if not isinstance(raw, list):
            self.errors[key] = f"{label} must be a list."
            return []
        items = []
        for entry in raw:
            if not isinstance(entry, str):
                self.errors[key] = f"{label} must be a list of text items."
                return []
            entry = entry.strip()
            if not entry:
                continue
            if len(entry) > max_len:
                self.errors[key] = f"Each {label.lower()} item must be {max_len} characters or fewer."
                return []
            items.append(entry)
        if len(items) > max_items:
            self.errors[key] = f"{label} can have at most {max_items} items."
            return []
        return items

    def raise_if_invalid(self):
        if self.errors:
            raise ValidationError(self.errors)


def validate_public_url(value) -> bool:
    """Blocks javascript: and data: links in admin-edited link and image fields."""
    if not value:
        return True
    text = str(value).strip().lower()
    if text.startswith(("http://", "https://", "/", "mailto:", "tel:", "#")):
        return True
    # Relative asset paths such as assets/images/x.jpg
    return ":" not in text.split("/")[0]


class _RateLimiter:
    """
    Sliding-window limiter held in process memory, so it adds no dependency.
    With several server workers each one counts separately, making the effective
    limit up to workers × limit. That is still enough to stop brute forcing and form spam.
    """

    def __init__(self):
        self._hits = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str, limit: int, window: int) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            if len(self._hits) > 20000:
                self._hits = defaultdict(deque, {k: v for k, v in self._hits.items() if v and v[-1] > now - window})
            return True

    def reset(self):
        with self._lock:
            self._hits.clear()


limiter = _RateLimiter()


def rate_limit(limit: int, window: int = 60):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if current_app.config.get("RATE_LIMITS_ENABLED", True):
                key = f"{fn.__name__}:{request.remote_addr}"
                if not limiter.allow(key, limit, window):
                    return jsonify({
                        "status": 0,
                        "error": "Too many attempts. Please wait a minute and try again.",
                        "message": "Too many attempts. Please wait a minute and try again.",
                    }), 429
            return fn(*args, **kwargs)
        return wrapper
    return decorator
