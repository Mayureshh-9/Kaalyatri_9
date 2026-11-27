"""Public read APIs behind the customer-facing website."""
import os
from datetime import date

from flask import Blueprint, abort, jsonify, request
from werkzeug.security import safe_join
from sqlalchemy import func, or_

from config import Config
from models import (
    Destination,
    Faq,
    GalleryImage,
    ItinerarySpot,
    HeroBanner,
    PackageDeparture,
    PlatformFeature,
    Review,
    Testimonial,
    TourCategory,
    TourItinerary,
    TravelDocument,
    TravelRegion,
    db,
)
from site_content import get_all_settings, get_setting
from utils import clean_media

catalog = Blueprint("catalog", __name__)

# Old auto-generated content kept in the database for staff to replace, but not fit to show customers.
PLACEHOLDER_SPOTS = {"Guided Exploration", "Local Cultural Highlights", "Scenic Photo Points"}
FILLER_PREFIX = "Curated sightseeing visit and guided exploration of"

SORTS = {
    "price_asc": Destination.price_inr.asc(),
    "price_desc": Destination.price_inr.desc(),
    "duration_asc": Destination.duration_days.asc(),
    "duration_desc": Destination.duration_days.desc(),
    "name": Destination.name.asc(),
}


def _active_packages():
    return Destination.query.filter(Destination.is_active.is_(True))


def _active_regions():
    return TravelRegion.query.filter(TravelRegion.is_active.is_(True)).order_by(
        TravelRegion.display_order.asc(), TravelRegion.name.asc()
    )


def preview_images(package_ids, per_tour=6):
    """Photos of the places on each tour's itinerary, for the card slideshow. One query for all tours."""
    if not package_ids:
        return {}
    rows = (
        db.session.query(TourItinerary.destination_id, ItinerarySpot.image_url)
        .join(ItinerarySpot, ItinerarySpot.itinerary_id == TourItinerary.id)
        .filter(TourItinerary.destination_id.in_(package_ids), ItinerarySpot.image_url.like("assets/images/spots/%"))
        .order_by(TourItinerary.destination_id, TourItinerary.day_number, ItinerarySpot.display_order, ItinerarySpot.id)
        .all()
    )
    result = {}
    for package_id, url in rows:
        urls = result.setdefault(package_id, [])
        if url not in urls and len(urls) < per_tour:
            urls.append(url)
    return result


def package_cards(packages):
    previews = preview_images([p.id for p in packages])
    return [package_card(p, previews.get(p.id, [])) for p in packages]


def package_card(pkg, previews=None):
    """The fields a listing needs, leaving out long text so list responses stay small."""
    full = pkg.to_dict()
    card = {key: full[key] for key in (
        "id", "slug", "name", "shortDescription", "priceInr", "priceNote", "durationDays", "difficulty",
        "imageUrl", "location", "category", "regionId", "regionName", "regionSlug", "tourType", "availability",
        "isFeatured", "reviewCount", "reviewAverage", "itineraryCount",
    )}
    card["previewImages"] = previews or []
    return card


def category_rows():
    counts = dict(
        db.session.query(func.lower(Destination.category), func.count(Destination.id))
        .filter(Destination.is_active.is_(True))
        .group_by(func.lower(Destination.category))
        .all()
    )
    total = sum(counts.values())
    rows = []
    for category in TourCategory.query.filter_by(is_active=True).order_by(TourCategory.display_order.asc(), TourCategory.id.asc()):
        row = category.to_dict()
        row["count"] = total if category.slug == "all" else counts.get(category.slug.lower(), 0)
        rows.append(row)
    return rows


def public_stats():
    average = db.session.query(func.avg(Review.rating)).filter(Review.is_approved.is_(True)).scalar()
    return {
        "packagesCount": _active_packages().count(),
        "destinationsCount": TravelRegion.query.filter_by(is_active=True).count(),
        "reviewsCount": Review.query.filter_by(is_approved=True).count(),
        "averageRating": round(float(average), 1) if average else None,
    }


def apply_package_filters(query, args):
    search = (args.get("search") or args.get("q") or "").strip()
    if search:
        query = query.outerjoin(TravelRegion, Destination.region_id == TravelRegion.id).filter(or_(
            Destination.name.icontains(search, autoescape=True),
            Destination.location.icontains(search, autoescape=True),
            Destination.short_description.icontains(search, autoescape=True),
            Destination.category.icontains(search, autoescape=True),
            TravelRegion.name.icontains(search, autoescape=True),
        ))
    if args.get("featured") in ("1", "true", "yes"):
        query = query.filter(Destination.is_featured.is_(True))
    category = args.get("category")
    if category and category != "all":
        query = query.filter(func.lower(Destination.category) == category.lower())
    if args.get("type") in ("domestic", "international"):
        query = query.filter(Destination.tour_type == args["type"])
    if args.get("region"):
        query = query.filter(Destination.region.has(TravelRegion.slug == args["region"]))
    if args.get("difficulty"):
        query = query.filter(Destination.difficulty == args["difficulty"])
    for param, column, compare in (
        ("minPrice", Destination.price_inr, "ge"),
        ("maxPrice", Destination.price_inr, "le"),
        ("minDays", Destination.duration_days, "ge"),
        ("maxDays", Destination.duration_days, "le"),
    ):
        value = args.get(param, type=int)
        if value is not None:
            query = query.filter(column >= value if compare == "ge" else column <= value)
    sort = SORTS.get(args.get("sort"))
    if sort is not None:
        return query.order_by(sort, Destination.id.asc())
    return query.order_by(Destination.is_featured.desc(), Destination.id.asc())


def media_available(url):
    """False when a stored path points at a local file that does not exist, so no broken image is shown."""
    if not url or not url.startswith("assets/"):
        return bool(url)
    relative = url[len("assets/"):]
    return any(
        (candidate := safe_join(root, relative)) and os.path.isfile(candidate)
        for root in Config.ASSET_ROOTS
    )


def public_day(day):
    """Prepares an itinerary day for customers: no placeholders, no filler text, no broken images."""
    if not media_available(day["imageUrl"]):
        day["imageUrl"] = day["image_url"] = None
    spots = []
    for spot in day["spots"]:
        if spot["name"] in PLACEHOLDER_SPOTS:
            continue
        if spot["description"].startswith(FILLER_PREFIX):
            spot["description"] = ""
        if not media_available(spot["imageUrl"]):
            spot["imageUrl"] = spot["image_url"] = ""
        spots.append(spot)
    day["spots"] = spots
    day["spotNames"] = day["spot_names"] = [spot["name"] for spot in spots]
    day["spotsCount"] = len(spots)
    return day


def tour_gallery(pkg, days):
    """Curated images first, then the photos of the places on the itinerary, without repeats."""
    gallery, seen = [], {clean_media(pkg.image_url)}

    def add(url, caption, credit=None, source=None):
        url = clean_media(url)
        if url and url not in seen and media_available(url):
            seen.add(url)
            gallery.append({"url": url, "caption": caption, "credit": credit, "sourceUrl": source})

    for image in pkg.images:
        add(image.url, image.caption)
    for day in days:
        for spot in day["spots"]:
            add(spot["imageUrl"], spot["name"], spot["imageCredit"], spot["imageSourceUrl"])
    for day in days:
        add(day["imageUrl"], day["title"])
    return gallery[:12]


def find_package(identifier):
    if str(identifier).isdigit():
        return _active_packages().filter(Destination.id == int(identifier)).first()
    return _active_packages().filter(Destination.slug == identifier).first()


@catalog.get("/api/site")
def site_bootstrap():
    """Everything the shared page shell needs (header, footer, menus) in one request."""
    regions = [
        {"slug": r.slug, "name": r.name, "tourType": r.tour_type, "packageCount": r.package_count or 0}
        for r in _active_regions()
    ]
    return jsonify({
        "settings": get_all_settings(),
        "regions": regions,
        "categories": category_rows(),
        # The browser only needs to know whether to show "Pay now"; the key itself comes with each order.
        "payments": {"enabled": Config.PAYMENTS_ENABLED},
    })


@catalog.get("/api/home")
def home():
    """Everything the home page shows, replacing eight separate calls."""
    featured_packages = _active_packages().filter(Destination.is_featured.is_(True)).order_by(Destination.id.asc()).all()
    all_packages = _active_packages().order_by(Destination.is_featured.desc(), Destination.id.asc()).all()
    regions = _active_regions().all()
    featured_regions = [r for r in regions if r.is_featured] or regions
    return jsonify({
        "banners": [b.to_dict() for b in HeroBanner.query.filter_by(is_active=True).order_by(HeroBanner.display_order.asc(), HeroBanner.id.asc())],
        "featuredRegions": [r.to_dict() for r in featured_regions],
        "featuredPackages": package_cards(featured_packages),
        "domesticPackages": package_cards([p for p in all_packages if p.tour_type == "domestic"][:12]),
        "internationalPackages": package_cards([p for p in all_packages if p.tour_type == "international"][:12]),
        "categories": category_rows(),
        "features": [f.to_dict() for f in PlatformFeature.query.filter_by(is_active=True).order_by(PlatformFeature.display_order.asc(), PlatformFeature.id.asc())],
        "testimonials": [t.to_dict() for t in Testimonial.query.filter_by(is_active=True).order_by(Testimonial.display_order.asc(), Testimonial.id.asc())],
        "gallery": [g.to_dict() for g in GalleryImage.query.filter_by(is_active=True).order_by(GalleryImage.display_order.asc(), GalleryImage.id.asc())],
        "faqs": [f.to_dict() for f in Faq.query.filter_by(is_active=True).order_by(Faq.display_order.asc(), Faq.id.asc())],
        "stats": public_stats(),
        "content": get_setting("homepage"),
    })


@catalog.get("/api/search")
def search():
    """Suggestions for the search boxes."""
    term = (request.args.get("q") or "").strip()
    if len(term) < 2:
        return jsonify({"regions": [], "packages": []})
    regions = _active_regions().filter(TravelRegion.name.icontains(term, autoescape=True)).limit(5).all()
    packages = apply_package_filters(_active_packages(), request.args).limit(8).all()
    return jsonify({
        "regions": [{"slug": r.slug, "name": r.name, "packageCount": r.package_count or 0} for r in regions],
        "packages": package_cards(packages),
    })


@catalog.get("/api/regions")
def list_regions():
    query = _active_regions()
    if request.args.get("type") in ("domestic", "international"):
        query = query.filter(TravelRegion.tour_type == request.args["type"])
    if request.args.get("featured") in ("1", "true", "yes"):
        query = query.filter(TravelRegion.is_featured.is_(True))
    return jsonify([r.to_dict() for r in query])


@catalog.get("/api/regions/<slug>")
def region_detail(slug):
    region = TravelRegion.query.filter_by(slug=slug, is_active=True).first()
    if not region:
        abort(404, description="Destination not found")
    packages = _active_packages().filter(Destination.region_id == region.id).order_by(
        Destination.is_featured.desc(), Destination.price_inr.asc()
    )
    return jsonify({**region.to_dict(), "packages": package_cards(packages.all())})


@catalog.get("/api/tours")
def list_tours():
    packages = apply_package_filters(_active_packages(), request.args).all()
    return jsonify(package_cards(packages))


@catalog.get("/api/tours/<identifier>")
def tour_detail(identifier):
    pkg = find_package(identifier)
    if not pkg:
        abort(404, description="Tour not found")

    itineraries = TourItinerary.query.filter_by(destination_id=pkg.id).order_by(TourItinerary.day_number.asc()).all()
    departures = (
        PackageDeparture.query.filter(
            PackageDeparture.destination_id == pkg.id,
            PackageDeparture.start_date > date.today(),
        ).order_by(PackageDeparture.start_date.asc()).all()
    )
    documents = TravelDocument.query.filter_by(destination_id=pkg.id, is_active=True).order_by(TravelDocument.id.desc()).all()
    reviews = (
        Review.query.filter_by(destination_id=pkg.id, is_approved=True)
        .order_by(Review.created_date.desc()).limit(20).all()
    )
    related = _active_packages().filter(Destination.id != pkg.id)
    if pkg.region_id:
        related = related.order_by((Destination.region_id == pkg.region_id).desc(), Destination.is_featured.desc(), Destination.id.asc())
    else:
        related = related.order_by(Destination.is_featured.desc(), Destination.id.asc())

    days = [public_day(day.to_dict()) for day in itineraries]

    return jsonify({
        **pkg.to_dict(),
        "itineraries": days,
        "gallery": tour_gallery(pkg, days),
        "departures": [d.to_dict() for d in departures if d.status == "open"],
        "documents": [
            {"id": d.id, "title": d.title, "documentType": d.document_type, "fileUrl": clean_media(d.file_url), "fileSizeKb": d.file_size_kb}
            for d in documents
        ],
        "reviews": [r.to_dict() for r in reviews],
        "related": package_cards(related.limit(3).all()),
    })


@catalog.get("/api/policies/<slug>")
def policy_page(slug):
    for page in get_setting("policies").get("pages") or []:
        if page.get("slug") == slug:
            return jsonify(page)
    abort(404, description="Page not found")
