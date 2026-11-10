"""Travel platform: regions, departures, galleries and booking/enquiry workflow.

Additive only. This revision creates new tables, adds new columns and fills them
from existing rows. It does not drop, rename or overwrite any existing column or row.

Revision ID: 0002_travel_platform
Revises: 0001_baseline
"""
import json
import re
import secrets
from datetime import datetime

import sqlalchemy as sa
from alembic import op

revision = "0002_travel_platform"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

REFERENCE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"

# Short, factual starter copy. Everything here is editable in the admin panel.
REGION_COPY = {
    "Uttarakhand": ("The Devbhoomi of the Himalayas", "Home to Kedarnath, Badrinath, Gangotri and Yamunotri, Uttarakhand is India's foremost Himalayan pilgrimage region, with glacial rivers, high valleys and centuries-old shrines.", "May to June, September to October"),
    "Uttar Pradesh": ("Where India's living history meets the Ganga", "From the ghats of Varanasi to the marble of the Taj Mahal in Agra, Uttar Pradesh holds some of the country's most visited spiritual and Mughal landmarks.", "October to March"),
    "Rajasthan": ("Forts, palaces and desert horizons", "Rajasthan's Rajput heritage comes alive in the hill forts of Jaipur and Jodhpur, the lakes of Udaipur and the dunes beyond them.", "October to March"),
    "Kerala": ("Backwaters, spice hills and quiet coastline", "Kerala is known for houseboat journeys through the Alleppey backwaters, tea-covered hills and a slower pace of coastal life.", "September to March"),
    "Karnataka": ("The stone capital of Vijayanagara", "Karnataka's Hampi is a UNESCO World Heritage landscape of temple ruins, royal enclosures and boulder-strewn hills along the Tungabhadra.", "October to February"),
    "Goa": ("Beaches with a Portuguese past", "Goa pairs long Arabian Sea beaches with whitewashed churches, Latin Quarter lanes and a relaxed coastal food culture.", "November to February"),
    "Himachal Pradesh": ("Alpine valleys and high-altitude desert", "From the pine valleys around Manali to the cold desert monasteries of Spiti, Himachal Pradesh offers some of India's most dramatic mountain roads.", "May to October"),
    "Jammu & Kashmir": ("Lakes, meadows and Mughal gardens", "Kashmir is known for shikaras on Dal Lake, the meadows of Gulmarg and Pahalgam, and the terraced Mughal gardens of Srinagar.", "April to October"),
    "Gujarat": ("The sacred shores of Saurashtra", "Gujarat's western coast holds the Jyotirlinga at Somnath and Dwarka, one of the four Char Dham sites, along with Saurashtra's temple towns.", "October to March"),
    "Odisha": ("Temple architecture on the Bay of Bengal", "Odisha is home to Puri's Jagannath Temple, one of the Char Dham, and the wider Kalinga temple tradition along its eastern coast.", "October to March"),
    "Ladakh": ("High passes and turquoise lakes", "Ladakh is a high-altitude landscape of Buddhist monasteries, Himalayan passes and lakes such as Pangong Tso.", "May to September"),
    "Punjab": ("The Golden Temple and the Wagah border", "Amritsar in Punjab is the spiritual centre of Sikhism, known for the Golden Temple, its community kitchen and the border ceremony at Wagah.", "October to March"),
    "Madhya Pradesh": ("Jyotirlingas in the heart of India", "Madhya Pradesh brings together the Jyotirlingas of Ujjain and Omkareshwar, the riverside fort at Maheshwar and the old Malwa heritage.", "October to March"),
}

# Taken from what the site listed on every package until now, minus claims that do not apply universally.
DEFAULT_INCLUSIONS = [
    "Hotel accommodation on twin-sharing basis",
    "Daily breakfast and dinner",
    "AC vehicle for transfers and sightseeing",
    "Local guide assistance",
    "Trip coordinator support during the tour",
]
DEFAULT_EXCLUSIONS = [
    "Air or train fare to the starting point",
    "Meals not mentioned in the itinerary",
    "Personal expenses such as laundry and phone calls",
    "Travel insurance",
    "Anything not listed under inclusions",
]

HOMEPAGE_DEFAULTS = {
    "heroEyebrow": "Tours across India",
    "heroTitle": "Journeys planned around you",
    "heroSubtitle": "Pilgrimages, heritage circuits and mountain escapes, with a real person helping you from first enquiry to the day you return.",
    "searchPlaceholder": "Where would you like to go?",
    "destinationsEyebrow": "Where to go",
    "destinationsTitle": "Featured destinations",
    "destinationsSubtitle": "Start with a region and see every tour we run there.",
    "packagesEyebrow": "Most loved",
    "packagesTitle": "Popular tour packages",
    "packagesSubtitle": "Full itineraries, day by day, with clear pricing per person.",
    "whyEyebrow": "Why travel with us",
    "whyTitle": "The details are taken care of",
    "howEyebrow": "How it works",
    "howTitle": "From enquiry to departure",
    "howSteps": [
        {"title": "Choose a tour", "text": "Browse destinations and read the full day-by-day itinerary."},
        {"title": "Send a request", "text": "Share your dates and group size. There is no payment at this stage."},
        {"title": "We confirm with you", "text": "Our team checks availability and sends you the final price and details."},
        {"title": "Travel", "text": "Your booking is confirmed once you approve the quote, and we stay in touch throughout."},
    ],
    "testimonialsEyebrow": "Traveller stories",
    "testimonialsTitle": "What our travellers say",
    "galleryEyebrow": "On the road",
    "galleryTitle": "Moments from our journeys",
    "faqEyebrow": "Good to know",
    "faqTitle": "Questions, answered",
    "enquiryEyebrow": "Plan with us",
    "enquiryTitle": "Tell us about your trip",
    "enquirySubtitle": "Share what you have in mind and our team will get back to you with options.",
}

SEO_DEFAULTS = {
    "siteName": "Kaalyatri Tours & Travels",
    "defaultTitle": "Kaalyatri Tours & Travels | Tour Packages Across India",
    "defaultDescription": "Explore pilgrimage, heritage, hill and coastal tour packages across India with Kaalyatri Tours & Travels. View full itineraries and send a booking request.",
    "ogImage": "assets/images/hero/kedarnath.jpg",
}

POLICY_DEFAULTS = {
    "pages": [
        {
            "slug": "booking-terms",
            "title": "Booking Terms",
            "content": "Submitting a booking request on this website does not confirm a booking and does not reserve a seat.\n\nAfter you send a request, our team contacts you to check availability and share the final price and terms. Your booking is confirmed only when our team confirms it to you directly.\n\nPrices shown on the website are starting prices per person and can change with dates, group size and hotel category. The final amount is the one in the quotation you receive.",
        },
        {
            "slug": "cancellation-policy",
            "title": "Cancellation Policy",
            "content": "Cancellation and refund terms depend on the tour, the season and the suppliers involved. The terms that apply to your trip are stated in the quotation you receive before you pay anything.\n\nTo cancel or change a trip, contact us using the details on our Contact page and quote your booking reference.",
        },
        {
            "slug": "privacy-policy",
            "title": "Privacy Policy",
            "content": "When you send an enquiry or booking request, we collect your name, email address, phone number, travel preferences and anything you write in the message.\n\nWe use this information to respond to you and to plan your trip. Only our team can access it, and we do not sell it. If you subscribe to our newsletter, we use your email address to send you travel updates.\n\nTo ask for your information to be corrected or deleted, contact us using the details on our Contact page.",
        },
    ]
}


def _slugify(value):
    return re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")[:150].strip("-") or "item"


def _unique(base, taken):
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    taken.add(slug)
    return slug


def _clear_empty_leftovers():
    """
    Older versions of the app ran db.create_all() at startup, so these tables can already exist with no
    rows if that code ran against newer models. Empty copies are replaced so this revision creates them
    consistently. A copy holding data stops the migration, because nothing here may discard real data.
    """
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    # Children first, so the foreign keys allow the drop.
    for table in ("package_images", "package_departures", "travel_regions"):
        if table in existing:
            if conn.execute(sa.text(f'SELECT count(*) FROM "{table}"')).scalar():
                raise RuntimeError(f"Table {table} already exists and contains data. Review it before migrating.")
            op.drop_table(table)


def upgrade():
    _clear_empty_leftovers()

    op.create_table(
        "travel_regions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(150), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("tour_type", sa.String(20), nullable=False, server_default="domestic"),
        sa.Column("country", sa.String(100), nullable=False, server_default="India"),
        sa.Column("tagline", sa.String(255)),
        sa.Column("description", sa.Text()),
        sa.Column("image_url", sa.String(500)),
        sa.Column("best_time", sa.String(150)),
        sa.Column("ideal_duration", sa.String(100)),
        sa.Column("highlights", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("travel_info", sa.Text()),
        sa.Column("is_featured", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("meta_title", sa.String(200)),
        sa.Column("meta_description", sa.String(320)),
        sa.Column("created_at", sa.DateTime()),
        sa.Column("updated_at", sa.DateTime()),
    )
    op.create_index("ix_travel_regions_slug", "travel_regions", ["slug"], unique=True)

    op.create_table(
        "package_departures",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("destination_id", sa.Integer(), sa.ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date()),
        sa.Column("price_inr", sa.Numeric(12, 2)),
        sa.Column("seats_total", sa.Integer()),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("notes", sa.String(255)),
        sa.Column("created_at", sa.DateTime()),
    )
    op.create_index("ix_package_departures_destination_id", "package_departures", ["destination_id"])
    op.create_index("ix_package_departures_start_date", "package_departures", ["start_date"])

    op.create_table(
        "package_images",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("destination_id", sa.Integer(), sa.ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("caption", sa.String(200)),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime()),
    )
    op.create_index("ix_package_images_destination_id", "package_images", ["destination_id"])

    # destinations
    op.add_column("destinations", sa.Column("slug", sa.String(180)))
    op.add_column("destinations", sa.Column("region_id", sa.Integer()))
    op.add_column("destinations", sa.Column("tour_type", sa.String(20), nullable=False, server_default="domestic"))
    op.add_column("destinations", sa.Column("inclusions", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("destinations", sa.Column("exclusions", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("destinations", sa.Column("availability", sa.String(20), nullable=False, server_default="available"))
    op.add_column("destinations", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("destinations", sa.Column("price_note", sa.String(150)))
    op.add_column("destinations", sa.Column("meta_title", sa.String(200)))
    op.add_column("destinations", sa.Column("meta_description", sa.String(320)))
    op.add_column("destinations", sa.Column("updated_at", sa.DateTime()))
    op.create_foreign_key("fk_destinations_region", "destinations", "travel_regions", ["region_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_destinations_region_id", "destinations", ["region_id"])

    # bookings
    op.add_column("bookings", sa.Column("reference", sa.String(20)))
    op.add_column("bookings", sa.Column("departure_id", sa.Integer()))
    op.add_column("bookings", sa.Column("adults", sa.Integer()))
    op.add_column("bookings", sa.Column("children", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("bookings", sa.Column("admin_notes", sa.Text()))
    op.add_column("bookings", sa.Column("updated_at", sa.DateTime()))
    op.create_foreign_key("fk_bookings_departure", "bookings", "package_departures", ["departure_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_bookings_departure_id", "bookings", ["departure_id"])

    # contact_messages
    op.add_column("contact_messages", sa.Column("status", sa.String(20), nullable=False, server_default="new"))
    op.add_column("contact_messages", sa.Column("enquiry_type", sa.String(30), nullable=False, server_default="general"))
    op.add_column("contact_messages", sa.Column("destination_id", sa.Integer()))
    op.add_column("contact_messages", sa.Column("admin_notes", sa.Text()))
    op.add_column("contact_messages", sa.Column("updated_at", sa.DateTime()))
    op.create_foreign_key("fk_contact_destination", "contact_messages", "destinations", ["destination_id"], ["id"], ondelete="SET NULL")

    # Existing reviews stay published. Reviews submitted from now on wait for moderation.
    op.add_column("reviews", sa.Column("is_approved", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.alter_column("reviews", "is_approved", server_default=sa.false())

    # Existing accounts with panel access keep full access.
    op.add_column("users", sa.Column("role", sa.String(20), nullable=False, server_default="admin"))

    # This index was created by hand on existing databases but is not in the baseline.
    op.execute("CREATE INDEX IF NOT EXISTS idx_itinerary_spots_itin ON itinerary_spots (itinerary_id)")

    _backfill()

    op.alter_column("destinations", "slug", nullable=False)
    op.create_index("ix_destinations_slug", "destinations", ["slug"], unique=True)
    op.alter_column("bookings", "reference", nullable=False)
    op.create_unique_constraint("uq_bookings_reference", "bookings", ["reference"])


def _backfill():
    conn = op.get_bind()
    now = datetime.utcnow()

    # One region per distinct package location, using its first package's photo.
    packages = conn.execute(sa.text(
        "SELECT id, name, location, image_url, is_featured FROM destinations ORDER BY is_featured DESC, id"
    )).mappings().all()

    region_ids = {}
    taken_region_slugs = set()
    for order, pkg in enumerate(packages):
        location = (pkg["location"] or "India").strip()
        if location in region_ids:
            continue
        tagline, description, best_time = REGION_COPY.get(location, (None, None, None))
        slug = _unique(_slugify(location), taken_region_slugs)
        image = re.sub(r"^https?://(?:localhost|127\.0\.0\.1)(?::\d+)?/", "", pkg["image_url"] or "")
        region_ids[location] = conn.execute(sa.text(
            """INSERT INTO travel_regions
               (slug, name, tour_type, country, tagline, description, image_url, best_time,
                highlights, is_featured, is_active, display_order, created_at, updated_at)
               VALUES (:slug, :name, 'domestic', 'India', :tagline, :description, :image, :best_time,
                CAST('[]' AS JSON), :featured, true, :order, :now, :now)
               RETURNING id"""
        ), {
            "slug": slug, "name": location, "tagline": tagline, "description": description,
            "image": image, "best_time": best_time, "featured": bool(pkg["is_featured"]),
            "order": len(region_ids), "now": now,
        }).scalar()

    taken_slugs = set()
    for pkg in packages:
        slug = _unique(_slugify(pkg["name"]), taken_slugs)
        conn.execute(sa.text(
            """UPDATE destinations SET slug = :slug, region_id = :region, updated_at = :now,
               inclusions = CAST(:inc AS JSON), exclusions = CAST(:exc AS JSON), price_note = 'per person'
               WHERE id = :id"""
        ), {
            "slug": slug, "region": region_ids[(pkg["location"] or "India").strip()], "now": now, "id": pkg["id"],
            "inc": json.dumps(DEFAULT_INCLUSIONS), "exc": json.dumps(DEFAULT_EXCLUSIONS),
        })

    for row in conn.execute(sa.text("SELECT id, travelers, created_at FROM bookings")).mappings().all():
        year = (row["created_at"] or now).strftime("%y")
        suffix = "".join(secrets.choice(REFERENCE_ALPHABET) for _ in range(6))
        conn.execute(sa.text(
            "UPDATE bookings SET reference = :ref, adults = :adults, updated_at = :now WHERE id = :id"
        ), {"ref": f"KY-{year}-{suffix}", "adults": row["travelers"], "now": now, "id": row["id"]})

    # Existing hill-station packages use this category, which until now had no filter. Added only if absent.
    conn.execute(sa.text(
        """INSERT INTO tour_categories (slug, name, icon, description, display_order, is_active)
           SELECT 'hill', 'Hill Stations', '', 'Mountain and valley tours', 6, true
           WHERE NOT EXISTS (SELECT 1 FROM tour_categories WHERE slug = 'hill')"""
    ))

    for key, value in (("homepage", HOMEPAGE_DEFAULTS), ("seo", SEO_DEFAULTS), ("policies", POLICY_DEFAULTS)):
        conn.execute(sa.text(
            """INSERT INTO site_settings (key, data, updated_at)
               VALUES (:key, CAST(:data AS JSON), :now)
               ON CONFLICT (key) DO NOTHING"""
        ), {"key": key, "data": json.dumps(value), "now": now})


def downgrade():
    # Removes only what this revision added. Data in the removed columns and tables is lost.
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM site_settings WHERE key IN ('homepage', 'seo', 'policies')"))
    conn.execute(sa.text("DELETE FROM tour_categories WHERE slug = 'hill'"))

    op.drop_column("users", "role")
    op.drop_column("reviews", "is_approved")

    op.drop_constraint("fk_contact_destination", "contact_messages", type_="foreignkey")
    for column in ("updated_at", "admin_notes", "destination_id", "enquiry_type", "status"):
        op.drop_column("contact_messages", column)

    op.drop_constraint("uq_bookings_reference", "bookings", type_="unique")
    op.drop_index("ix_bookings_departure_id", table_name="bookings")
    op.drop_constraint("fk_bookings_departure", "bookings", type_="foreignkey")
    for column in ("updated_at", "admin_notes", "children", "adults", "departure_id", "reference"):
        op.drop_column("bookings", column)

    op.drop_index("ix_destinations_slug", table_name="destinations")
    op.drop_index("ix_destinations_region_id", table_name="destinations")
    op.drop_constraint("fk_destinations_region", "destinations", type_="foreignkey")
    for column in ("updated_at", "meta_description", "meta_title", "price_note", "is_active",
                   "availability", "exclusions", "inclusions", "tour_type", "region_id", "slug"):
        op.drop_column("destinations", column)

    op.drop_table("package_images")
    op.drop_table("package_departures")
    op.drop_table("travel_regions")
