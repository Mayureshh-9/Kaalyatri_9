"""Optional Cloudflare R2 storage for admin uploads.

Hosts such as Render's free plan wipe the local disk on every restart or deploy. When R2 is
configured, each upload is also written to an R2 bucket under the same path, for example
"images/gallery/photo.jpg". The local upload folder then works as a cache: a file that is
missing locally is downloaded from R2 the first time it is requested, and served from disk after.

Without R2 settings every function here is a no-op, so local development is unchanged.
"""
import logging
import os
import threading
import time

from config import Config

log = logging.getLogger(__name__)

# Only these prefixes are ever looked up in R2, so requests for other missing files cost nothing.
UPLOAD_PREFIXES = ("images/", "documents/")
# Remembers recent misses so repeated requests for a missing file do not hit R2 each time.
_MISS_TTL_SECONDS = 600
_MISS_LIMIT = 2000

_client = None
_client_lock = threading.Lock()
_misses = {}
_misses_lock = threading.Lock()


def enabled() -> bool:
    return Config.R2_ENABLED


def _s3():
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                import boto3
                from botocore.config import Config as BotoConfig

                _client = boto3.client(
                    "s3",
                    endpoint_url=f"https://{Config.R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
                    aws_access_key_id=Config.R2_ACCESS_KEY_ID,
                    aws_secret_access_key=Config.R2_SECRET_ACCESS_KEY,
                    region_name="auto",
                    config=BotoConfig(retries={"max_attempts": 3, "mode": "standard"}, connect_timeout=5, read_timeout=30),
                )
    return _client


def _is_upload_key(key: str) -> bool:
    return key.startswith(UPLOAD_PREFIXES) and ".." not in key.split("/")


def _recently_missed(key: str) -> bool:
    with _misses_lock:
        seen = _misses.get(key)
        if seen and time.monotonic() - seen < _MISS_TTL_SECONDS:
            return True
        _misses.pop(key, None)
        return False


def _remember_miss(key: str) -> None:
    with _misses_lock:
        if len(_misses) >= _MISS_LIMIT:
            _misses.clear()
        _misses[key] = time.monotonic()


def _forget_miss(key: str) -> None:
    with _misses_lock:
        _misses.pop(key, None)


def _is_not_found(error) -> bool:
    code = str(getattr(error, "response", {}).get("Error", {}).get("Code", ""))
    return code in ("404", "NoSuchKey", "NotFound")


def upload(local_path: str, key: str, content_type: str = "") -> None:
    """Copies a saved upload to R2. Raises on failure so the caller can report it."""
    extra = {"ContentType": content_type} if content_type else {}
    _s3().upload_file(local_path, Config.R2_BUCKET, key, ExtraArgs=extra)
    _forget_miss(key)


def exists(key: str) -> bool:
    if not enabled() or not _is_upload_key(key):
        return False
    from botocore.exceptions import ClientError

    try:
        _s3().head_object(Bucket=Config.R2_BUCKET, Key=key)
        return True
    except ClientError as error:
        if _is_not_found(error):
            return False
        raise


def fetch(key: str, local_path: str) -> bool:
    """Downloads an upload from R2 into the local cache. Returns False if it does not exist."""
    if not enabled() or not _is_upload_key(key) or _recently_missed(key):
        return False
    from botocore.exceptions import BotoCoreError, ClientError

    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    temporary = f"{local_path}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        _s3().download_file(Config.R2_BUCKET, key, temporary)
        os.replace(temporary, local_path)
        return True
    except ClientError as error:
        if _is_not_found(error):
            _remember_miss(key)
        else:
            log.exception("Could not fetch %s from R2", key)
        return False
    except BotoCoreError:
        log.exception("Could not fetch %s from R2", key)
        return False
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
