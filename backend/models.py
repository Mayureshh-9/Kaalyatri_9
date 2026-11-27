from datetime import date, datetime, timedelta
from decimal import Decimal

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import case, event, func, select
from sqlalchemy.orm import column_property

from utils import booking_reference, clean_media, slugify

db = SQLAlchemy()

TOUR_TYPES = ("domestic", "international")
AVAILABILITY_STATES = ("available", "on_request", "sold_out")
BOOKING_STATUSES = ("pending", "contacted", "confirmed", "completed", "cancelled")
# Online payments use paid/failed/created/refunded. Older offline records use Completed or Received.
PAYMENT_STATUSES = ("unpaid", "pending", "paid", "failed", "refunded")
MONEY_RECEIVED = ("paid", "Completed", "Received")
# A refunded payment was still money received, so it still counts towards the booking.
RECEIVED_STATUSES = MONEY_RECEIVED + ("refunded",)
ENQUIRY_STATUSES = ("new", "in_progress", "resolved", "closed")
USER_ROLES = ("admin", "editor", "sales")


class TravelRegion(db.Model):
    """A place customers browse by, such as Rajasthan or Bali. It has many tour packages."""
    __tablename__ = "travel_regions"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(150), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    tour_type = db.Column(db.String(20), nullable=False, default="domestic")
    country = db.Column(db.String(100), nullable=False, default="India")
    tagline = db.Column(db.String(255))
    description = db.Column(db.Text)
    image_url = db.Column(db.String(500))
    best_time = db.Column(db.String(150))
    ideal_duration = db.Column(db.String(100))
    highlights = db.Column(db.JSON, nullable=False, default=list)
    travel_info = db.Column(db.Text)
    is_featured = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    display_order = db.Column(db.Integer, nullable=False, default=0)
    meta_title = db.Column(db.String(200))
    meta_description = db.Column(db.String(320))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    image_credit = db.Column(db.String(300))
    image_source_url = db.Column(db.String(500))

    def to_dict(self):
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "imageCredit": self.image_credit,
            "imageSourceUrl": self.image_source_url,
            "tourType": self.tour_type,
            "country": self.country,
            "tagline": self.tagline,
            "description": self.description,
            "imageUrl": clean_media(self.image_url),
            "bestTime": self.best_time,
            "idealDuration": self.ideal_duration,
            "highlights": self.highlights or [],
            "travelInfo": self.travel_info,
            "isFeatured": self.is_featured,
            "isActive": self.is_active,
            "displayOrder": self.display_order,
            "metaTitle": self.meta_title,
            "metaDescription": self.meta_description,
            "packageCount": self.package_count or 0,
            "startingPrice": float(self.starting_price) if self.starting_price is not None else None,
        }


class Destination(db.Model):
    __tablename__ = "destinations"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    era = db.Column(db.String(100), nullable=False)
    year_label = db.Column(db.String(50), nullable=False)
    short_description = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price_inr = db.Column(db.Numeric(12, 2), nullable=False)
    duration_days = db.Column(db.Integer, nullable=False, default=7)
    difficulty = db.Column(db.String(50), default="Moderate")
    image_emoji = db.Column(db.String(20), default="🌍")
    image_url = db.Column(db.String(500), nullable=True)
    location = db.Column(db.String(100), default="India")
    category = db.Column(db.String(50), default="heritage")
    rating = db.Column(db.Numeric(3, 1), default=4.8)
    accent_color = db.Column(db.String(20), default="#f5c542")
    highlights = db.Column(db.Text)
    is_featured = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    region_id = db.Column(db.Integer, db.ForeignKey("travel_regions.id", ondelete="SET NULL"), nullable=True, index=True)
    tour_type = db.Column(db.String(20), nullable=False, default="domestic")
    inclusions = db.Column(db.JSON, nullable=False, default=list)
    exclusions = db.Column(db.JSON, nullable=False, default=list)
    availability = db.Column(db.String(20), nullable=False, default="available")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    price_note = db.Column(db.String(150))
    meta_title = db.Column(db.String(200))
    meta_description = db.Column(db.String(320))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    image_credit = db.Column(db.String(300))
    image_source_url = db.Column(db.String(500))

    region = db.relationship("TravelRegion", backref="packages", lazy="joined")

    def to_dict(self):
        return {
            "id": self.id,
            "slug": self.slug,
            "regionId": self.region_id,
            "regionName": self.region.name if self.region else None,
            "regionSlug": self.region.slug if self.region else None,
            "imageCredit": self.image_credit,
            "imageSourceUrl": self.image_source_url,
            "tourType": self.tour_type,
            "availability": self.availability,
            "isActive": self.is_active,
            "priceNote": self.price_note,
            "inclusions": self.inclusions or [],
            "exclusions": self.exclusions or [],
            "metaTitle": self.meta_title,
            "metaDescription": self.meta_description,
            "reviewCount": self.review_count or 0,
            "reviewAverage": round(float(self.review_average), 1) if self.review_average else None,
            "name": self.name,
            "era": self.era,
            "yearLabel": self.year_label,
            "shortDescription": self.short_description,
            "description": self.description,
            "priceInr": float(self.price_inr),
            "durationDays": self.duration_days,
            "difficulty": self.difficulty,
            "imageEmoji": self.image_emoji,
            "imageUrl": clean_media(self.image_url),
            "location": self.location or "India",
            "category": self.category or "heritage",
            "rating": float(self.rating) if self.rating else 4.8,
            "accentColor": self.accent_color,
            "highlights": (self.highlights or "").split("|") if self.highlights else [],
            "isFeatured": self.is_featured,
            "itineraryCount": self.itinerary_count or 0,
        }

class User(db.Model):
    __tablename__ = "users"
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30))
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    role = db.Column(db.String(20), nullable=False, default="admin")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "fullName": self.full_name,
            "phone": self.phone,
            "isAdmin": self.is_admin,
            "role": self.role,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }

class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(30))
    subject = db.Column(db.String(200))
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default="new")
    enquiry_type = db.Column(db.String(30), nullable=False, default="general")
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id", ondelete="SET NULL"), nullable=True)
    admin_notes = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    destination = db.relationship("Destination", backref="enquiries")

    def to_dict(self):
        return {
            "id": self.id,
            "status": self.status,
            "enquiryType": self.enquiry_type,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else None,
            "adminNotes": self.admin_notes,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "subject": self.subject,
            "message": self.message,
            "isRead": self.is_read,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }

class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id"), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    travelers = db.Column(db.Integer, nullable=False, default=1)
    travel_date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text)
    status = db.Column(db.String(30), default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reference = db.Column(db.String(20), unique=True, nullable=False, default=booking_reference)
    departure_id = db.Column(db.Integer, db.ForeignKey("package_departures.id", ondelete="SET NULL"), nullable=True, index=True)
    adults = db.Column(db.Integer)
    children = db.Column(db.Integer, nullable=False, default=0)
    admin_notes = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # Online payment. The amount is worked out on the server when the booking is made.
    total_amount = db.Column(db.Numeric(12, 2))
    payment_status = db.Column(db.String(20), nullable=False, default="unpaid", index=True)
    # Set by the browser when the visitor starts a booking, so a double click cannot create two bookings.
    client_request_id = db.Column(db.String(64), unique=True, nullable=True)

    destination = db.relationship("Destination", backref="bookings")
    departure = db.relationship("PackageDeparture", backref="bookings")

    def amount_paid(self):
        return sum(
            (p.amount - (p.refunded_amount or Decimal("0")) for p in self.payments if p.status in RECEIVED_STATUSES),
            Decimal("0"),
        )

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "totalAmount": float(self.total_amount) if self.total_amount is not None else None,
            "paymentStatus": self.payment_status,
            "amountPaid": float(self.amount_paid()),
            "payments": [p.to_dict() for p in sorted(self.payments, key=lambda p: p.id)],
            "departureId": self.departure_id,
            "adults": self.adults if self.adults is not None else self.travelers,
            "children": self.children or 0,
            "adminNotes": self.admin_notes,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
            "destinationSlug": self.destination.slug if self.destination else None,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else None,
            "fullName": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "travelers": self.travelers,
            "travelDate": self.travel_date.isoformat() if self.travel_date else None,
            "notes": self.notes,
            "status": self.status,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }

class NewsletterSubscriber(db.Model):
    __tablename__ = "newsletter_subscribers"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }

class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    user_name = db.Column(db.String(100), default="Traveller")
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=False)
    created_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_approved = db.Column(db.Boolean, nullable=False, default=False)

    destination = db.relationship("Destination", backref="reviews")

    def to_dict(self):
        return {
            "id": self.id,
            "destination_id": self.destination_id,
            "user_id": self.user_id,
            "user_name": self.user_name,
            "rating": self.rating,
            "comment": self.comment,
            "created_date": self.created_date.isoformat() if self.created_date else None,
            "isApproved": self.is_approved,
            "destinationName": self.destination.name if self.destination else None,
        }

class TourItinerary(db.Model):
    __tablename__ = "tour_itineraries"

    id = db.Column(db.Integer, primary_key=True)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id"), nullable=False)
    day_number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    activity_type = db.Column(db.String(50), default="Exploration")
    spots = db.Column(db.Text, nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    meals = db.Column(db.String(150), nullable=True)
    stay = db.Column(db.String(150), nullable=True)
    timing = db.Column(db.String(100), nullable=True)

    destination = db.relationship("Destination", backref=db.backref("itineraries", cascade="all, delete-orphan", order_by="TourItinerary.day_number.asc()"))
    spots_rel = db.relationship(
        "ItinerarySpot",
        backref=db.backref("itinerary", lazy="joined"),
        cascade="all, delete-orphan",
        order_by="ItinerarySpot.display_order.asc()",
        lazy="joined"
    )

    def to_dict(self):
        # Structured spots with images
        if self.spots_rel and len(self.spots_rel) > 0:
            spot_objects = [s.to_dict() for s in self.spots_rel]
            spot_names = [s.name for s in self.spots_rel]
        else:
            spot_names = [s.strip() for s in (self.spots or "").split("|") if s.strip()]
            spot_objects = [
                {
                    "id": idx + 1,
                    "itineraryId": self.id,
                    "name": name,
                    "description": "",
                    "imageUrl": clean_media(self.image_url) or "",
                    "image_url": clean_media(self.image_url) or "",
                    "activityTag": self.activity_type or "Exploration",
                    "bestTime": self.timing or "",
                    "displayOrder": idx
                }
                for idx, name in enumerate(spot_names)
            ]

        return {
            "id": self.id,
            "destination_id": self.destination_id,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else None,
            "day_number": self.day_number,
            "dayNumber": self.day_number,
            "title": self.title,
            "description": self.description,
            "activity_type": self.activity_type or "Exploration",
            "activityType": self.activity_type or "Exploration",
            "spots": spot_objects,
            "spotsCount": len(self.spots_rel) if self.spots_rel else len(spot_names),
            "spot_names": spot_names,
            "spotNames": spot_names,
            "image_url": clean_media(self.image_url),
            "imageUrl": clean_media(self.image_url),
            "meals": self.meals or "",
            "stay": self.stay or "",
            "timing": self.timing or "",
        }


class ItinerarySpot(db.Model):
    __tablename__ = "itinerary_spots"
    __table_args__ = (db.Index("idx_itinerary_spots_itin", "itinerary_id"),)

    id = db.Column(db.Integer, primary_key=True)
    itinerary_id = db.Column(db.Integer, db.ForeignKey("tour_itineraries.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    activity_tag = db.Column(db.String(80), nullable=True)
    best_time = db.Column(db.String(80), nullable=True)
    display_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    image_credit = db.Column(db.String(300), nullable=True)
    image_source_url = db.Column(db.String(500), nullable=True)

    def to_dict(self):
        itin = getattr(self, "itinerary", None) or getattr(self, "itinerary_ref", None)
        dest = itin.destination if itin else None
        return {
            "id": self.id,
            "itinerary_id": self.itinerary_id,
            "itineraryId": self.itinerary_id,
            "day_number": itin.day_number if itin else None,
            "dayNumber": itin.day_number if itin else None,
            "day_title": itin.title if itin else None,
            "dayTitle": itin.title if itin else None,
            "destination_id": itin.destination_id if itin else None,
            "destinationId": itin.destination_id if itin else None,
            "destination_name": dest.name if dest else None,
            "destinationName": dest.name if dest else None,
            "name": self.name,
            "description": self.description or "",
            "image_url": clean_media(self.image_url) or "",
            "imageUrl": clean_media(self.image_url) or "",
            "imageCredit": self.image_credit or "",
            "imageSourceUrl": self.image_source_url or "",
            "activity_tag": self.activity_tag or "",
            "activityTag": self.activity_tag or "",
            "best_time": self.best_time or "",
            "bestTime": self.best_time or "",
            "display_order": self.display_order,
            "displayOrder": self.display_order,
        }



class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.String(50), default="Completed")
    transaction_id = db.Column(db.String(100), nullable=False)
    payment_method = db.Column(db.String(50), default="Offline")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Razorpay. Offline records leave these empty.
    currency = db.Column(db.String(3), nullable=False, default="INR")
    razorpay_order_id = db.Column(db.String(64), unique=True, nullable=True)
    razorpay_payment_id = db.Column(db.String(64), unique=True, nullable=True)
    # True only after the signature or the Razorpay API has confirmed the payment.
    verified = db.Column(db.Boolean, nullable=False, default=False)
    failure_reason = db.Column(db.String(500))
    refund_id = db.Column(db.String(64))
    refunded_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    booking = db.relationship("Booking", backref="payments")

    def to_dict(self):
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "amount": float(self.amount),
            "currency": self.currency,
            "status": self.status,
            "transaction_id": self.transaction_id,
            "payment_method": self.payment_method,
            "razorpayOrderId": self.razorpay_order_id,
            "razorpayPaymentId": self.razorpay_payment_id,
            "verified": self.verified,
            "failureReason": self.failure_reason,
            "refundId": self.refund_id,
            "refundedAmount": float(self.refunded_amount or 0),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PaymentEvent(db.Model):
    """Every webhook we accept, once. Razorpay can deliver the same event more than once."""
    __tablename__ = "payment_events"

    id = db.Column(db.Integer, primary_key=True)
    event_key = db.Column(db.String(128), unique=True, nullable=False)
    event_type = db.Column(db.String(60), nullable=False)
    received_at = db.Column(db.DateTime, default=datetime.utcnow)

class TourCategory(db.Model):
    __tablename__ = "tour_categories"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    icon = db.Column(db.String(30), default="🧭")
    description = db.Column(db.String(255))
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "icon": self.icon,
            "description": self.description,
            "displayOrder": self.display_order,
            "isActive": self.is_active,
        }

class HeroBanner(db.Model):
    __tablename__ = "hero_banners"

    id = db.Column(db.Integer, primary_key=True)
    badge_text = db.Column(db.String(100), default="DISCOVER INCREDIBLE INDIA")
    title = db.Column(db.String(150), nullable=False)
    title_highlight = db.Column(db.String(150), nullable=False)
    subtitle = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(500), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id"), nullable=True)
    cta_text = db.Column(db.String(50), default="Explore Package")
    cta_link = db.Column(db.String(150), default="/destinations")
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "badgeText": self.badge_text,
            "title": self.title,
            "titleHighlight": self.title_highlight,
            "subtitle": self.subtitle,
            "imageUrl": clean_media(self.image_url),
            "destinationId": self.destination_id,
            "ctaText": self.cta_text,
            "ctaLink": self.cta_link,
            "displayOrder": self.display_order,
            "isActive": self.is_active,
        }

class PlatformFeature(db.Model):
    __tablename__ = "platform_features"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    icon_type = db.Column(db.String(50), default="shield")
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "text": self.description,
            "iconType": self.icon_type,
            "displayOrder": self.display_order,
            "isActive": self.is_active,
        }

class Testimonial(db.Model):
    __tablename__ = "testimonials"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    quote = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5)
    tour_name = db.Column(db.String(150), nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "city": self.city,
            "quote": self.quote,
            "rating": self.rating,
            "tourName": self.tour_name,
            "avatarUrl": clean_media(self.avatar_url),
            "displayOrder": self.display_order,
            "isActive": self.is_active,
        }

class Faq(db.Model):
    __tablename__ = "faqs"

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(255), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), default="general")
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "q": self.question,
            "a": self.answer,
            "category": self.category,
            "displayOrder": self.display_order,
            "isActive": self.is_active,
            "open": False,
        }

class GalleryImage(db.Model):
    __tablename__ = "gallery_images"

    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String(150), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    location = db.Column(db.String(100), nullable=True)
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "label": self.label,
            "url": clean_media(self.url),
            "location": self.location,
            "displayOrder": self.display_order,
            "isActive": self.is_active,
        }

class TravelDocument(db.Model):
    __tablename__ = "travel_documents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    document_type = db.Column(db.String(80), default="Tour Voucher")
    description = db.Column(db.Text, nullable=True)
    file_url = db.Column(db.String(500), nullable=False)
    file_name = db.Column(db.String(150), nullable=False)
    file_size_kb = db.Column(db.Integer, default=0)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id"), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    destination = db.relationship("Destination", backref="documents")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "documentType": self.document_type,
            "description": self.description,
            "fileUrl": self.file_url,
            "fileName": self.file_name,
            "fileSizeKb": self.file_size_kb,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else None,
            "isActive": self.is_active,
            "uploadedAt": self.uploaded_at.isoformat() if self.uploaded_at else None,
        }

class SiteSetting(db.Model):
    __tablename__ = "site_settings"

    key = db.Column(db.String(50), primary_key=True)
    data = db.Column(db.JSON, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "key": self.key,
            "data": self.data,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }

class CallEntry(db.Model):
    __tablename__ = "call_entries"

    id = db.Column(db.Integer, primary_key=True)
    call_number = db.Column(db.String(50), unique=True, nullable=False)
    caller_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(150), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id"), nullable=True)
    destination_name = db.Column(db.String(200), nullable=True)
    call_type = db.Column(db.String(50), default="Inbound")
    call_status = db.Column(db.String(50), default="New Lead")
    call_date = db.Column(db.DateTime, default=datetime.utcnow)
    next_followup_date = db.Column(db.DateTime, nullable=True)
    travel_date_preference = db.Column(db.String(100), nullable=True)
    pax_count = db.Column(db.Integer, default=2)
    budget = db.Column(db.Float, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    assigned_to = db.Column(db.String(100), default="Sales Desk")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    destination = db.relationship("Destination", backref="call_entries")

    def to_dict(self):
        return {
            "id": self.id,
            "callNumber": self.call_number,
            "callerName": self.caller_name,
            "phone": self.phone,
            "email": self.email,
            "city": self.city,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else (self.destination_name or "Custom Tour"),
            "callType": self.call_type,
            "callStatus": self.call_status,
            "callDate": self.call_date.isoformat() if self.call_date else None,
            "nextFollowupDate": self.next_followup_date.isoformat() if self.next_followup_date else None,
            "travelDatePreference": self.travel_date_preference,
            "paxCount": self.pax_count,
            "budget": self.budget,
            "notes": self.notes,
            "assignedTo": self.assigned_to,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }

class Quotation(db.Model):
    __tablename__ = "quotations"

    id = db.Column(db.Integer, primary_key=True)
    quotation_no = db.Column(db.String(50), unique=True, nullable=False)
    call_entry_id = db.Column(db.Integer, db.ForeignKey("call_entries.id"), nullable=True)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id"), nullable=True)
    
    # Customer Details
    customer_name = db.Column(db.String(120), nullable=False)
    customer_phone = db.Column(db.String(30), nullable=False)
    customer_email = db.Column(db.String(150), nullable=True)
    customer_city = db.Column(db.String(100), nullable=True)
    
    # Tour Package Specifics
    package_name = db.Column(db.String(200), nullable=False)
    duration_days = db.Column(db.Integer, default=5)
    travel_date = db.Column(db.Date, nullable=True)
    pax_count = db.Column(db.Integer, default=2)
    hotel_category = db.Column(db.String(50), default="Deluxe (3-Star)")
    transport_type = db.Column(db.String(100), default="AC Innova / SUV")
    
    # Cost & Calculation Schema
    base_price_per_person = db.Column(db.Float, nullable=False, default=0.0)
    total_base_amount = db.Column(db.Float, nullable=False, default=0.0)
    discount_amount = db.Column(db.Float, default=0.0)
    tax_percent = db.Column(db.Float, default=5.0)
    tax_amount = db.Column(db.Float, default=0.0)
    grand_total = db.Column(db.Float, nullable=False, default=0.0)
    
    # Inclusions, Exclusions & Validity
    inclusions = db.Column(db.Text, nullable=True)
    exclusions = db.Column(db.Text, nullable=True)
    terms_conditions = db.Column(db.Text, nullable=True)
    valid_until = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(50), default="Draft")
    created_by = db.Column(db.String(100), default="KaalYatri Desk")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    call_entry = db.relationship("CallEntry", backref="quotations")
    destination = db.relationship("Destination", backref="quotations")

    def to_dict(self):
        return {
            "id": self.id,
            "quotationNo": self.quotation_no,
            "callEntryId": self.call_entry_id,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else self.package_name,
            "customerName": self.customer_name,
            "customerPhone": self.customer_phone,
            "customerEmail": self.customer_email,
            "customerCity": self.customer_city,
            "packageName": self.package_name,
            "durationDays": self.duration_days,
            "travelDate": self.travel_date.isoformat() if self.travel_date else None,
            "paxCount": self.pax_count,
            "hotelCategory": self.hotel_category,
            "transportType": self.transport_type,
            "basePricePerPerson": self.base_price_per_person,
            "totalBaseAmount": self.total_base_amount,
            "discountAmount": self.discount_amount,
            "taxPercent": self.tax_percent,
            "taxAmount": self.tax_amount,
            "grandTotal": self.grand_total,
            "inclusions": self.inclusions,
            "exclusions": self.exclusions,
            "termsConditions": self.terms_conditions,
            "validUntil": self.valid_until.isoformat() if self.valid_until else None,
            "status": self.status,
            "createdBy": self.created_by,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


class PackageDeparture(db.Model):
    """A scheduled date for a package. Packages without any accept a preferred date instead."""
    __tablename__ = "package_departures"

    id = db.Column(db.Integer, primary_key=True)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False, index=True)
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date)
    price_inr = db.Column(db.Numeric(12, 2))
    seats_total = db.Column(db.Integer)
    status = db.Column(db.String(20), nullable=False, default="open")
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    destination = db.relationship(
        "Destination",
        backref=db.backref("departures", cascade="all, delete-orphan", passive_deletes=True, order_by="PackageDeparture.start_date.asc()"),
    )

    @property
    def seats_left(self):
        if self.seats_total is None:
            return None
        return max(0, self.seats_total - (self.seats_confirmed or 0))

    @property
    def is_bookable(self):
        if self.status != "open" or self.start_date <= date.today():
            return False
        return self.seats_left is None or self.seats_left > 0

    def to_dict(self):
        end = self.end_date
        if not end and self.destination and self.destination.duration_days:
            end = self.start_date + timedelta(days=self.destination.duration_days - 1)
        return {
            "id": self.id,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else None,
            "startDate": self.start_date.isoformat(),
            "endDate": end.isoformat() if end else None,
            "priceInr": float(self.price_inr) if self.price_inr is not None else None,
            "seatsTotal": self.seats_total,
            "seatsConfirmed": self.seats_confirmed or 0,
            "seatsLeft": self.seats_left,
            "status": self.status,
            "isBookable": self.is_bookable,
            "notes": self.notes,
        }


class PackageImage(db.Model):
    __tablename__ = "package_images"

    id = db.Column(db.Integer, primary_key=True)
    destination_id = db.Column(db.Integer, db.ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False, index=True)
    url = db.Column(db.String(500), nullable=False)
    caption = db.Column(db.String(200))
    display_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    destination = db.relationship(
        "Destination",
        backref=db.backref("images", cascade="all, delete-orphan", passive_deletes=True, order_by="PackageImage.display_order.asc()"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "destinationId": self.destination_id,
            "destinationName": self.destination.name if self.destination else None,
            "url": clean_media(self.url),
            "caption": self.caption,
            "displayOrder": self.display_order,
        }


# Computed per row in the same SELECT, which avoids one extra query per package on list pages.
Destination.itinerary_count = column_property(
    select(func.count(TourItinerary.id)).where(TourItinerary.destination_id == Destination.id).correlate_except(TourItinerary).scalar_subquery()
)
Destination.review_count = column_property(
    select(func.count(Review.id)).where(Review.destination_id == Destination.id, Review.is_approved.is_(True)).correlate_except(Review).scalar_subquery()
)
Destination.review_average = column_property(
    select(func.avg(Review.rating)).where(Review.destination_id == Destination.id, Review.is_approved.is_(True)).correlate_except(Review).scalar_subquery()
)
TravelRegion.package_count = column_property(
    select(func.count(Destination.id)).where(Destination.region_id == TravelRegion.id, Destination.is_active.is_(True)).correlate_except(Destination).scalar_subquery()
)
TravelRegion.starting_price = column_property(
    select(func.min(Destination.price_inr)).where(Destination.region_id == TravelRegion.id, Destination.is_active.is_(True)).correlate_except(Destination).scalar_subquery()
)
PackageDeparture.seats_confirmed = column_property(
    select(func.coalesce(func.sum(case((Booking.status.in_(("confirmed", "completed")), Booking.travelers), else_=0)), 0))
    .where(Booking.departure_id == PackageDeparture.id)
    .correlate_except(Booking)
    .scalar_subquery()
)


def _unique_slug(connection, table, base):
    slug = base
    suffix = 2
    while connection.execute(select(table.c.id).where(table.c.slug == slug)).first() is not None:
        slug = f"{base}-{suffix}"
        suffix += 1
    return slug


@event.listens_for(Destination, "before_insert")
def _destination_slug(_mapper, connection, target):
    target.slug = _unique_slug(connection, Destination.__table__, slugify(target.slug or target.name))


@event.listens_for(TravelRegion, "before_insert")
def _region_slug(_mapper, connection, target):
    target.slug = _unique_slug(connection, TravelRegion.__table__, slugify(target.slug or target.name))


def _clear_stale_credit(target):
    """A credit belongs to one photo. When staff choose another photo without a new credit, drop the old one."""
    from sqlalchemy import inspect as sa_inspect

    state = sa_inspect(target)
    if state.attrs.image_url.history.has_changes() and not state.attrs.image_credit.history.has_changes():
        target.image_credit = None
        target.image_source_url = None


for _model in (Destination, TravelRegion, ItinerarySpot):
    event.listen(_model, "before_update", lambda _mapper, _connection, target: _clear_stale_credit(target))
