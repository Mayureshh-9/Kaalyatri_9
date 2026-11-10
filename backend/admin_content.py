"""Admin APIs for content added with the travel platform: regions, dates, galleries, moderation and enquiries."""
from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from models import (
    AVAILABILITY_STATES,
    BOOKING_STATUSES,
    ENQUIRY_STATUSES,
    TOUR_TYPES,
    Booking,
    ContactMessage,
    Destination,
    Faq,
    NewsletterSubscriber,
    PackageDeparture,
    PackageImage,
    PlatformFeature,
    Review,
    Testimonial,
    TravelRegion,
    db,
)
from utils import ValidationError, Validator, slugify, validate_public_url

admin_content = Blueprint("admin_content", __name__, url_prefix="/api/admin")


def _payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError({"_": "Request body must be a JSON object."})
    return data


def _check_url(validator, key, value):
    if value and not validate_public_url(value):
        validator.errors[key] = "Enter a valid link or image path."
    return value


def _apply(instance, values, partial_keys):
    """On updates, only touch fields the client sent, so partial updates never blank out other fields."""
    for attr, (keys, value) in values.items():
        if instance.id is None or any(key in partial_keys for key in keys):
            setattr(instance, attr, value)


def _parse_region(data, _instance):
    v = Validator(data)
    values = {
        "name": (("name",), v.text("name", "Name", required=True, max_len=150)),
        "tour_type": (("tourType",), v.choice("tourType", TOUR_TYPES, "Tour type", default="domestic")),
        "country": (("country",), v.text("country", "Country", max_len=100, default="India")),
        "tagline": (("tagline",), v.text("tagline", "Tagline", max_len=255)),
        "description": (("description",), v.text("description", "Description", max_len=10000)),
        "image_url": (("imageUrl",), _check_url(v, "imageUrl", v.text("imageUrl", "Image", max_len=500))),
        "best_time": (("bestTime",), v.text("bestTime", "Best time to visit", max_len=150)),
        "ideal_duration": (("idealDuration",), v.text("idealDuration", "Ideal duration", max_len=100)),
        "highlights": (("highlights",), v.string_list("highlights", "Highlights")),
        "travel_info": (("travelInfo",), v.text("travelInfo", "Travel information", max_len=10000)),
        "is_featured": (("isFeatured",), v.boolean("isFeatured")),
        "is_active": (("isActive",), v.boolean("isActive", True)),
        "display_order": (("displayOrder",), v.integer("displayOrder", "Display order", minimum=0, default=0)),
        "meta_title": (("metaTitle",), v.text("metaTitle", "SEO title", max_len=200)),
        "meta_description": (("metaDescription",), v.text("metaDescription", "SEO description", max_len=320)),
    }
    slug = v.text("slug", "URL slug", max_len=150)
    v.raise_if_invalid()
    if slug:
        values["slug"] = (("slug",), slugify(slug))
    return values


def _parse_departure(data, instance):
    v = Validator(data)
    destination_id = v.integer("destinationId", "Tour", required=instance.id is None, minimum=1)
    start = v.date("startDate", "Start date", required=instance.id is None)
    end = v.date("endDate", "End date")
    effective_start = start or instance.start_date
    if end and effective_start and end < effective_start:
        v.errors["endDate"] = "End date cannot be before the start date."
    values = {
        "destination_id": (("destinationId",), destination_id),
        "start_date": (("startDate",), start),
        "end_date": (("endDate",), end),
        "price_inr": (("priceInr",), v.number("priceInr", "Price", minimum=0)),
        "seats_total": (("seatsTotal",), v.integer("seatsTotal", "Seats", minimum=1, maximum=1000)),
        "status": (("status",), v.choice("status", ("open", "closed"), "Status", default="open")),
        "notes": (("notes",), v.text("notes", "Notes", max_len=255)),
    }
    if destination_id and not db.session.get(Destination, destination_id):
        v.errors["destinationId"] = "That tour does not exist."
    v.raise_if_invalid()
    return values


def _parse_package_image(data, instance):
    v = Validator(data)
    destination_id = v.integer("destinationId", "Tour", required=instance.id is None, minimum=1)
    values = {
        "destination_id": (("destinationId",), destination_id),
        "url": (("url",), _check_url(v, "url", v.text("url", "Image", required=instance.id is None, max_len=500))),
        "caption": (("caption",), v.text("caption", "Caption", max_len=200)),
        "display_order": (("displayOrder",), v.integer("displayOrder", "Display order", minimum=0, default=0)),
    }
    if destination_id and not db.session.get(Destination, destination_id):
        v.errors["destinationId"] = "That tour does not exist."
    v.raise_if_invalid()
    return values


def _parse_testimonial(data, instance):
    v = Validator(data)
    values = {
        "name": (("name",), v.text("name", "Name", required=True, max_len=120)),
        "city": (("city",), v.text("city", "City", required=True, max_len=100)),
        "quote": (("quote",), v.text("quote", "Quote", required=True, max_len=2000)),
        "rating": (("rating",), v.integer("rating", "Rating", minimum=1, maximum=5, default=5)),
        "tour_name": (("tourName",), v.text("tourName", "Tour", max_len=150)),
        "avatar_url": (("avatarUrl",), _check_url(v, "avatarUrl", v.text("avatarUrl", "Photo", max_len=500))),
        "display_order": (("displayOrder",), v.integer("displayOrder", "Display order", minimum=0, default=0)),
        "is_active": (("isActive",), v.boolean("isActive", True)),
    }
    v.raise_if_invalid()
    return values


def _parse_feature(data, instance):
    v = Validator(data)
    values = {
        "title": (("title",), v.text("title", "Title", required=True, max_len=120)),
        "description": (("text", "description"), v.text("text", "Description", required=True, max_len=1000)),
        "icon_type": (("iconType",), v.text("iconType", "Icon", max_len=50, default="shield")),
        "display_order": (("displayOrder",), v.integer("displayOrder", "Display order", minimum=0, default=0)),
        "is_active": (("isActive",), v.boolean("isActive", True)),
    }
    v.raise_if_invalid()
    return values


def _parse_faq(data, instance):
    v = Validator(data)
    values = {
        "question": (("q",), v.text("q", "Question", required=True, max_len=255)),
        "answer": (("a",), v.text("a", "Answer", required=True, max_len=5000)),
        "category": (("category",), v.text("category", "Category", max_len=50, default="general")),
        "display_order": (("displayOrder",), v.integer("displayOrder", "Display order", minimum=0, default=0)),
        "is_active": (("isActive",), v.boolean("isActive", True)),
    }
    v.raise_if_invalid()
    return values


def _parse_review(data, _instance):
    v = Validator(data)
    values = {
        "user_name": (("user_name",), v.text("user_name", "Name", max_len=100)),
        "rating": (("rating",), v.integer("rating", "Rating", minimum=1, maximum=5)),
        "comment": (("comment",), v.text("comment", "Comment", max_len=5000)),
        "is_approved": (("isApproved",), v.boolean("isApproved")),
    }
    v.raise_if_invalid()
    return values


def _filter_value(column, raw, label):
    """Query strings are always text, but the database compares by column type."""
    kind = column.type.python_type
    if kind is bool:
        return raw.strip().lower() in ("1", "true", "yes")
    if kind is int:
        try:
            return int(raw)
        except ValueError:
            raise ValidationError({label: f"{label} must be a whole number."})
    return raw


def _register_crud(name, model, parser, order_by, label, filters=None, search_columns=(), creatable=True):
    """Standard list, create, update and delete routes for a model."""

    def list_items():
        query = model.query
        for param, column in (filters or {}).items():
            value = request.args.get(param)
            if value not in (None, "", "all"):
                query = query.filter(column == _filter_value(column, value, param))
        term = (request.args.get("search") or "").strip()
        if term and search_columns:
            query = query.filter(or_(*[column.icontains(term, autoescape=True) for column in search_columns]))
        return jsonify({"status": 1, "data": [item.to_dict() for item in query.order_by(*order_by).all()]})

    def create_item():
        instance = model()
        values = parser(_payload(), instance)
        _apply(instance, values, ())
        db.session.add(instance)
        db.session.commit()
        return jsonify({"status": 1, "message": f"{label} created", "data": instance.to_dict()}), 201

    def update_item(item_id):
        instance = db.get_or_404(model, item_id)
        data = _payload()
        values = parser({**instance.to_dict(), **data}, instance)
        _apply(instance, values, set(data))
        db.session.commit()
        return jsonify({"status": 1, "message": f"{label} updated", "data": instance.to_dict()})

    def delete_item(item_id):
        instance = db.get_or_404(model, item_id)
        db.session.delete(instance)
        db.session.commit()
        return jsonify({"status": 1, "message": f"{label} deleted"})

    endpoint = name.replace("-", "_")
    admin_content.add_url_rule(f"/{name}", f"{endpoint}_list", list_items, methods=["GET"])
    if creatable:
        admin_content.add_url_rule(f"/{name}", f"{endpoint}_create", create_item, methods=["POST"])
    admin_content.add_url_rule(f"/{name}/<int:item_id>", f"{endpoint}_update", update_item, methods=["PUT"])
    admin_content.add_url_rule(f"/{name}/<int:item_id>", f"{endpoint}_delete", delete_item, methods=["DELETE"])


_register_crud(
    "regions", TravelRegion, _parse_region, (TravelRegion.display_order.asc(), TravelRegion.name.asc()), "Destination",
    filters={"tourType": TravelRegion.tour_type}, search_columns=(TravelRegion.name, TravelRegion.country),
)
_register_crud(
    "departures", PackageDeparture, _parse_departure, (PackageDeparture.start_date.desc(),), "Departure",
    filters={"destinationId": PackageDeparture.destination_id, "status": PackageDeparture.status},
)
_register_crud(
    "package-images", PackageImage, _parse_package_image, (PackageImage.destination_id.asc(), PackageImage.display_order.asc()), "Photo",
    filters={"destinationId": PackageImage.destination_id},
)
_register_crud(
    "testimonials", Testimonial, _parse_testimonial, (Testimonial.display_order.asc(), Testimonial.id.asc()), "Testimonial",
    search_columns=(Testimonial.name, Testimonial.city, Testimonial.quote),
)
_register_crud(
    "features", PlatformFeature, _parse_feature, (PlatformFeature.display_order.asc(), PlatformFeature.id.asc()), "Feature",
)
_register_crud(
    "faqs", Faq, _parse_faq, (Faq.display_order.asc(), Faq.id.asc()), "FAQ",
    search_columns=(Faq.question, Faq.answer),
)
_register_crud(
    "reviews", Review, _parse_review, (Review.is_approved.asc(), Review.created_date.desc()), "Review",
    filters={"destinationId": Review.destination_id, "isApproved": Review.is_approved},
    search_columns=(Review.user_name, Review.comment), creatable=False,
)


# ---------- Enquiries ----------
@admin_content.get("/enquiries")
def list_enquiries():
    query = ContactMessage.query
    status = request.args.get("status")
    if status and status != "all":
        query = query.filter(ContactMessage.status == status)
    term = (request.args.get("search") or "").strip()
    if term:
        query = query.filter(or_(*[
            column.icontains(term, autoescape=True)
            for column in (ContactMessage.name, ContactMessage.email, ContactMessage.phone, ContactMessage.subject, ContactMessage.message)
        ]))
    items = query.order_by(ContactMessage.created_at.desc()).limit(500).all()
    return jsonify({"status": 1, "data": [item.to_dict() for item in items]})


@admin_content.put("/enquiries/<int:item_id>")
def update_enquiry(item_id):
    enquiry = db.get_or_404(ContactMessage, item_id)
    data = _payload()
    v = Validator(data)
    status = v.choice("status", ENQUIRY_STATUSES, "Status")
    notes = v.text("adminNotes", "Notes", max_len=5000)
    v.raise_if_invalid()
    if "status" in data:
        enquiry.status = status
    if "adminNotes" in data:
        enquiry.admin_notes = notes
    enquiry.is_read = True
    db.session.commit()
    return jsonify({"status": 1, "message": "Enquiry updated", "data": enquiry.to_dict()})


@admin_content.delete("/enquiries/<int:item_id>")
def delete_enquiry(item_id):
    db.session.delete(db.get_or_404(ContactMessage, item_id))
    db.session.commit()
    return jsonify({"status": 1, "message": "Enquiry deleted"})


# ---------- Booking requests ----------
@admin_content.put("/bookings/<int:item_id>")
def update_booking(item_id):
    """Updates status and internal notes. Confirming checks seats, so a departure cannot be oversold by accident."""
    booking = db.get_or_404(Booking, item_id)
    data = _payload()
    v = Validator(data)
    status = v.choice("status", BOOKING_STATUSES, "Status")
    notes = v.text("adminNotes", "Notes", max_len=5000)
    v.raise_if_invalid()

    if status == "confirmed" and booking.status not in ("confirmed", "completed") and booking.departure:
        seats_left = booking.departure.seats_left
        if seats_left is not None and booking.travelers > seats_left and not data.get("allowOverbooking"):
            return jsonify({
                "status": 0,
                "message": f"Only {seats_left} seat(s) are left on this departure, but this request is for {booking.travelers}.",
            }), 409

    if "status" in data:
        booking.status = status
    if "adminNotes" in data:
        booking.admin_notes = notes
    db.session.commit()
    return jsonify({"status": 1, "message": f"Booking {booking.reference} updated", "data": booking.to_dict()})


# ---------- Newsletter ----------
@admin_content.get("/subscribers")
def list_subscribers():
    items = NewsletterSubscriber.query.order_by(NewsletterSubscriber.created_at.desc()).all()
    return jsonify({"status": 1, "data": [item.to_dict() for item in items]})


@admin_content.delete("/subscribers/<int:item_id>")
def delete_subscriber(item_id):
    db.session.delete(db.get_or_404(NewsletterSubscriber, item_id))
    db.session.commit()
    return jsonify({"status": 1, "message": "Subscriber removed"})


# ---------- Shared field rules for tour packages, used by the routes in app.py ----------
def parse_package_fields(data, creating):
    v = Validator(data)
    name = v.text("name", "Tour name", required=creating, max_len=150)
    short = v.text("shortDescription", "Short description", max_len=255)
    description = v.text("description", "Description", max_len=20000)
    fields = {
        "name": name,
        "era": v.text("era", "Era", max_len=100, default="") or "",
        "year_label": v.text("yearLabel", "Label", max_len=50, default="") or "",
        "short_description": short or (name if creating else None),
        "description": description or (name if creating else None),
        "price_inr": v.number("priceInr", "Price", required=creating, minimum=0, maximum=100000000),
        "duration_days": v.integer("durationDays", "Duration", required=creating, minimum=1, maximum=365),
        "difficulty": v.text("difficulty", "Difficulty", max_len=50, default="Moderate"),
        "image_emoji": v.text("imageEmoji", "Icon", max_len=20, default=""),
        "image_url": _check_url(v, "imageUrl", v.text("imageUrl", "Image", max_len=500)),
        "location": v.text("location", "Location", max_len=100, default="India"),
        "category": v.text("category", "Category", max_len=50, default="heritage"),
        "rating": v.number("rating", "Rating", minimum=0, maximum=5),
        "accent_color": v.text("accentColor", "Colour", max_len=20),
        "highlights": "|".join(v.string_list("highlights", "Highlights")),
        "is_featured": v.boolean("isFeatured"),
        "region_id": v.integer("regionId", "Destination", minimum=1),
        "tour_type": v.choice("tourType", TOUR_TYPES, "Tour type", default="domestic"),
        "inclusions": v.string_list("inclusions", "Inclusions"),
        "exclusions": v.string_list("exclusions", "Exclusions"),
        "availability": v.choice("availability", AVAILABILITY_STATES, "Availability", default="available"),
        "is_active": v.boolean("isActive", True),
        "price_note": v.text("priceNote", "Price note", max_len=150),
        "meta_title": v.text("metaTitle", "SEO title", max_len=200),
        "meta_description": v.text("metaDescription", "SEO description", max_len=320),
    }
    slug = v.text("slug", "URL slug", max_len=180)
    if slug:
        fields["slug"] = slugify(slug, 180)
    region_id = fields["region_id"]
    if region_id and not db.session.get(TravelRegion, region_id):
        v.errors["regionId"] = "That destination does not exist."
    v.raise_if_invalid()
    return fields


PACKAGE_FIELD_KEYS = {
    "name": "name", "era": "era", "year_label": "yearLabel", "short_description": "shortDescription",
    "description": "description", "price_inr": "priceInr", "duration_days": "durationDays", "difficulty": "difficulty",
    "image_emoji": "imageEmoji", "image_url": "imageUrl", "location": "location", "category": "category",
    "rating": "rating", "accent_color": "accentColor", "highlights": "highlights", "is_featured": "isFeatured",
    "region_id": "regionId", "tour_type": "tourType", "inclusions": "inclusions", "exclusions": "exclusions",
    "availability": "availability", "is_active": "isActive", "price_note": "priceNote", "meta_title": "metaTitle",
    "meta_description": "metaDescription", "slug": "slug",
}


def normalise_package_keys(data):
    """Older clients send snake_case. Everything is validated under the camelCase names."""
    if not isinstance(data, dict):
        return {}
    aliases = {
        "year_label": "yearLabel", "short_description": "shortDescription", "price_inr": "priceInr",
        "duration_days": "durationDays", "image_emoji": "imageEmoji", "image_url": "imageUrl",
        "accent_color": "accentColor", "is_featured": "isFeatured",
    }
    result = dict(data)
    for old, new in aliases.items():
        if old in result and new not in result:
            result[new] = result[old]
    return result
