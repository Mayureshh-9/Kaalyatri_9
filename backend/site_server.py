"""Static media, resized images, sitemap, robots.txt and serving the built Angular site."""
import hashlib
import html
import json
import os
import re
import threading

from flask import Blueprint, Response, abort, current_app, jsonify, request, send_file, send_from_directory
from PIL import Image, ImageOps
from werkzeug.security import safe_join

import storage
from catalog import find_package
from config import Config
from models import Destination, TravelRegion
from site_content import get_setting
from utils import clean_media

site_server = Blueprint("site_server", __name__)

ALLOWED_WIDTHS = (160, 320, 480, 640, 800, 1200, 1600, 1920)
# First path segments the Angular router handles. Must match app-routing.module.ts.
SPA_PAGES = {"destinations", "tours", "book", "about", "contact", "policies", "admin"}
RESIZABLE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")
ONE_WEEK = 604800


def _locate_asset(path):
    """Uploads take priority, then the images that ship with the frontend."""
    for root in Config.ASSET_ROOTS:
        candidate = safe_join(root, path)
        if candidate and os.path.isfile(candidate):
            return root, candidate
    # On hosts with a temporary disk, uploads live in R2. Fetch once, then serve from disk.
    if storage.enabled():
        target = safe_join(Config.UPLOAD_ROOT, path)
        if target and storage.fetch(path, target):
            return Config.UPLOAD_ROOT, target
    return None, None


@site_server.route("/assets/<path:filename>")
@site_server.route("/api/assets/<path:filename>")
def serve_asset(filename):
    root, _ = _locate_asset(filename)
    if not root:
        abort(404)
    response = send_from_directory(root, filename, max_age=ONE_WEEK)
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


_RESIZE_LOCK = threading.Lock()
EXIF_ORIENTATION = 0x0112


def _round_up(width):
    """Rounds up to a fixed set of widths, which stops anyone forcing endless resizes."""
    return next((allowed for allowed in ALLOWED_WIDTHS if allowed >= width), ALLOWED_WIDTHS[-1])


def _display_width(source):
    """Width of the image as shown, reading only the file header."""
    with Image.open(source) as image:
        sideways = image.getexif().get(EXIF_ORIENTATION) in (5, 6, 7, 8)
        return image.height if sideways else image.width


def effective_width(source, requested):
    """The cached width to serve. Images are never enlarged, so a request wider than the
    original shares one copy instead of storing identical files at every larger width."""
    return min(_round_up(requested), _round_up(_display_width(source)))


def cache_path(filename, source, width):
    """Where the resized copy of an asset lives. Changes whenever the source file changes."""
    stat = os.stat(source)
    key = hashlib.sha256(f"{filename}:{stat.st_mtime_ns}:{stat.st_size}:{width}".encode()).hexdigest()
    return os.path.join(Config.MEDIA_CACHE_ROOT, key[:2], f"{key}.webp")


def write_resized(source, cached, width):
    os.makedirs(os.path.dirname(cached), exist_ok=True)
    with Image.open(source) as image:
        # JPEGs can be decoded at 1/2, 1/4 or 1/8 size directly, which cuts memory several times over.
        # Only the width matters; photos stored sideways have their width in the height.
        sideways = image.getexif().get(EXIF_ORIENTATION) in (5, 6, 7, 8)
        image.draft("RGB", (1, width) if sideways else (width, 1))
        image = ImageOps.exif_transpose(image)
        if image.width > width:
            image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGB")
        temporary = f"{cached}.{os.getpid()}.{threading.get_ident()}.tmp"
        image.save(temporary, "WEBP", quality=78, method=4)
        os.replace(temporary, cached)


@site_server.get("/media/assets/<path:filename>")
def serve_resized(filename):
    """Serves a cached WebP version of a local image at a limited set of widths."""
    _, source = _locate_asset(filename)
    if not source or not filename.lower().endswith(RESIZABLE_SUFFIXES):
        abort(404)
    requested = request.args.get("w", type=int) or ALLOWED_WIDTHS[-1]
    try:
        width = effective_width(source, requested)
    except OSError:
        current_app.logger.exception("Could not read %s", filename)
        return send_file(source, max_age=ONE_WEEK)

    cached = cache_path(filename, source, width)
    if not os.path.exists(cached):
        # One resize at a time: a large photo needs tens of MB while it is decoded, and a page asks for
        # many at once. Small hosts (512 MB on Render) restart when several run together.
        with _RESIZE_LOCK:
            if not os.path.exists(cached):  # Another request may have made it while this one waited.
                try:
                    write_resized(source, cached, width)
                except OSError:
                    current_app.logger.exception("Could not resize %s", filename)
                    return send_file(source, max_age=ONE_WEEK)

    response = send_file(cached, mimetype="image/webp", max_age=31536000, conditional=True)
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


def _site_url():
    return Config.SITE_URL or request.host_url.rstrip("/")


def _absolute_media(url):
    url = clean_media(url)
    if not url:
        return ""
    return url if url.startswith("http") else f"{_site_url()}/{url.lstrip('/')}"


@site_server.get("/robots.txt")
def robots():
    body = f"User-agent: *\nDisallow: /admin\nDisallow: /api/\nSitemap: {_site_url()}/sitemap.xml\n"
    return Response(body, mimetype="text/plain")


@site_server.get("/sitemap.xml")
def sitemap():
    base = _site_url()
    paths = ["/", "/destinations", "/tours", "/about", "/contact"]
    paths += [f"/policies/{page['slug']}" for page in get_setting("policies").get("pages") or [] if page.get("slug")]
    paths += [f"/destinations/{r.slug}" for r in TravelRegion.query.filter_by(is_active=True).order_by(TravelRegion.id)]
    paths += [f"/tours/{p.slug}" for p in Destination.query.filter_by(is_active=True).order_by(Destination.id)]
    entries = "".join(f"<url><loc>{html.escape(base + path)}</loc></url>" for path in paths)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'
    return Response(xml, mimetype="application/xml")


def _page_meta(path):
    """Title and description for a URL, so link previews work for crawlers that do not run JavaScript."""
    seo = get_setting("seo")
    meta = {
        "title": seo.get("defaultTitle"),
        "description": seo.get("defaultDescription"),
        "image": seo.get("ogImage"),
        "type": "website",
        "json_ld": None,
    }
    site_name = seo.get("siteName") or Config.COMPANY_NAME

    tour = re.fullmatch(r"/tours/([^/]+)", path)
    region = re.fullmatch(r"/destinations/([^/]+)", path)
    if tour:
        pkg = find_package(tour.group(1))
        if pkg:
            meta.update(
                title=pkg.meta_title or f"{pkg.name} | {site_name}",
                description=pkg.meta_description or pkg.short_description,
                image=pkg.image_url or meta["image"],
            )
            meta["json_ld"] = {
                "@context": "https://schema.org",
                "@type": "TouristTrip",
                "name": pkg.name,
                "description": pkg.short_description,
                "url": f"{_site_url()}/tours/{pkg.slug}",
                "image": _absolute_media(pkg.image_url),
                "offers": {
                    "@type": "Offer",
                    "price": float(pkg.price_inr),
                    "priceCurrency": "INR",
                    "url": f"{_site_url()}/tours/{pkg.slug}",
                },
            }
    elif region:
        place = TravelRegion.query.filter_by(slug=region.group(1), is_active=True).first()
        if place:
            meta.update(
                title=place.meta_title or f"{place.name} Tour Packages | {site_name}",
                description=place.meta_description or place.tagline or place.description or meta["description"],
                image=place.image_url or meta["image"],
            )
    else:
        titles = {"/destinations": "Destinations", "/tours": "Tour Packages", "/about": "About Us", "/contact": "Contact Us"}
        if path in titles:
            meta["title"] = f"{titles[path]} | {site_name}"
    return meta


def _render_index(path):
    with open(os.path.join(Config.FRONTEND_DIST, "index.html"), encoding="utf-8") as handle:
        document = handle.read()
    meta = _page_meta(path)
    title = html.escape(meta["title"] or Config.COMPANY_NAME)
    description = html.escape((meta["description"] or "")[:300], quote=True)
    image = html.escape(_absolute_media(meta["image"]), quote=True)
    canonical = html.escape(f"{_site_url()}{path if path != '/' else ''}", quote=True)
    tags = (
        f'<meta name="description" content="{description}">'
        f'<link rel="canonical" href="{canonical}">'
        f'<meta property="og:title" content="{title}">'
        f'<meta property="og:description" content="{description}">'
        f'<meta property="og:type" content="{meta["type"]}">'
        f'<meta property="og:url" content="{canonical}">'
        f'<meta property="og:image" content="{image}">'
        '<meta name="twitter:card" content="summary_large_image">'
    )
    if meta["json_ld"]:
        # "<" is escaped so database text can never close the script tag.
        payload = json.dumps(meta["json_ld"]).replace("<", "\\u003c")
        tags += f'<script type="application/ld+json">{payload}</script>'
    document = re.sub(r"<title>.*?</title>", lambda _m: f"<title>{title}</title>", document, count=1, flags=re.S)
    document = re.sub(r'<meta name="description"[^>]*>', "", document, count=1)
    return document.replace("</head>", f"{tags}</head>", 1)


@site_server.route("/", defaults={"path": ""})
@site_server.route("/<path:path>")
def spa(path):
    """Serves the built Angular app when it exists, so one process can run the whole site."""
    if path.startswith("api/"):
        abort(404)
    dist = Config.FRONTEND_DIST
    if not os.path.isfile(os.path.join(dist, "index.html")):
        if path:
            abort(404)
        return jsonify({"service": Config.COMPANY_NAME, "status": "online", "healthCheck": "/api/health"})
    if path:
        candidate = safe_join(dist, path)
        if candidate and os.path.isfile(candidate):
            # Build output has hashed names, so it can be cached for a long time.
            hashed = re.search(r"-[A-Z0-9]{8}\.(js|css)$", path) is not None
            return send_from_directory(dist, path, max_age=31536000 if hashed else 3600)
    # Unknown addresses get a real 404 status, so search engines do not index them. The page still renders.
    known = not path or path.split("/", 1)[0] in SPA_PAGES
    response = Response(
        _render_index(f"/{path}".rstrip("/") or "/"),
        status=200 if known else 404,
        mimetype="text/html",
    )
    response.headers["Cache-Control"] = "no-cache"
    return response
