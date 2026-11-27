from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
import mimetypes
import os
import re

from flask import Flask, jsonify, request
from flask_cors import CORS
from PIL import Image, UnidentifiedImageError
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename
from sqlalchemy import func, or_
from sqlalchemy.exc import DataError, IntegrityError

from admin_content import PACKAGE_FIELD_KEYS, admin_content, normalise_package_keys, parse_package_fields
from auth import create_access_token, get_password_hash, verify_password
from catalog import apply_package_filters, catalog, category_rows, public_stats
from config import KNOWN_WEAK_SECRETS, Config
from itinerary_parser import extract_text_from_pdf, parse_itinerary_complete
from models import (
    PAYMENT_STATUSES,
    db,
    Destination,
    User,
    ContactMessage,
    Booking,
    NewsletterSubscriber,
    Review,
    TourItinerary,
    ItinerarySpot,
    Payment,
    TourCategory,
    HeroBanner,
    PlatformFeature,
    Testimonial,
    Faq,
    GalleryImage,
    TravelDocument,
    SiteSetting,
    CallEntry,
    Quotation,
    TravelRegion,
    PackageDeparture,
    USER_ROLES,
)
import payment_service
import storage
from payment_service import PaymentError
from security import admin_required, enforce_admin_policy, get_current_user_from_request
from site_content import SETTING_KEYS, get_all_settings, get_setting, normalise_setting
from site_server import site_server
from utils import ValidationError, Validator, limiter, rate_limit

# Bots fill every field they find. Real visitors never see this one.
HONEYPOT_FIELD = "website"
MIN_PASSWORD_LENGTH = 8
MAX_TRAVELLERS = 20


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    if Config.TRUSTED_PROXIES:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=Config.TRUSTED_PROXIES, x_proto=Config.TRUSTED_PROXIES, x_host=Config.TRUSTED_PROXIES)

    if Config.SECRET_KEY in KNOWN_WEAK_SECRETS:
        app.logger.warning(
            "SECRET_KEY in .env is a value published in this project's source code, so anyone could forge "
            "an admin login. Replace it with a random value before this site is reachable by others."
        )

    # Images may be embedded anywhere, but the API only answers the site's own origins.
    CORS(
        app,
        resources={
            r"/api/*": {"origins": Config.FRONTEND_ORIGINS},
            r"/assets/*": {"origins": "*"},
            r"/media/*": {"origins": "*"},
        },
        supports_credentials=False,
    )

    app.before_request(enforce_admin_policy)
    app.after_request(_finalise_response)

    register_routes(app)
    app.register_blueprint(catalog)
    app.register_blueprint(admin_content)
    # Last, because its catch-all route serves the Angular site.
    app.register_blueprint(site_server)
    register_error_handlers(app)

    return app


def _finalise_response(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if Config.IS_PRODUCTION:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if response.mimetype == "text/html":
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' https://checkout.razorpay.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; "
            "connect-src 'self' https://api.razorpay.com https://lumberjack.razorpay.com; "
            "frame-src https://api.razorpay.com https://checkout.razorpay.com; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
        )

    # Public API reads revalidate on every visit, so admin edits appear straight away while
    # unchanged data costs only a 304. Anything with an Authorization header stays uncached.
    if request.path.startswith("/api/"):
        if request.method == "GET" and response.status_code == 200 and "Authorization" not in request.headers:
            response.headers["Cache-Control"] = "no-cache"
            response.add_etag()
            response.make_conditional(request)
        else:
            response.headers["Cache-Control"] = "no-store"
    return response


def register_error_handlers(app):
    def error(status, message, fields=None):
        body = {"status": 0, "error": message, "message": message}
        if fields:
            body["fields"] = fields
        return jsonify(body), status

    @app.errorhandler(ValidationError)
    def on_validation_error(exc):
        db.session.rollback()
        messages = list(exc.fields.values())
        return error(400, messages[0] if len(messages) == 1 else "Please fix the highlighted fields.", exc.fields)

    @app.errorhandler(IntegrityError)
    def on_integrity_error(_exc):
        db.session.rollback()
        return error(409, "This change conflicts with existing records. It may be a duplicate, or other records may depend on this item.")

    @app.errorhandler(DataError)
    def on_data_error(_exc):
        db.session.rollback()
        return error(400, "One of the values is too long or not in a valid format.")

    @app.errorhandler(RequestEntityTooLarge)
    def on_too_large(_exc):
        return error(413, f"That file is too large. The limit is {Config.MAX_CONTENT_LENGTH // (1024 * 1024)} MB.")

    @app.errorhandler(HTTPException)
    def on_http_error(exc):
        return error(exc.code, exc.description if exc.code != 404 else "Not found")

    @app.errorhandler(Exception)
    def on_unexpected(exc):
        db.session.rollback()
        # Malformed admin input (wrong JSON types) lands here from the older routes.
        if isinstance(exc, (AttributeError, TypeError, ValueError)) and request.path.startswith("/api/admin/"):
            app.logger.warning("Rejected malformed request to %s: %s", request.path, exc)
            return error(400, "One of the submitted values is not valid.")
        app.logger.exception("Unhandled error on %s", request.path)
        return error(500, "Something went wrong on our side. Please try again.")


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def register_routes(app: Flask):

    @app.get("/api/health")
    def health():
        try:
            db.session.execute(db.text("SELECT 1"))
        except Exception:
            app.logger.exception("Health check could not reach the database")
            return jsonify({"status": "degraded", "database": "unavailable"}), 503
        return jsonify({"status": "ok", "database": "connected", "time": datetime.utcnow().isoformat()})

    @app.get("/api/company")
    def company():
        return jsonify({"name": Config.COMPANY_NAME, "tagline": Config.COMPANY_TAGLINE})

    # ---------- Auth ----------
    @app.post("/api/auth/register")
    @rate_limit(5, 300)
    def register():
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        full_name = (data.get("full_name") or data.get("fullName") or "").strip()
        password = data.get("password") or ""
        phone = (data.get("phone") or "").strip() or None

        if not email or not password or not full_name:
            return jsonify({"status": 0, "message": "Email, password, and full name are required."}), 400

        v = Validator({"email": email})
        v.email("email")
        v.raise_if_invalid()

        if len(password) < MIN_PASSWORD_LENGTH:
            return jsonify({"status": 0, "message": f"Password must be at least {MIN_PASSWORD_LENGTH} characters."}), 400

        existing = User.query.filter_by(email=email).first()
        if existing:
            return jsonify({"status": 0, "message": "Email is already registered."}), 400

        user = User(
            email=email,
            full_name=full_name,
            phone=phone,
            password_hash=get_password_hash(password),
            is_admin=False
        )
        db.session.add(user)
        db.session.commit()

        token = create_access_token({"sub": user.email, "user_id": user.id})
        return jsonify({
            "status": 1,
            "message": "Registration successful",
            "access_token": token,
            "token_type": "bearer",
            "user": user.to_dict(),
        }), 201

    @app.post("/api/auth/login")
    @rate_limit(10, 60)
    def login():
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""

        user = User.query.filter_by(email=email).first()
        if not user or not verify_password(password, user.password_hash):
            return jsonify({"status": 0, "message": "Invalid email or password."}), 401

        token = create_access_token({"sub": user.email, "user_id": user.id})
        return jsonify({
            "status": 1,
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer",
            "user": user.to_dict(),
        }), 200

    @app.get("/api/auth/me")
    def get_me():
        user = get_current_user_from_request()
        if not user:
            return jsonify({"status": 0, "message": "Unauthorized"}), 401
        return jsonify({"status": 1, "data": user.to_dict()})

    # ---------- Dynamic Categories ----------
    @app.get("/api/categories")
    def list_categories():
        return jsonify(category_rows())

    # ---------- Dynamic Hero Banners ----------
    @app.get("/api/banners")
    def list_banners():
        banners = HeroBanner.query.filter_by(is_active=True).order_by(HeroBanner.display_order.asc(), HeroBanner.id.asc()).all()
        return jsonify([b.to_dict() for b in banners])

    # ---------- Dynamic Features (Why Choose Us) ----------
    @app.get("/api/features")
    def list_features():
        features = PlatformFeature.query.filter_by(is_active=True).order_by(PlatformFeature.display_order.asc(), PlatformFeature.id.asc()).all()
        return jsonify([f.to_dict() for f in features])

    # ---------- Dynamic Testimonials ----------
    @app.get("/api/testimonials")
    def list_testimonials():
        testimonials = Testimonial.query.filter_by(is_active=True).order_by(Testimonial.display_order.asc(), Testimonial.id.asc()).all()
        return jsonify([t.to_dict() for t in testimonials])

    # ---------- Dynamic FAQs ----------
    @app.get("/api/faqs")
    def list_faqs():
        category = request.args.get("category")
        q = Faq.query.filter_by(is_active=True)
        if category and category != "all":
            q = q.filter_by(category=category)
        faqs = q.order_by(Faq.display_order.asc(), Faq.id.asc()).all()
        return jsonify([f.to_dict() for f in faqs])

    # ---------- Dynamic Photo Gallery ----------
    @app.get("/api/gallery")
    def list_gallery():
        items = GalleryImage.query.filter_by(is_active=True).order_by(GalleryImage.display_order.asc(), GalleryImage.id.asc()).all()
        return jsonify([g.to_dict() for g in items])

    # ---------- Live Stats ----------
    @app.get("/api/stats")
    def get_stats():
        return jsonify(public_stats())

    # ---------- Destinations (tour packages; older URL kept for existing links) ----------
    @app.get("/api/destinations")
    def list_destinations():
        query = apply_package_filters(Destination.query.filter(Destination.is_active.is_(True)), request.args)
        return jsonify([d.to_dict() for d in query.all()])

    @app.get("/api/destinations/<int:dest_id>")
    def get_destination(dest_id: int):
        d = Destination.query.filter_by(id=dest_id, is_active=True).first()
        if not d:
            return jsonify({"status": 0, "error": "Destination not found", "message": "Destination not found"}), 404
        return jsonify(d.to_dict())

    # ---------- Reviews ----------
    @app.get("/api/reviews")
    def list_reviews():
        dest_id = request.args.get("destination_id", type=int)
        q = Review.query.filter(Review.is_approved.is_(True))
        if dest_id:
            q = q.filter_by(destination_id=dest_id)
        reviews = q.order_by(Review.created_date.desc()).limit(100).all()
        return jsonify([r.to_dict() for r in reviews])

    @app.post("/api/reviews")
    @rate_limit(5, 300)
    def create_review():
        data = _json_body()
        if data.get(HONEYPOT_FIELD):
            return jsonify({"ok": True, "message": "Thank you! Your review will appear once it has been approved."}), 201

        v = Validator(data)
        dest_id = v.integer("destination_id", "Tour", required=True, minimum=1)
        rating = v.integer("rating", "Rating", required=True, minimum=1, maximum=5)
        comment = v.text("comment", "Review", required=True, min_len=10, max_len=2000)
        user_name = v.text("user_name", "Name", required=True, min_len=2, max_len=100)
        if dest_id and not Destination.query.filter_by(id=dest_id, is_active=True).first():
            v.errors["destination_id"] = "That tour does not exist."
        v.raise_if_invalid()

        user = get_current_user_from_request()
        db.session.add(Review(
            destination_id=dest_id,
            user_id=user.id if user else None,
            user_name=user_name,
            rating=rating,
            comment=comment,
            is_approved=False,
        ))
        db.session.commit()
        return jsonify({"ok": True, "message": "Thank you! Your review will appear once it has been approved."}), 201

    # ---------- Tour Itineraries ----------
    @app.get("/api/itineraries")
    def list_itineraries():
        dest_id = request.args.get("destination_id", type=int)
        q = TourItinerary.query.join(Destination).filter(Destination.is_active.is_(True))
        if dest_id:
            q = q.filter(TourItinerary.destination_id == dest_id)
        items = q.order_by(TourItinerary.day_number.asc()).all()
        return jsonify([i.to_dict() for i in items])

    # ---------- Enquiries ----------
    @app.post("/api/contact")
    @rate_limit(5, 300)
    def submit_contact():
        data = _json_body()
        received = "Thank you! We have received your enquiry and our team will get back to you soon."
        if data.get(HONEYPOT_FIELD):
            return jsonify({"ok": True, "message": received}), 201

        v = Validator(data)
        name = v.text("name", "Name", required=True, min_len=2, max_len=120)
        email = v.email("email")
        phone = v.phone("phone", required=False)
        subject = v.text("subject", "Subject", max_len=200)
        message = v.text("message", "Message", required=True, min_len=10, max_len=5000)
        enquiry_type = v.choice("enquiryType", ("general", "tour", "custom", "group"), "Enquiry type", default="general")
        destination_id = v.integer("destinationId", "Tour", minimum=1)
        if destination_id and not Destination.query.filter_by(id=destination_id, is_active=True).first():
            v.errors["destinationId"] = "That tour does not exist."
        v.raise_if_invalid()

        db.session.add(ContactMessage(
            name=name, email=email, phone=phone, subject=subject, message=message,
            enquiry_type=enquiry_type, destination_id=destination_id,
        ))
        db.session.commit()
        return jsonify({"ok": True, "message": received}), 201

    @app.get("/api/contact")
    @admin_required
    def list_contact_messages():
        items = ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(200).all()
        return jsonify([m.to_dict() for m in items])

    # ---------- Booking requests ----------
    def _validated_booking(data):
        """Checks a booking request and builds the Booking row. Shared by the request-only and the paid flows."""
        v = Validator(data)
        destination_id = v.integer("destinationId", "Tour", required=True, minimum=1)
        full_name = v.text("fullName", "Full name", required=True, min_len=2, max_len=120)
        email = v.email("email")
        phone = v.phone("phone")
        notes = v.text("notes", "Notes", max_len=2000)
        departure_id = v.integer("departureId", "Departure", minimum=1)
        children = v.integer("children", "Children", minimum=0, maximum=MAX_TRAVELLERS, default=0)
        # Older clients send one "travelers" total.
        adults = v.integer(
            "adults" if v.has("adults") else "travelers", "Adults", required=True, minimum=1, maximum=MAX_TRAVELLERS,
        )
        travel_date = v.date("travelDate", "Travel date", required=not departure_id)

        package = None
        if destination_id:
            package = Destination.query.filter_by(id=destination_id, is_active=True).first()
            if not package:
                v.errors["destinationId"] = "That tour is not available."
            elif package.availability == "sold_out":
                v.errors["destinationId"] = "This tour is sold out at the moment. Please send us an enquiry for other options."

        travelers = (adults or 0) + (children or 0)
        if travelers > MAX_TRAVELLERS and "adults" not in v.errors and "travelers" not in v.errors:
            v.errors["adults"] = f"For groups larger than {MAX_TRAVELLERS}, please send us an enquiry instead."

        departure = None
        if departure_id and package:
            departure = db.session.get(PackageDeparture, departure_id)
            if not departure or departure.destination_id != package.id:
                v.errors["departureId"] = "Please choose a departure date for this tour."
            elif not departure.is_bookable:
                v.errors["departureId"] = "That departure is no longer available. Please choose another date."
            elif departure.seats_left is not None and travelers > departure.seats_left:
                v.errors["departureId"] = f"Only {departure.seats_left} seat(s) are left on that departure."
            else:
                travel_date = departure.start_date

        if travel_date and "travelDate" not in v.errors:
            if travel_date <= date.today():
                v.errors["travelDate"] = "Please choose a date in the future."
            elif travel_date > date.today() + timedelta(days=730):
                v.errors["travelDate"] = "Please choose a date within the next two years."

        v.raise_if_invalid()

        booking = Booking(
            destination_id=package.id,
            departure_id=departure.id if departure else None,
            full_name=full_name,
            email=email,
            phone=phone,
            adults=adults,
            children=children,
            travelers=travelers,
            travel_date=travel_date,
            notes=notes,
            status="pending",
        )
        return booking, package

    @app.post("/api/bookings")
    @rate_limit(5, 300)
    def create_booking():
        """Records a request for the team to follow up. It never confirms a booking or holds a seat."""
        data = _json_body()
        pending_message = (
            "We have received your booking request. This is not a confirmed booking yet: "
            "our team will contact you to check availability and share the final price."
        )
        if data.get(HONEYPOT_FIELD):
            return jsonify({"ok": True, "message": pending_message, "data": {"reference": "KY-RECEIVED"}}), 201

        booking, package = _validated_booking(data)
        db.session.add(booking)
        db.session.commit()

        return jsonify({
            "ok": True,
            "message": pending_message,
            "data": {
                "reference": booking.reference,
                "status": booking.status,
                "destinationName": package.name,
                "travelDate": booking.travel_date.isoformat(),
                "travelers": booking.travelers,
            },
        }), 201

    # ---------- Online payments (Razorpay) ----------
    def _payment_error(exc):
        return jsonify({"ok": False, "error": exc.message}), exc.status

    def _require_payments():
        if not Config.PAYMENTS_ENABLED:
            raise PaymentError("Online payment is not available right now. Please send a booking request instead.", 503)

    def _booking_for_customer(reference, email):
        """Customers prove they own a booking with its reference and the email they booked with."""
        booking = Booking.query.filter_by(reference=(reference or "").strip().upper()).first()
        if booking is None or not email or booking.email.lower() != str(email).strip().lower():
            return None
        return booking

    def _same_request(booking, data):
        """True if a repeated request matches the booking it would reuse. Otherwise a new request is needed."""
        try:
            adults = int(data.get("adults", data.get("travelers")) or 0)
            children = int(data.get("children") or 0)
            destination_id = int(data.get("destinationId") or 0)
            departure_id = int(data["departureId"]) if data.get("departureId") else None
        except (TypeError, ValueError):
            return False
        if booking.destination_id != destination_id or booking.departure_id != departure_id:
            return False
        if booking.travelers != adults + children:
            return False
        if booking.email.lower() != str(data.get("email") or "").strip().lower():
            return False
        return departure_id is not None or booking.travel_date.isoformat() == data.get("travelDate")

    @app.post("/api/checkout/bookings")
    @rate_limit(5, 300)
    def start_checkout():
        """Creates the booking as awaiting payment and returns a Razorpay order for its exact amount."""
        data = _json_body()
        try:
            _require_payments()
        except PaymentError as exc:
            return _payment_error(exc)
        if data.get(HONEYPOT_FIELD):
            return jsonify({"ok": True, "message": "Payment started.", "data": {"reference": "KY-RECEIVED"}}), 201

        client_request_id = str(data.get("clientRequestId") or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9-]{16,64}", client_request_id):
            return jsonify({"ok": False, "error": "Please reload the page and try again.", "fields": {}}), 400

        # A repeated click or a dropped connection returns the same booking, never a second one.
        booking = Booking.query.filter_by(client_request_id=client_request_id).first()
        if booking is not None:
            if not _same_request(booking, data):
                return jsonify({"ok": False, "error": "Your details have changed since this request was started. Please start a new booking request."}), 409
        else:
            booking, package = _validated_booking(data)
            booking.client_request_id = client_request_id
            try:
                departure = db.session.get(PackageDeparture, booking.departure_id) if booking.departure_id else None
                booking.total_amount = payment_service.expected_total(package, departure, booking.travelers)
            except PaymentError as exc:
                return _payment_error(exc)
            db.session.add(booking)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                booking = Booking.query.filter_by(client_request_id=client_request_id).first()
                if booking is None:
                    raise

        try:
            payment = payment_service.ensure_order(booking)
        except PaymentError as exc:
            return _payment_error(exc)
        return jsonify({"ok": True, "message": "Payment started.", "data": payment_service.checkout_payload(booking, payment)}), 201

    @app.post("/api/bookings/<reference>/payment-order")
    @rate_limit(10, 300)
    def retry_payment(reference):
        """A new payment attempt on an existing booking. It never creates a second booking."""
        data = _json_body()
        booking = _booking_for_customer(reference, data.get("email"))
        if booking is None:
            return jsonify({"ok": False, "error": "We could not find a booking with that reference and email."}), 404
        try:
            _require_payments()
            payment = payment_service.ensure_order(booking)
        except PaymentError as exc:
            return _payment_error(exc)
        return jsonify({"ok": True, "message": "Payment started.", "data": payment_service.checkout_payload(booking, payment)})

    @app.post("/api/bookings/<reference>/status")
    @rate_limit(30, 300)
    def booking_status(reference):
        """POST, so the email is not written into server logs with the address."""
        booking = _booking_for_customer(reference, _json_body().get("email"))
        if booking is None:
            return jsonify({"ok": False, "error": "We could not find a booking with that reference and email."}), 404
        return jsonify({"ok": True, "data": payment_service.booking_status_payload(booking)})

    @app.post("/api/payments/verify")
    @rate_limit(30, 300)
    def verify_payment():
        """Called by the browser after Razorpay Checkout. Only the signature and Razorpay's own record count."""
        data = _json_body()
        try:
            _require_payments()
            payment = payment_service.verify_checkout(
                str(data.get("razorpay_order_id") or ""),
                str(data.get("razorpay_payment_id") or ""),
                str(data.get("razorpay_signature") or ""),
            )
        except PaymentError as exc:
            if exc.status == 202:
                return jsonify({"ok": True, "pending": True, "message": exc.message}), 202
            return _payment_error(exc)
        return jsonify({"ok": True, "data": payment_service.booking_status_payload(payment.booking)})

    @app.post("/api/payments/webhook")
    def razorpay_webhook():
        """Razorpay's server-to-server messages. The signature on the raw body is what proves they are genuine."""
        body = request.get_data(cache=False)
        event_key = payment_service.webhook_event_key(request.headers, body)
        try:
            result = payment_service.handle_webhook(body, request.headers.get("X-Razorpay-Signature", ""), event_key)
        except PaymentError as exc:
            return _payment_error(exc)
        return jsonify({"ok": True, "result": result})

    @app.get("/api/bookings")
    @admin_required
    def list_bookings():
        items = Booking.query.order_by(Booking.created_at.desc()).limit(200).all()
        return jsonify([b.to_dict() for b in items])

    @app.get("/api/admin/payments")
    @admin_required
    def admin_list_payments():
        """Every payment attempt, newest first. Staff use it to track pending and failed transactions."""
        query = Payment.query.join(Booking, Payment.booking_id == Booking.id)
        status = request.args.get("status")
        if status == "pending":
            query = query.filter(Payment.status == "created")
        elif status in ("paid", "failed", "refunded"):
            query = query.filter(Payment.status == status)
        items = query.order_by(Payment.created_at.desc()).limit(300).all()
        rows = []
        for payment in items:
            row = payment.to_dict()
            booking = payment.booking
            row.update({
                "bookingReference": booking.reference,
                "customerName": booking.full_name,
                "email": booking.email,
                "destinationName": booking.destination.name if booking.destination else None,
                "travelDate": booking.travel_date.isoformat() if booking.travel_date else None,
                "bookingPaymentStatus": booking.payment_status,
            })
            rows.append(row)
        return jsonify({"status": 1, "data": rows})

    @app.post("/api/admin/payments/<int:payment_id>/refund")
    @admin_required
    def admin_refund_payment(payment_id):
        """Full or partial refund through Razorpay. Only the main administrator may move money back."""
        user = get_current_user_from_request()
        if user.role != "admin":
            return jsonify({"ok": False, "error": "Only the main administrator can issue refunds."}), 403
        payment = db.get_or_404(Payment, payment_id)
        data = _json_body()
        amount = None
        if data.get("amount") not in (None, ""):
            try:
                amount = Decimal(str(data["amount"]))
            except InvalidOperation:
                return jsonify({"ok": False, "error": "Enter the refund amount as a number."}), 400
        try:
            _require_payments()
            payment_service.refund_payment(payment, amount, user.email)
        except PaymentError as exc:
            return _payment_error(exc)
        return jsonify({"ok": True, "message": "Refund started with Razorpay. It shows as refunded once the bank confirms.", "data": payment.booking.to_dict()})

    # ---------- Payments ----------
    @app.post("/api/payments")
    @admin_required
    def create_payment():
        """Staff record of money received offline. No gateway exists, so this never changes a booking's status."""
        v = Validator(_json_body())
        booking_id = v.integer("booking_id", "Booking", required=True, minimum=1)
        amount = v.number("amount", "Amount", required=True, minimum=0.01)
        reference = v.text("transaction_id", "Transaction reference", required=True, max_len=100)
        method = v.text("payment_method", "Payment method", max_len=50, default="Offline")
        status = v.text("status", "Status", max_len=50, default="Received")
        if booking_id and not db.session.get(Booking, booking_id):
            v.errors["booking_id"] = "That booking does not exist."
        v.raise_if_invalid()

        payment = Payment(booking_id=booking_id, amount=amount, status=status, transaction_id=reference, payment_method=method)
        db.session.add(payment)
        db.session.commit()
        return jsonify({"ok": True, "message": "Payment recorded.", "data": payment.to_dict()}), 201

    # ---------- Newsletter ----------
    @app.post("/api/newsletter")
    @rate_limit(5, 300)
    def newsletter_subscribe():
        v = Validator(_json_body())
        email = v.email("email")
        v.raise_if_invalid()
        email = email.lower()

        try:
            db.session.add(NewsletterSubscriber(email=email))
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify({"ok": True, "message": "You are already subscribed. Thank you!"}), 200

        return jsonify({"ok": True, "message": "Thank you for subscribing!"}), 201

    # ============================================================
    # ---------- ADMIN & MASTER APIS ----------
    # ============================================================

    @app.post("/api/admin/login")
    @rate_limit(10, 60)
    def admin_login():
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""

        user = User.query.filter_by(email=email).first()
        if not user or not verify_password(password, user.password_hash):
            return jsonify({"status": 0, "message": "Invalid admin email or password."}), 401

        if not user.is_admin:
            return jsonify({"status": 0, "message": "Access restricted. You do not have administrator privileges."}), 403

        token = create_access_token({"sub": user.email, "user_id": user.id})
        return jsonify({
            "status": 1,
            "message": "Admin authorization granted",
            "access_token": token,
            "token_type": "bearer",
            "user": user.to_dict(),
        }), 200

    @app.get("/api/admin/me")
    @admin_required
    def admin_me():
        user = get_current_user_from_request()
        return jsonify({"status": 1, "data": user.to_dict()})

    @app.post("/api/admin/me/password")
    @admin_required
    @rate_limit(10, 300)
    def admin_change_password():
        user = get_current_user_from_request()
        data = _json_body()
        current = data.get("currentPassword")
        new = data.get("newPassword")
        if not isinstance(current, str) or not verify_password(current, user.password_hash):
            return jsonify({"status": 0, "message": "Your current password is incorrect."}), 400
        if not isinstance(new, str) or len(new) < MIN_PASSWORD_LENGTH:
            return jsonify({"status": 0, "message": f"Your new password must be at least {MIN_PASSWORD_LENGTH} characters."}), 400
        if new == current:
            return jsonify({"status": 0, "message": "Your new password must be different from the current one."}), 400
        user.password_hash = get_password_hash(new)
        db.session.commit()
        return jsonify({"status": 1, "message": "Your password has been changed."})

    @app.get("/api/admin/stats")
    @admin_required
    def admin_dashboard_stats():
        user = get_current_user_from_request()
        can_see_customers = user.role in ("admin", "sales")
        recent_bookings = Booking.query.order_by(Booking.id.desc()).limit(8).all() if can_see_customers else []
        return jsonify({
            "status": 1,
            "stats": {
                "destinations": Destination.query.count(),
                "regions": TravelRegion.query.count(),
                "bookings": Booking.query.count(),
                "newBookings": Booking.query.filter_by(status="pending").count(),
                "newEnquiries": ContactMessage.query.filter_by(status="new").count(),
                "pendingReviews": Review.query.filter_by(is_approved=False).count(),
                "users": User.query.count(),
                "documents": TravelDocument.query.count(),
                "banners": HeroBanner.query.count(),
                "categories": TourCategory.query.count(),
                "gallery": GalleryImage.query.count(),
                "reviews": Review.query.count(),
                "subscribers": NewsletterSubscriber.query.count(),
                "calls": CallEntry.query.count(),
                "quotations": Quotation.query.count(),
            },
            "recentBookings": [b.to_dict() for b in recent_bookings],
        })

    # ---------- File & Media Upload ----------
    # SVG is deliberately excluded: it can contain scripts that would run on this site's origin.
    IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    DOCUMENT_EXTENSIONS = {"pdf", "docx", "doc", "txt"}
    UPLOAD_FOLDERS = {
        "destinations": "images/destinations",
        "hero": "images/hero",
        "gallery": "images/gallery",
        "regions": "images/regions",
        "packages": "images/packages",
        "testimonials": "images/testimonials",
        "itineraries": "images/itineraries",
        "spots": "images/itineraries",
        "documents": "documents",
    }

    @app.post("/api/admin/upload")
    @admin_required
    def admin_upload_file():
        if "file" not in request.files:
            return jsonify({"status": 0, "message": "No file attached to upload"}), 400
        f = request.files["file"]
        if not f.filename:
            return jsonify({"status": 0, "message": "Selected file has no filename"}), 400

        ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
        folder = (request.form.get("folder") or "destinations").lower().strip()
        subfolder = UPLOAD_FOLDERS.get(folder, UPLOAD_FOLDERS["destinations"])

        allowed = DOCUMENT_EXTENSIONS if folder == "documents" else IMAGE_EXTENSIONS
        if ext not in allowed:
            return jsonify({"status": 0, "message": f"Unsupported file type. Allowed: {', '.join(sorted(allowed))}"}), 400

        if ext in IMAGE_EXTENSIONS:
            # The extension proves nothing, so check the file really is an image.
            try:
                with Image.open(f.stream) as image:
                    image.verify()
            except (UnidentifiedImageError, OSError, ValueError):
                return jsonify({"status": 0, "message": "That file is not a valid image."}), 400
            f.stream.seek(0)

        base_dir = os.path.join(Config.UPLOAD_ROOT, *subfolder.split("/"))
        os.makedirs(base_dir, exist_ok=True)

        def name_taken(filename):
            # Checks every place /assets is served from, so an upload never hides a shipped image.
            # R2 is checked too, because the local disk may have been wiped since earlier uploads.
            key = f"{subfolder}/{filename}"
            if any(os.path.exists(os.path.join(root, *key.split("/"))) for root in Config.ASSET_ROOTS):
                return True
            return storage.exists(key)

        raw_name = secure_filename(f.filename) or f"upload.{ext}"
        name_root, name_ext = os.path.splitext(raw_name)
        save_filename = raw_name
        idx = 1
        try:
            while name_taken(save_filename):
                save_filename = f"{name_root}_{idx}{name_ext}"
                idx += 1
        except Exception:
            app.logger.exception("Could not check upload storage")
            return jsonify({"status": 0, "message": "File storage is unavailable. Please try again shortly."}), 503

        full_path = os.path.join(base_dir, save_filename)
        f.save(full_path)
        size_kb = max(1, os.path.getsize(full_path) // 1024)

        if storage.enabled():
            try:
                storage.upload(full_path, f"{subfolder}/{save_filename}", mimetypes.guess_type(save_filename)[0] or "")
            except Exception:
                app.logger.exception("Could not copy upload %s to R2", save_filename)
                os.remove(full_path)
                return jsonify({"status": 0, "message": "Could not store the file. Please try again shortly."}), 503

        return jsonify({
            "status": 1,
            "message": "File uploaded successfully",
            "url": f"assets/{subfolder}/{save_filename}",
            "fileName": save_filename,
            "fileSizeKb": size_kb,
        }), 201

    # ---------- Destination Master ----------
    @app.get("/api/admin/destinations")
    @admin_required
    def admin_list_destinations():
        items = Destination.query.order_by(Destination.id.desc()).all()
        return jsonify({"status": 1, "data": [d.to_dict() for d in items]})

    @app.post("/api/admin/destinations")
    @admin_required
    def admin_create_destination():
        data = normalise_package_keys(_json_body())
        fields = parse_package_fields(data, creating=True)
        dest = Destination(**{key: value for key, value in fields.items() if value is not None})
        db.session.add(dest)
        db.session.commit()
        return jsonify({"status": 1, "message": "Tour package created successfully", "data": dest.to_dict()}), 201

    @app.put("/api/admin/destinations/<int:dest_id>")
    @admin_required
    def admin_update_destination(dest_id):
        dest = db.get_or_404(Destination, dest_id)
        data = normalise_package_keys(_json_body())
        fields = parse_package_fields(data, creating=False)
        required_columns = {"name", "short_description", "description", "price_inr", "duration_days"}
        for attr, value in fields.items():
            if PACKAGE_FIELD_KEYS[attr] in data and not (value is None and attr in required_columns):
                setattr(dest, attr, value)
        db.session.commit()
        return jsonify({"status": 1, "message": "Tour package updated successfully", "data": dest.to_dict()})

    @app.delete("/api/admin/destinations/<int:dest_id>")
    @admin_required
    def admin_delete_destination(dest_id):
        dest = db.get_or_404(Destination, dest_id)
        name = dest.name
        if Booking.query.filter_by(destination_id=dest_id).count() or Quotation.query.filter_by(destination_id=dest_id).count():
            return jsonify({
                "status": 0,
                "message": "This package has booking or quotation records, so it cannot be deleted. Mark it inactive to hide it from the website instead.",
            }), 409
        # Reviews belong to the package and cannot exist without it.
        Review.query.filter_by(destination_id=dest_id).delete()
        db.session.delete(dest)
        db.session.commit()
        return jsonify({"status": 1, "message": f"Package '{name}' deleted successfully"})

    # ---------- Document Master ----------
    @app.get("/api/documents")
    def public_list_documents():
        docs = TravelDocument.query.filter_by(is_active=True).order_by(TravelDocument.uploaded_at.desc()).all()
        return jsonify({"status": 1, "data": [d.to_dict() for d in docs]})

    @app.get("/api/admin/documents")
    @admin_required
    def admin_list_documents():
        docs = TravelDocument.query.order_by(TravelDocument.id.desc()).all()
        return jsonify({"status": 1, "data": [d.to_dict() for d in docs]})

    @app.post("/api/admin/documents")
    @admin_required
    def admin_create_document():
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        file_url = (data.get("fileUrl") or data.get("file_url") or "").strip()
        if not title or not file_url:
            return jsonify({"status": 0, "message": "Document title and file URL are required."}), 400

        doc = TravelDocument(
            title=title,
            document_type=(data.get("documentType") or data.get("document_type") or "Tour Voucher").strip(),
            description=(data.get("description") or "").strip(),
            file_url=file_url,
            file_name=(data.get("fileName") or data.get("file_name") or os.path.basename(file_url)).strip(),
            file_size_kb=int(data.get("fileSizeKb") or data.get("file_size_kb") or 10),
            destination_id=data.get("destinationId") or data.get("destination_id") or None,
            is_active=bool(data.get("isActive", True) if "isActive" in data else data.get("is_active", True)),
        )
        db.session.add(doc)
        db.session.commit()
        return jsonify({"status": 1, "message": "Document registered successfully", "data": doc.to_dict()}), 201

    @app.put("/api/admin/documents/<int:doc_id>")
    @admin_required
    def admin_update_document(doc_id):
        doc = TravelDocument.query.get_or_404(doc_id)
        data = request.get_json(silent=True) or {}

        if "title" in data: doc.title = data["title"].strip()
        if "documentType" in data or "document_type" in data:
            doc.document_type = (data.get("documentType") or data.get("document_type") or doc.document_type).strip()
        if "description" in data: doc.description = (data.get("description") or "").strip()
        if "fileUrl" in data or "file_url" in data:
            doc.file_url = (data.get("fileUrl") or data.get("file_url") or doc.file_url).strip()
        if "fileName" in data or "file_name" in data:
            doc.file_name = (data.get("fileName") or data.get("file_name") or doc.file_name).strip()
        if "fileSizeKb" in data or "file_size_kb" in data:
            doc.file_size_kb = int(data.get("fileSizeKb") or data.get("file_size_kb") or doc.file_size_kb)
        if "destinationId" in data or "destination_id" in data:
            doc.destination_id = data.get("destinationId") if "destinationId" in data else data.get("destination_id")
        if "isActive" in data or "is_active" in data:
            doc.is_active = bool(data.get("isActive") if "isActive" in data else data.get("is_active"))

        db.session.commit()
        return jsonify({"status": 1, "message": "Document updated successfully", "data": doc.to_dict()})

    @app.delete("/api/admin/documents/<int:doc_id>")
    @admin_required
    def admin_delete_document(doc_id):
        doc = TravelDocument.query.get_or_404(doc_id)
        db.session.delete(doc)
        db.session.commit()
        return jsonify({"status": 1, "message": "Document removed successfully"})

    # ---------- Itinerary & Spot Master ----------
    @app.get("/api/admin/itineraries")
    @admin_required
    def admin_list_itineraries():
        dest_id = request.args.get("destination_id")
        q = TourItinerary.query
        if dest_id and dest_id != "all":
            try:
                dest_id_int = int(dest_id)
                q = q.filter_by(destination_id=dest_id_int)
            except ValueError:
                pass
        items = q.order_by(TourItinerary.destination_id.asc(), TourItinerary.day_number.asc()).all()
        return jsonify({"status": 1, "data": [i.to_dict() for i in items], "total": len(items)})

    @app.get("/api/admin/itineraries/<int:itinerary_id>")
    @admin_required
    def admin_get_itinerary(itinerary_id):
        itin = TourItinerary.query.get_or_404(itinerary_id)
        return jsonify({"status": 1, "data": itin.to_dict()})

    @app.post("/api/admin/itineraries")
    @admin_required
    def admin_create_itinerary():
        data = request.get_json(silent=True) or {}
        dest_id = data.get("destinationId") or data.get("destination_id")
        if not dest_id:
            return jsonify({"status": 0, "message": "Destination is required."}), 400

        day_num = int(data.get("dayNumber") or data.get("day_number") or 1)
        title = (data.get("title") or f"Day {day_num}").strip()
        description = (data.get("description") or "").strip()
        activity_type = (data.get("activityType") or data.get("activity_type") or "Exploration").strip()
        timing = (data.get("timing") or "").strip() or None
        meals = (data.get("meals") or "").strip() or None
        stay = (data.get("stay") or "").strip() or None
        image_url = (data.get("imageUrl") or data.get("image_url") or "").strip() or None

        itin = TourItinerary(
            destination_id=int(dest_id),
            day_number=day_num,
            title=title,
            description=description,
            activity_type=activity_type,
            timing=timing,
            meals=meals,
            stay=stay,
            image_url=image_url
        )
        db.session.add(itin)
        db.session.flush()

        spots_data = data.get("spots") or []
        for idx, s in enumerate(spots_data):
            if isinstance(s, dict):
                spot_name = (s.get("name") or "").strip()
                if spot_name:
                    spot = ItinerarySpot(
                        itinerary_id=itin.id,
                        name=spot_name,
                        description=(s.get("description") or "").strip(),
                        image_url=(s.get("imageUrl") or s.get("image_url") or "").strip() or None,
                        activity_tag=(s.get("activityTag") or s.get("activity_tag") or "").strip() or None,
                        best_time=(s.get("bestTime") or s.get("best_time") or "").strip() or None,
                        display_order=int(s.get("displayOrder") or s.get("display_order") or idx)
                    )
                    db.session.add(spot)
            elif isinstance(s, str) and s.strip():
                spot = ItinerarySpot(
                    itinerary_id=itin.id,
                    name=s.strip(),
                    display_order=idx
                )
                db.session.add(spot)

        db.session.commit()
        return jsonify({"status": 1, "message": f"Itinerary Day {itin.day_number} created successfully", "data": itin.to_dict()}), 201

    @app.put("/api/admin/itineraries/<int:itinerary_id>")
    @admin_required
    def admin_update_itinerary(itinerary_id):
        itin = TourItinerary.query.get_or_404(itinerary_id)
        data = request.get_json(silent=True) or {}

        if "dayNumber" in data or "day_number" in data:
            itin.day_number = int(data.get("dayNumber") or data.get("day_number") or itin.day_number)
        if "title" in data:
            itin.title = (data.get("title") or itin.title).strip()
        if "description" in data:
            itin.description = (data.get("description") or "").strip()
        if "activityType" in data or "activity_type" in data:
            itin.activity_type = (data.get("activityType") or data.get("activity_type") or itin.activity_type).strip()
        if "timing" in data:
            itin.timing = (data.get("timing") or "").strip() or None
        if "meals" in data:
            itin.meals = (data.get("meals") or "").strip() or None
        if "stay" in data:
            itin.stay = (data.get("stay") or "").strip() or None
        if "imageUrl" in data or "image_url" in data:
            itin.image_url = (data.get("imageUrl") or data.get("image_url") or "").strip() or None

        if "spots" in data:
            spots_data = data.get("spots") or []
            ItinerarySpot.query.filter_by(itinerary_id=itin.id).delete()
            for idx, s in enumerate(spots_data):
                if isinstance(s, dict):
                    spot_name = (s.get("name") or "").strip()
                    if spot_name:
                        spot = ItinerarySpot(
                            itinerary_id=itin.id,
                            name=spot_name,
                            description=(s.get("description") or "").strip(),
                            image_url=(s.get("imageUrl") or s.get("image_url") or "").strip() or None,
                            activity_tag=(s.get("activityTag") or s.get("activity_tag") or "").strip() or None,
                            best_time=(s.get("bestTime") or s.get("best_time") or "").strip() or None,
                            image_credit=s.get("imageCredit") or None,
                            image_source_url=s.get("imageSourceUrl") or None,
                            display_order=int(s.get("displayOrder") or s.get("display_order") or idx)
                        )
                        db.session.add(spot)
                elif isinstance(s, str) and s.strip():
                    spot = ItinerarySpot(
                        itinerary_id=itin.id,
                        name=s.strip(),
                        display_order=idx
                    )
                    db.session.add(spot)

        db.session.commit()
        return jsonify({"status": 1, "message": f"Itinerary Day {itin.day_number} updated successfully", "data": itin.to_dict()})

    @app.delete("/api/admin/itineraries/<int:itinerary_id>")
    @admin_required
    def admin_delete_itinerary(itinerary_id):
        itin = TourItinerary.query.get_or_404(itinerary_id)
        day_num = itin.day_number
        dest_id = itin.destination_id
        db.session.delete(itin)
        db.session.commit()
        return jsonify({"status": 1, "message": f"Itinerary Day {day_num} removed successfully"})

    @app.post("/api/admin/itineraries/<int:itinerary_id>/spots")
    @admin_required
    def admin_add_spot(itinerary_id):
        itin = TourItinerary.query.get_or_404(itinerary_id)
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"status": 0, "message": "Spot name is required."}), 400

        spot = ItinerarySpot(
            itinerary_id=itin.id,
            name=name,
            description=(data.get("description") or "").strip(),
            image_url=(data.get("imageUrl") or data.get("image_url") or "").strip() or None,
            activity_tag=(data.get("activityTag") or data.get("activity_tag") or "").strip() or None,
            best_time=(data.get("bestTime") or data.get("best_time") or "").strip() or None,
            display_order=int(data.get("displayOrder") or data.get("display_order") or 0)
        )
        db.session.add(spot)
        db.session.commit()
        return jsonify({"status": 1, "message": f"Spot '{spot.name}' added successfully", "data": spot.to_dict()}), 201

    @app.put("/api/admin/spots/<int:spot_id>")
    @admin_required
    def admin_update_spot(spot_id):
        spot = ItinerarySpot.query.get_or_404(spot_id)
        data = request.get_json(silent=True) or {}
        if "name" in data:
            spot.name = (data.get("name") or spot.name).strip()
        if "description" in data:
            spot.description = (data.get("description") or "").strip()
        if "imageUrl" in data or "image_url" in data:
            new_image = (data.get("imageUrl") or data.get("image_url") or "").strip() or None
            if new_image != spot.image_url:
                spot.image_credit = spot.image_source_url = None
            spot.image_url = new_image
        if "activityTag" in data or "activity_tag" in data:
            spot.activity_tag = (data.get("activityTag") or data.get("activity_tag") or "").strip() or None
        if "bestTime" in data or "best_time" in data:
            spot.best_time = (data.get("bestTime") or data.get("best_time") or "").strip() or None
        if "displayOrder" in data or "display_order" in data:
            spot.display_order = int(data.get("displayOrder") or data.get("display_order") or spot.display_order)

        db.session.commit()
        return jsonify({"status": 1, "message": f"Spot '{spot.name}' updated successfully", "data": spot.to_dict()})

    @app.delete("/api/admin/spots/<int:spot_id>")
    @admin_required
    def admin_delete_spot(spot_id):
        spot = ItinerarySpot.query.get_or_404(spot_id)
        name = spot.name
        db.session.delete(spot)
        db.session.commit()
        return jsonify({"status": 1, "message": f"Spot '{name}' deleted successfully"})

    @app.get("/api/admin/spots")
    @admin_required
    def admin_list_spots():
        dest_id = request.args.get("destination_id")
        itin_id = request.args.get("itinerary_id", type=int)
        search = (request.args.get("search") or "").strip().lower()

        q = ItinerarySpot.query.join(TourItinerary, ItinerarySpot.itinerary_id == TourItinerary.id)
        if itin_id:
            q = q.filter(ItinerarySpot.itinerary_id == itin_id)
        if dest_id and dest_id != "all":
            try:
                dest_id_int = int(dest_id)
                q = q.filter(TourItinerary.destination_id == dest_id_int)
            except ValueError:
                pass
        if search:
            q = q.filter(or_(
                func.lower(ItinerarySpot.name).contains(search),
                func.lower(ItinerarySpot.description).contains(search),
                func.lower(ItinerarySpot.activity_tag).contains(search),
                func.lower(TourItinerary.title).contains(search)
            ))

        spots = q.order_by(TourItinerary.destination_id.asc(), TourItinerary.day_number.asc(), ItinerarySpot.display_order.asc()).all()
        return jsonify({"status": 1, "data": [s.to_dict() for s in spots], "total": len(spots)})

    @app.post("/api/admin/spots")
    @admin_required
    def admin_create_spot_direct():
        data = request.get_json(silent=True) or {}
        itin_id = data.get("itineraryId") or data.get("itinerary_id")
        if not itin_id:
            return jsonify({"status": 0, "message": "Itinerary Day is required."}), 400

        itin = TourItinerary.query.get_or_404(int(itin_id))
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"status": 0, "message": "Spot name is required."}), 400

        spot = ItinerarySpot(
            itinerary_id=itin.id,
            name=name,
            description=(data.get("description") or "").strip(),
            image_url=(data.get("imageUrl") or data.get("image_url") or "").strip() or None,
            activity_tag=(data.get("activityTag") or data.get("activity_tag") or "").strip() or None,
            best_time=(data.get("bestTime") or data.get("best_time") or "").strip() or None,
            display_order=int(data.get("displayOrder") or data.get("display_order") or 0)
        )
        db.session.add(spot)
        db.session.commit()
        return jsonify({"status": 1, "message": f"Spot '{spot.name}' created successfully", "data": spot.to_dict()}), 201


    # ---------- User Master ----------
    @app.get("/api/admin/users")
    @admin_required
    def admin_list_users():
        users = User.query.order_by(User.id.asc()).all()
        return jsonify({"status": 1, "data": [u.to_dict() for u in users]})

    @app.post("/api/admin/users")
    @admin_required
    def admin_create_user():
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        full_name = (data.get("fullName") or data.get("full_name") or "").strip()
        password = data.get("password") or ""
        phone = (data.get("phone") or "").strip() or None
        is_admin = bool(data.get("isAdmin") if "isAdmin" in data else data.get("is_admin"))
        role = data.get("role") or "admin"

        if not email or not full_name or not password:
            return jsonify({"status": 0, "message": "Email, full name, and password are required."}), 400
        if len(password) < MIN_PASSWORD_LENGTH:
            return jsonify({"status": 0, "message": f"Password must be at least {MIN_PASSWORD_LENGTH} characters."}), 400
        if role not in USER_ROLES:
            return jsonify({"status": 0, "message": f"Role must be one of: {', '.join(USER_ROLES)}."}), 400

        v = Validator({"email": email})
        v.email("email")
        v.raise_if_invalid()

        if User.query.filter_by(email=email).first():
            return jsonify({"status": 0, "message": "A user with this email already exists."}), 400

        user = User(
            email=email,
            full_name=full_name,
            phone=phone,
            password_hash=get_password_hash(password),
            is_admin=is_admin,
            role=role,
        )
        db.session.add(user)
        db.session.commit()
        return jsonify({"status": 1, "message": "User registered successfully", "data": user.to_dict()}), 201

    @app.put("/api/admin/users/<int:user_id>")
    @admin_required
    def admin_update_user(user_id):
        user = User.query.get_or_404(user_id)
        data = request.get_json(silent=True) or {}

        if "fullName" in data or "full_name" in data:
            user.full_name = (data.get("fullName") or data.get("full_name") or user.full_name).strip()
        if "phone" in data:
            user.phone = (data.get("phone") or "").strip() or None
        if "isAdmin" in data or "is_admin" in data:
            user.is_admin = bool(data.get("isAdmin") if "isAdmin" in data else data.get("is_admin"))
        if data.get("role"):
            if data["role"] not in USER_ROLES:
                return jsonify({"status": 0, "message": f"Role must be one of: {', '.join(USER_ROLES)}."}), 400
            user.role = data["role"]
        if data.get("password"):
            if len(data["password"]) < MIN_PASSWORD_LENGTH:
                return jsonify({"status": 0, "message": f"Password must be at least {MIN_PASSWORD_LENGTH} characters."}), 400
            user.password_hash = get_password_hash(data["password"])

        # Someone must always be able to manage the system.
        db.session.flush()
        if User.query.filter(User.is_admin.is_(True), User.role == "admin").count() == 0:
            db.session.rollback()
            return jsonify({"status": 0, "message": "At least one full administrator account must remain."}), 400

        db.session.commit()
        return jsonify({"status": 1, "message": "User details updated successfully", "data": user.to_dict()})

    @app.delete("/api/admin/users/<int:user_id>")
    @admin_required
    def admin_delete_user(user_id):
        current_admin = get_current_user_from_request()
        if current_admin and current_admin.id == user_id:
            return jsonify({"status": 0, "message": "You cannot delete your currently active administrator account."}), 400

        user = db.get_or_404(User, user_id)
        email = user.email
        # Keep their reviews, but detach them from the deleted account.
        Review.query.filter_by(user_id=user_id).update({"user_id": None})
        db.session.delete(user)
        db.session.flush()
        if User.query.filter(User.is_admin.is_(True), User.role == "admin").count() == 0:
            db.session.rollback()
            return jsonify({"status": 0, "message": "At least one full administrator account must remain."}), 400
        db.session.commit()
        return jsonify({"status": 1, "message": f"User account '{email}' deleted successfully"})

    # ---------- Hero Banner Master ----------
    @app.get("/api/admin/banners")
    @admin_required
    def admin_list_banners():
        banners = HeroBanner.query.order_by(HeroBanner.display_order.asc(), HeroBanner.id.asc()).all()
        return jsonify({"status": 1, "data": [b.to_dict() for b in banners]})

    @app.post("/api/admin/banners")
    @admin_required
    def admin_create_banner():
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
        if not title or not image_url:
            return jsonify({"status": 0, "message": "Title and banner image are required."}), 400

        b = HeroBanner(
            badge_text=(data.get("badgeText") or data.get("badge_text") or "SACRED EXPEDITION").strip(),
            title=title,
            title_highlight=(data.get("titleHighlight") or data.get("title_highlight") or "").strip(),
            subtitle=(data.get("subtitle") or "").strip(),
            image_url=image_url,
            cta_text=(data.get("ctaText") or data.get("cta_text") or "Explore Package").strip(),
            cta_link=(data.get("ctaLink") or data.get("cta_link") or "/destinations").strip(),
            display_order=int(data.get("displayOrder") or data.get("display_order") or 0),
            is_active=bool(data.get("isActive", True) if "isActive" in data else data.get("is_active", True)),
        )
        db.session.add(b)
        db.session.commit()
        return jsonify({"status": 1, "message": "Hero banner created", "data": b.to_dict()}), 201

    @app.put("/api/admin/banners/<int:b_id>")
    @admin_required
    def admin_update_banner(b_id):
        b = HeroBanner.query.get_or_404(b_id)
        data = request.get_json(silent=True) or {}

        if "badgeText" in data or "badge_text" in data:
            b.badge_text = (data.get("badgeText") or data.get("badge_text") or b.badge_text).strip()
        if "title" in data: b.title = data["title"].strip()
        if "titleHighlight" in data or "title_highlight" in data:
            b.title_highlight = (data.get("titleHighlight") or data.get("title_highlight") or "").strip()
        if "subtitle" in data: b.subtitle = data["subtitle"].strip()
        if "imageUrl" in data or "image_url" in data:
            b.image_url = (data.get("imageUrl") or data.get("image_url") or b.image_url).strip()
        if "ctaText" in data or "cta_text" in data:
            b.cta_text = (data.get("ctaText") or data.get("cta_text") or b.cta_text).strip()
        if "ctaLink" in data or "cta_link" in data:
            b.cta_link = (data.get("ctaLink") or data.get("cta_link") or b.cta_link).strip()
        if "displayOrder" in data or "display_order" in data:
            b.display_order = int(data.get("displayOrder") or data.get("display_order") or 0)
        if "isActive" in data or "is_active" in data:
            b.is_active = bool(data.get("isActive") if "isActive" in data else data.get("is_active"))

        db.session.commit()
        return jsonify({"status": 1, "message": "Banner updated successfully", "data": b.to_dict()})

    @app.delete("/api/admin/banners/<int:b_id>")
    @admin_required
    def admin_delete_banner(b_id):
        b = HeroBanner.query.get_or_404(b_id)
        db.session.delete(b)
        db.session.commit()
        return jsonify({"status": 1, "message": "Banner deleted successfully"})

    # ---------- Tour Category Master ----------
    @app.get("/api/admin/categories")
    @admin_required
    def admin_list_categories():
        cats = TourCategory.query.order_by(TourCategory.display_order.asc(), TourCategory.id.asc()).all()
        return jsonify({"status": 1, "data": [c.to_dict() for c in cats]})

    @app.post("/api/admin/categories")
    @admin_required
    def admin_create_category():
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        slug = (data.get("slug") or re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower()).strip()
        if not name:
            return jsonify({"status": 0, "message": "Category name is required."}), 400

        cat = TourCategory(
            slug=slug,
            name=name,
            icon=(data.get("icon") or "🧭").strip(),
            description=(data.get("description") or "").strip(),
            display_order=int(data.get("displayOrder") or data.get("display_order") or 0),
            is_active=bool(data.get("isActive", True) if "isActive" in data else data.get("is_active", True)),
        )
        db.session.add(cat)
        db.session.commit()
        return jsonify({"status": 1, "message": "Tour category created", "data": cat.to_dict()}), 201

    @app.put("/api/admin/categories/<int:cat_id>")
    @admin_required
    def admin_update_category(cat_id):
        cat = TourCategory.query.get_or_404(cat_id)
        data = request.get_json(silent=True) or {}

        if "name" in data: cat.name = data["name"].strip()
        if "slug" in data: cat.slug = data["slug"].strip().lower()
        if "icon" in data: cat.icon = data["icon"].strip()
        if "description" in data: cat.description = data["description"].strip()
        if "displayOrder" in data or "display_order" in data:
            cat.display_order = int(data.get("displayOrder") or data.get("display_order") or 0)
        if "isActive" in data or "is_active" in data:
            cat.is_active = bool(data.get("isActive") if "isActive" in data else data.get("is_active"))

        db.session.commit()
        return jsonify({"status": 1, "message": "Category updated successfully", "data": cat.to_dict()})

    @app.delete("/api/admin/categories/<int:cat_id>")
    @admin_required
    def admin_delete_category(cat_id):
        cat = TourCategory.query.get_or_404(cat_id)
        db.session.delete(cat)
        db.session.commit()
        return jsonify({"status": 1, "message": "Category deleted successfully"})

    # ---------- Gallery Master ----------
    @app.get("/api/admin/gallery")
    @admin_required
    def admin_list_gallery():
        items = GalleryImage.query.order_by(GalleryImage.display_order.asc(), GalleryImage.id.asc()).all()
        return jsonify({"status": 1, "data": [g.to_dict() for g in items]})

    @app.post("/api/admin/gallery")
    @admin_required
    def admin_create_gallery_item():
        data = request.get_json(silent=True) or {}
        label = (data.get("label") or "").strip()
        url = (data.get("url") or "").strip()
        if not label or not url:
            return jsonify({"status": 0, "message": "Label and photo URL are required."}), 400

        img = GalleryImage(
            label=label,
            url=url,
            location=(data.get("location") or "India").strip(),
            display_order=int(data.get("displayOrder") or data.get("display_order") or 0),
            is_active=bool(data.get("isActive", True) if "isActive" in data else data.get("is_active", True)),
        )
        db.session.add(img)
        db.session.commit()
        return jsonify({"status": 1, "message": "Photo added to gallery", "data": img.to_dict()}), 201

    @app.put("/api/admin/gallery/<int:img_id>")
    @admin_required
    def admin_update_gallery_item(img_id):
        img = GalleryImage.query.get_or_404(img_id)
        data = request.get_json(silent=True) or {}

        if "label" in data: img.label = data["label"].strip()
        if "url" in data: img.url = data["url"].strip()
        if "location" in data: img.location = data["location"].strip()
        if "displayOrder" in data or "display_order" in data:
            img.display_order = int(data.get("displayOrder") or data.get("display_order") or 0)
        if "isActive" in data or "is_active" in data:
            img.is_active = bool(data.get("isActive") if "isActive" in data else data.get("is_active"))

        db.session.commit()
        return jsonify({"status": 1, "message": "Gallery image updated", "data": img.to_dict()})

    @app.delete("/api/admin/gallery/<int:img_id>")
    @admin_required
    def admin_delete_gallery_item(img_id):
        img = GalleryImage.query.get_or_404(img_id)
        db.session.delete(img)
        db.session.commit()
        return jsonify({"status": 1, "message": "Gallery photo deleted"})

    # ---------- Bookings & Inquiries Master ----------
    @app.get("/api/admin/bookings")
    @admin_required
    def admin_list_bookings():
        query = Booking.query
        status = request.args.get("status")
        if status and status != "all":
            query = query.filter(Booking.status == status)
        payment_status = request.args.get("paymentStatus")
        if payment_status in PAYMENT_STATUSES:
            query = query.filter(Booking.payment_status == payment_status)
        term = (request.args.get("search") or "").strip()
        if term:
            query = query.filter(or_(*[
                column.icontains(term, autoescape=True)
                for column in (Booking.reference, Booking.full_name, Booking.email, Booking.phone)
            ]))
        bookings = query.order_by(Booking.id.desc()).limit(500).all()
        return jsonify({"status": 1, "data": [b.to_dict() for b in bookings]})

    @app.put("/api/admin/bookings/<int:b_id>/status")
    @admin_required
    def admin_update_booking_status(b_id):
        b = Booking.query.get_or_404(b_id)
        data = request.get_json(silent=True) or {}
        new_status = (data.get("status") or "").strip().lower()
        if new_status not in ["pending", "contacted", "confirmed", "completed", "cancelled"]:
            return jsonify({"status": 0, "message": "Invalid status value"}), 400

        if new_status == "confirmed" and b.status not in ("confirmed", "completed") and b.departure:
            seats_left = b.departure.seats_left
            if seats_left is not None and b.travelers > seats_left and not data.get("allowOverbooking"):
                return jsonify({
                    "status": 0,
                    "message": f"Only {seats_left} seat(s) are left on this departure, but this request is for {b.travelers}.",
                }), 409

        b.status = new_status
        db.session.commit()
        return jsonify({"status": 1, "message": f"Booking {b.reference} status updated to {new_status.title()}", "data": b.to_dict()})

    @app.get("/api/admin/contacts")
    @admin_required
    def admin_list_contacts():
        messages = ContactMessage.query.order_by(ContactMessage.id.desc()).all()
        return jsonify({"status": 1, "data": [m.to_dict() for m in messages]})

    # ---------- Page Masters / Site Settings ----------
    @app.get("/api/settings")
    def public_settings():
        return jsonify({"status": 1, "data": get_all_settings()})

    @app.get("/api/settings/<key>")
    def get_setting_by_key(key):
        if key not in SETTING_KEYS:
            return jsonify({"status": 0, "message": f"Setting '{key}' not found"}), 404
        return jsonify({"status": 1, "data": get_setting(key)})

    @app.put("/api/admin/settings/<key>")
    @admin_required
    def update_setting_by_key(key):
        if key not in SETTING_KEYS:
            return jsonify({"status": 0, "message": "Invalid settings section"}), 400

        payload = _json_body()
        setting_data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
        if not setting_data:
            return jsonify({"status": 0, "message": "No settings were provided."}), 400

        s = db.session.get(SiteSetting, key)
        if not s:
            s = SiteSetting(key=key, data=setting_data)
            db.session.add(s)
        else:
            s.data = setting_data

        db.session.commit()
        return jsonify({
            "status": 1,
            "message": f"{key.title()} settings updated successfully",
            "data": {"key": key, "data": normalise_setting(key, s.data)},
        })

    # ============================================================
    # ---------- CALL ENTRY MASTER APIS ----------
    # ============================================================

    @app.get("/api/admin/calls")
    @admin_required
    def admin_get_calls():
        query = CallEntry.query
        status = request.args.get("status")
        call_type = request.args.get("callType")
        search = (request.args.get("search") or "").strip().lower()

        if status and status != "all":
            query = query.filter(CallEntry.call_status == status)
        if call_type and call_type != "all":
            query = query.filter(CallEntry.call_type == call_type)
        if search:
            query = query.filter(
                (CallEntry.caller_name.ilike(f"%{search}%")) |
                (CallEntry.phone.ilike(f"%{search}%")) |
                (CallEntry.call_number.ilike(f"%{search}%")) |
                (CallEntry.destination_name.ilike(f"%{search}%")) |
                (CallEntry.city.ilike(f"%{search}%"))
            )

        calls = query.order_by(CallEntry.id.desc()).all()
        return jsonify({
            "status": 1,
            "data": [c.to_dict() for c in calls],
            "total": len(calls)
        })

    @app.post("/api/admin/calls")
    @admin_required
    def admin_create_call():
        data = request.get_json(silent=True) or {}
        caller_name = (data.get("callerName") or data.get("caller_name") or "").strip()
        phone = (data.get("phone") or "").strip()

        if not caller_name or not phone:
            return jsonify({"status": 0, "message": "Caller name and phone number are required."}), 400

        call_number = (data.get("callNumber") or data.get("call_number") or "").strip()
        if not call_number:
            count = CallEntry.query.count() + 1
            call_number = f"CALL-{datetime.utcnow().year}-{count:03d}"

        call_date_raw = data.get("callDate") or data.get("call_date")
        call_date = None
        if call_date_raw:
            try:
                call_date = datetime.fromisoformat(str(call_date_raw).replace("Z", "+00:00"))
            except Exception:
                call_date = datetime.utcnow()
        else:
            call_date = datetime.utcnow()

        next_followup_raw = data.get("nextFollowupDate") or data.get("next_followup_date")
        next_followup = None
        if next_followup_raw:
            try:
                next_followup = datetime.fromisoformat(str(next_followup_raw).replace("Z", "+00:00"))
            except Exception:
                next_followup = None

        dest_id = data.get("destinationId") or data.get("destination_id")
        dest_name = (data.get("destinationName") or data.get("destination_name") or "").strip() or None
        if dest_id and not dest_name:
            d = Destination.query.get(dest_id)
            if d:
                dest_name = d.name

        entry = CallEntry(
            call_number=call_number,
            caller_name=caller_name,
            phone=phone,
            email=(data.get("email") or "").strip() or None,
            city=(data.get("city") or "").strip() or None,
            destination_id=dest_id or None,
            destination_name=dest_name,
            call_type=(data.get("callType") or data.get("call_type") or "Inbound").strip(),
            call_status=(data.get("callStatus") or data.get("call_status") or "New Lead").strip(),
            call_date=call_date,
            next_followup_date=next_followup,
            travel_date_preference=(data.get("travelDatePreference") or data.get("travel_date_preference") or "").strip() or None,
            pax_count=int(data.get("paxCount") or data.get("pax_count") or 2),
            budget=float(data["budget"]) if data.get("budget") is not None and str(data["budget"]).strip() else None,
            notes=(data.get("notes") or "").strip() or None,
            assigned_to=(data.get("assignedTo") or data.get("assigned_to") or "Sales Desk").strip(),
        )

        db.session.add(entry)
        db.session.commit()
        return jsonify({
            "status": 1,
            "message": "Call entry logged successfully",
            "data": entry.to_dict()
        }), 201

    @app.get("/api/admin/calls/<int:call_id>")
    @admin_required
    def admin_get_call_by_id(call_id):
        call = CallEntry.query.get_or_404(call_id)
        return jsonify({"status": 1, "data": call.to_dict()})

    @app.put("/api/admin/calls/<int:call_id>")
    @admin_required
    def admin_update_call(call_id):
        call = CallEntry.query.get_or_404(call_id)
        data = request.get_json(silent=True) or {}

        if "callerName" in data or "caller_name" in data:
            call.caller_name = (data.get("callerName") or data.get("caller_name") or "").strip()
        if "phone" in data:
            call.phone = data["phone"].strip()
        if "email" in data:
            call.email = (data.get("email") or "").strip() or None
        if "city" in data:
            call.city = (data.get("city") or "").strip() or None
        if "destinationId" in data or "destination_id" in data:
            call.destination_id = data.get("destinationId") or data.get("destination_id") or None
            if call.destination_id:
                d = Destination.query.get(call.destination_id)
                if d:
                    call.destination_name = d.name
        if "destinationName" in data or "destination_name" in data:
            call.destination_name = (data.get("destinationName") or data.get("destination_name") or "").strip() or call.destination_name
        if "callType" in data or "call_type" in data:
            call.call_type = (data.get("callType") or data.get("call_type") or "Inbound").strip()
        if "callStatus" in data or "call_status" in data:
            call.call_status = (data.get("callStatus") or data.get("call_status") or "New Lead").strip()
        if "travelDatePreference" in data or "travel_date_preference" in data:
            call.travel_date_preference = (data.get("travelDatePreference") or data.get("travel_date_preference") or "").strip() or None
        if "paxCount" in data or "pax_count" in data:
            call.pax_count = int(data.get("paxCount") or data.get("pax_count") or 2)
        if "budget" in data:
            call.budget = float(data["budget"]) if data.get("budget") is not None and str(data["budget"]).strip() else None
        if "notes" in data:
            call.notes = (data.get("notes") or "").strip() or None
        if "assignedTo" in data or "assigned_to" in data:
            call.assigned_to = (data.get("assignedTo") or data.get("assigned_to") or "Sales Desk").strip()

        next_followup_raw = data.get("nextFollowupDate") or data.get("next_followup_date")
        if next_followup_raw:
            try:
                call.next_followup_date = datetime.fromisoformat(str(next_followup_raw).replace("Z", "+00:00"))
            except Exception:
                pass

        db.session.commit()
        return jsonify({"status": 1, "message": "Call entry updated successfully", "data": call.to_dict()})

    @app.patch("/api/admin/calls/<int:call_id>/status")
    @admin_required
    def admin_patch_call_status(call_id):
        call = CallEntry.query.get_or_404(call_id)
        data = request.get_json(silent=True) or {}
        new_status = data.get("status") or data.get("callStatus")
        if not new_status:
            return jsonify({"status": 0, "message": "Status is required"}), 400
        call.call_status = new_status.strip()
        db.session.commit()
        return jsonify({"status": 1, "message": f"Status updated to '{call.call_status}'", "data": call.to_dict()})

    @app.delete("/api/admin/calls/<int:call_id>")
    @admin_required
    def admin_delete_call(call_id):
        call = CallEntry.query.get_or_404(call_id)
        db.session.delete(call)
        db.session.commit()
        return jsonify({"status": 1, "message": "Call entry deleted successfully"})


    # ============================================================
    # ---------- QUOTATION MASTER APIS ----------
    # ============================================================

    @app.get("/api/admin/quotations")
    @admin_required
    def admin_get_quotations():
        query = Quotation.query
        status = request.args.get("status")
        search = (request.args.get("search") or "").strip().lower()

        if status and status != "all":
            query = query.filter(Quotation.status == status)
        if search:
            query = query.filter(
                (Quotation.customer_name.ilike(f"%{search}%")) |
                (Quotation.customer_phone.ilike(f"%{search}%")) |
                (Quotation.quotation_no.ilike(f"%{search}%")) |
                (Quotation.package_name.ilike(f"%{search}%"))
            )

        quotes = query.order_by(Quotation.id.desc()).all()
        return jsonify({
            "status": 1,
            "data": [q.to_dict() for q in quotes],
            "total": len(quotes)
        })

    @app.post("/api/admin/quotations")
    @admin_required
    def admin_create_quotation():
        data = request.get_json(silent=True) or {}
        customer_name = (data.get("customerName") or data.get("customer_name") or "").strip()
        customer_phone = (data.get("customerPhone") or data.get("customer_phone") or "").strip()
        package_name = (data.get("packageName") or data.get("package_name") or "").strip()

        if not customer_name or not customer_phone or not package_name:
            return jsonify({"status": 0, "message": "Customer name, phone number, and package name are required."}), 400

        quotation_no = (data.get("quotationNo") or data.get("quotation_no") or "").strip()
        if not quotation_no:
            count = Quotation.query.count() + 1
            quotation_no = f"QUO-{datetime.utcnow().year}-{count:03d}"

        pax_count = int(data.get("paxCount") or data.get("pax_count") or 2)
        base_rate = float(data.get("basePricePerPerson") or data.get("base_price_per_person") or 0.0)
        total_base = base_rate * pax_count
        discount = float(data.get("discountAmount") or data.get("discount_amount") or 0.0)
        tax_pct = float(data.get("taxPercent") or data.get("tax_percent") or 5.0)
        taxable_amount = max(0.0, total_base - discount)
        tax_amount = round((taxable_amount * tax_pct) / 100.0, 2)
        grand_total = round(taxable_amount + tax_amount, 2)

        travel_date_raw = data.get("travelDate") or data.get("travel_date")
        travel_date = None
        if travel_date_raw:
            try:
                travel_date = datetime.strptime(str(travel_date_raw)[:10], "%Y-%m-%d").date()
            except Exception:
                travel_date = None

        valid_until_raw = data.get("validUntil") or data.get("valid_until")
        valid_until = None
        if valid_until_raw:
            try:
                valid_until = datetime.strptime(str(valid_until_raw)[:10], "%Y-%m-%d").date()
            except Exception:
                valid_until = None

        quote = Quotation(
            quotation_no=quotation_no,
            call_entry_id=data.get("callEntryId") or data.get("call_entry_id") or None,
            destination_id=data.get("destinationId") or data.get("destination_id") or None,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=(data.get("customerEmail") or data.get("customer_email") or "").strip() or None,
            customer_city=(data.get("customerCity") or data.get("customer_city") or "").strip() or None,
            package_name=package_name,
            duration_days=int(data.get("durationDays") or data.get("duration_days") or 5),
            travel_date=travel_date,
            pax_count=pax_count,
            hotel_category=(data.get("hotelCategory") or data.get("hotel_category") or "Deluxe (3-Star)").strip(),
            transport_type=(data.get("transportType") or data.get("transport_type") or "AC Innova / SUV").strip(),
            base_price_per_person=base_rate,
            total_base_amount=total_base,
            discount_amount=discount,
            tax_percent=tax_pct,
            tax_amount=tax_amount,
            grand_total=grand_total,
            inclusions=(data.get("inclusions") or "").strip() or None,
            exclusions=(data.get("exclusions") or "").strip() or None,
            terms_conditions=(data.get("termsConditions") or data.get("terms_conditions") or "").strip() or None,
            valid_until=valid_until,
            status=(data.get("status") or "Draft").strip(),
            created_by=(data.get("createdBy") or data.get("created_by") or "KaalYatri Desk").strip(),
        )

        db.session.add(quote)

        # If generated from a Call Entry, update call status
        if quote.call_entry_id:
            parent_call = CallEntry.query.get(quote.call_entry_id)
            if parent_call and parent_call.call_status not in ["Converted", "Quotation Sent"]:
                parent_call.call_status = "Quotation Sent"

        db.session.commit()
        return jsonify({
            "status": 1,
            "message": "Quotation generated successfully",
            "data": quote.to_dict()
        }), 201

    @app.get("/api/admin/quotations/<int:quote_id>")
    @admin_required
    def admin_get_quotation_by_id(quote_id):
        quote = Quotation.query.get_or_404(quote_id)
        return jsonify({"status": 1, "data": quote.to_dict()})

    @app.put("/api/admin/quotations/<int:quote_id>")
    @admin_required
    def admin_update_quotation(quote_id):
        quote = Quotation.query.get_or_404(quote_id)
        data = request.get_json(silent=True) or {}

        if "customerName" in data or "customer_name" in data:
            quote.customer_name = (data.get("customerName") or data.get("customer_name") or "").strip()
        if "customerPhone" in data or "customer_phone" in data:
            quote.customer_phone = (data.get("customerPhone") or data.get("customer_phone") or "").strip()
        if "customerEmail" in data or "customer_email" in data:
            quote.customer_email = (data.get("customerEmail") or data.get("customer_email") or "").strip() or None
        if "customerCity" in data or "customer_city" in data:
            quote.customer_city = (data.get("customerCity") or data.get("customer_city") or "").strip() or None
        if "packageName" in data or "package_name" in data:
            quote.package_name = (data.get("packageName") or data.get("package_name") or "").strip()
        if "durationDays" in data or "duration_days" in data:
            quote.duration_days = int(data.get("durationDays") or data.get("duration_days") or 5)
        if "destinationId" in data or "destination_id" in data:
            quote.destination_id = data.get("destinationId") or data.get("destination_id") or None
        if "hotelCategory" in data or "hotel_category" in data:
            quote.hotel_category = (data.get("hotelCategory") or data.get("hotel_category") or "Deluxe (3-Star)").strip()
        if "transportType" in data or "transport_type" in data:
            quote.transport_type = (data.get("transportType") or data.get("transport_type") or "AC Innova / SUV").strip()
        if "status" in data:
            quote.status = data["status"].strip()

        # Recalculate financial breakdown
        if "paxCount" in data or "pax_count" in data:
            quote.pax_count = int(data.get("paxCount") or data.get("pax_count") or quote.pax_count)
        if "basePricePerPerson" in data or "base_price_per_person" in data:
            quote.base_price_per_person = float(data.get("basePricePerPerson") or data.get("base_price_per_person") or quote.base_price_per_person)
        if "discountAmount" in data or "discount_amount" in data:
            quote.discount_amount = float(data.get("discountAmount") or data.get("discount_amount") or 0.0)
        if "taxPercent" in data or "tax_percent" in data:
            quote.tax_percent = float(data.get("taxPercent") or data.get("tax_percent") or 5.0)

        quote.total_base_amount = quote.base_price_per_person * quote.pax_count
        taxable_amt = max(0.0, quote.total_base_amount - quote.discount_amount)
        quote.tax_amount = round((taxable_amt * quote.tax_percent) / 100.0, 2)
        quote.grand_total = round(taxable_amt + quote.tax_amount, 2)

        if "inclusions" in data:
            quote.inclusions = (data.get("inclusions") or "").strip() or None
        if "exclusions" in data:
            quote.exclusions = (data.get("exclusions") or "").strip() or None
        if "termsConditions" in data or "terms_conditions" in data:
            quote.terms_conditions = (data.get("termsConditions") or data.get("terms_conditions") or "").strip() or None

        travel_date_raw = data.get("travelDate") or data.get("travel_date")
        if travel_date_raw:
            try:
                quote.travel_date = datetime.strptime(str(travel_date_raw)[:10], "%Y-%m-%d").date()
            except Exception:
                pass

        valid_until_raw = data.get("validUntil") or data.get("valid_until")
        if valid_until_raw:
            try:
                quote.valid_until = datetime.strptime(str(valid_until_raw)[:10], "%Y-%m-%d").date()
            except Exception:
                pass

        db.session.commit()
        return jsonify({"status": 1, "message": "Quotation updated successfully", "data": quote.to_dict()})

    @app.patch("/api/admin/quotations/<int:quote_id>/status")
    @admin_required
    def admin_patch_quotation_status(quote_id):
        quote = Quotation.query.get_or_404(quote_id)
        data = request.get_json(silent=True) or {}
        new_status = data.get("status")
        if not new_status:
            return jsonify({"status": 0, "message": "Status is required"}), 400
        quote.status = new_status.strip()
        db.session.commit()
        return jsonify({"status": 1, "message": f"Quotation status updated to '{quote.status}'", "data": quote.to_dict()})

    @app.delete("/api/admin/quotations/<int:quote_id>")
    @admin_required
    def admin_delete_quotation(quote_id):
        quote = Quotation.query.get_or_404(quote_id)
        db.session.delete(quote)
        db.session.commit()
        return jsonify({"status": 1, "message": "Quotation deleted successfully"})

    @app.post("/api/admin/quotations/<int:quote_id>/convert-to-booking")
    @admin_required
    def admin_convert_quotation_to_booking(quote_id):
        quote = db.get_or_404(Quotation, quote_id)
        if not quote.destination_id:
            return jsonify({"status": 0, "message": "Link this quotation to a tour package before converting it."}), 400
        if not quote.travel_date:
            return jsonify({"status": 0, "message": "Add a travel date to this quotation before converting it."}), 400
        if not quote.customer_email:
            return jsonify({"status": 0, "message": "Add the customer's email to this quotation before converting it."}), 400

        # Staff run this after agreeing the quote with the customer, so it is a real confirmation.
        booking = Booking(
            destination_id=quote.destination_id,
            full_name=quote.customer_name,
            email=quote.customer_email,
            phone=quote.customer_phone,
            adults=quote.pax_count,
            travelers=quote.pax_count,
            travel_date=quote.travel_date,
            notes=f"Converted from Quotation {quote.quotation_no} ({quote.package_name}). Grand Total: INR {quote.grand_total:,.2f}",
            status="confirmed",
        )
        db.session.add(booking)
        quote.status = "Converted to Booking"
        db.session.commit()

        return jsonify({
            "status": 1,
            "message": f"Quotation {quote.quotation_no} successfully converted to Booking #{booking.id}!",
            "data": {
                "booking": booking.to_dict(),
                "quotation": quote.to_dict()
            }
        }), 201

    # ---------- Itinerary PDF Converter & KaalYatri Template Utility ----------
    @app.post("/api/admin/itinerary/parse-pdf")
    @admin_required
    def admin_parse_itinerary_pdf():
        if "file" not in request.files:
            return jsonify({"status": 0, "message": "No PDF file attached to request."}), 400

        pdf_file = request.files["file"]
        if not pdf_file.filename:
            return jsonify({"status": 0, "message": "Uploaded file has no filename."}), 400

        ext = pdf_file.filename.rsplit(".", 1)[-1].lower() if "." in pdf_file.filename else ""
        if ext != "pdf":
            return jsonify({"status": 0, "message": f"Invalid format '{ext}'. Only .pdf files are supported."}), 400

        try:
            file_bytes = pdf_file.read()
            if not file_bytes:
                return jsonify({"status": 0, "message": "The uploaded PDF file is empty."}), 400

            extracted = extract_text_from_pdf(file_bytes)
            if not extracted["rawText"].strip():
                return jsonify({
                    "status": 0,
                    "message": "Unable to extract text from this PDF. It may be a scanned image-only PDF without embedded text layers."
                }), 422

            parsed = parse_itinerary_complete(
                raw_text=extracted["rawText"],
                filename=secure_filename(pdf_file.filename),
                page_count=extracted["pageCount"]
            )
            parsed["pages"] = extracted["pages"]
            return jsonify({"status": 1, "data": parsed})

        except Exception:
            app.logger.exception("Could not parse uploaded itinerary PDF")
            return jsonify({"status": 0, "message": "That PDF could not be read. Please check the file and try again."}), 422

    @app.post("/api/admin/itinerary/parse-text")
    @admin_required
    def admin_parse_itinerary_text():
        data = request.get_json(silent=True) or {}
        text = (data.get("text") or "").strip()
        filename = (data.get("fileName") or "pasted-itinerary.txt").strip()

        if not text:
            return jsonify({"status": 0, "message": "No text provided to parse."}), 400

        try:
            parsed = parse_itinerary_complete(
                raw_text=text,
                filename=filename,
                page_count=max(1, len(text) // 1500)
            )
            return jsonify({"status": 1, "data": parsed})
        except Exception:
            app.logger.exception("Could not parse pasted itinerary text")
            return jsonify({"status": 0, "message": "That text could not be read as an itinerary."}), 422

    @app.post("/api/admin/itinerary/save-to-destination")
    @admin_required
    def admin_save_itinerary_to_destination():
        data = request.get_json(silent=True) or {}
        destination_id = data.get("destinationId")
        title = (data.get("title") or "KaalYatri Tour").strip()
        duration_days = int(data.get("durationDays") or 5)
        price_inr = float(data.get("priceEstimate") or 14999)
        days = data.get("days") or []

        try:
            target_dest = None
            if destination_id and str(destination_id) != "0" and str(destination_id) != "new":
                target_dest = Destination.query.get(int(destination_id))

            if not target_dest:
                # Create a new Destination in Destination Master
                highlights_list = data.get("highlights") or []
                highlights_str = "|".join([str(h).strip() for h in highlights_list if h])

                target_dest = Destination(
                    name=title,
                    era=(data.get("era") or "Timeless Vedic & Heritage").strip(),
                    year_label=(data.get("yearLabel") or f"{duration_days}D Expedition").strip(),
                    short_description=(data.get("subtitle") or title)[:255].strip(),
                    description=(data.get("overview") or data.get("subtitle") or title).strip(),
                    price_inr=price_inr,
                    duration_days=duration_days,
                    difficulty=(data.get("difficulty") or "Moderate").strip(),
                    image_emoji="📜",
                    image_url=None,
                    location=(data.get("route") or "India").strip()[:100],
                    category=(data.get("category") or "heritage").strip(),
                    highlights=highlights_str,
                    is_featured=False
                )
                db.session.add(target_dest)
                db.session.flush()

            # Now save or overwrite TourItinerary items
            # Delete existing itineraries for this destination if replace requested
            existing_days = TourItinerary.query.filter_by(destination_id=target_dest.id).count()
            if existing_days:
                if not data.get("overwriteExisting"):
                    db.session.rollback()
                    return jsonify({
                        "status": 0,
                        "message": f"This package already has {existing_days} itinerary day(s). Choose to replace them to continue.",
                    }), 409
                for old_day in TourItinerary.query.filter_by(destination_id=target_dest.id).all():
                    db.session.delete(old_day)
                db.session.flush()

            saved_items = []
            for d in days:
                itin = TourItinerary(
                    destination_id=target_dest.id,
                    day_number=int(d.get("day_number") or 1),
                    title=(d.get("title") or f"Day {d.get('day_number')}").strip(),
                    description=(d.get("description") or "").strip(),
                    activity_type=(d.get("meals") or "Sightseeing & Exploration").strip()
                )
                db.session.add(itin)
                saved_items.append(itin)

            db.session.commit()
            return jsonify({
                "status": 1,
                "message": f"Successfully saved {len(saved_items)} day(s) to destination '{target_dest.name}' (ID: #{target_dest.id})!",
                "data": {
                    "destination": target_dest.to_dict(),
                    "itinerariesCount": len(saved_items)
                }
            }), 201

        except Exception:
            db.session.rollback()
            app.logger.exception("Could not save parsed itinerary")
            return jsonify({"status": 0, "message": "The itinerary could not be saved. Please check the details and try again."}), 500


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=Config.DEBUG)
