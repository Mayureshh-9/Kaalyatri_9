"""Site settings: built-in fallbacks and normalising the field names stored by older admin forms."""
from models import SiteSetting
from utils import clean_media, whatsapp_digits

SETTING_KEYS = ("header", "footer", "about", "contact", "homepage", "seo", "policies")

# Used only when a row is missing, for example on a brand-new database. Stored rows always win.
DEFAULT_SETTINGS = {
    "header": {
        "logoUrl": "assets/logo-mark.jpg",
        "brandPrefix": "Kaal",
        "brandAccent": "Yatri",
        "tagline": "Tours & Travels",
        "ctaText": "Book a Trip",
        "ctaLink": "/book",
        "announcement": "",
        "showAnnouncement": False,
    },
    "footer": {
        "logoUrl": "assets/logo-mark.jpg",
        "brandPrefix": "Kaal",
        "brandAccent": "Yatri",
        "tagline": "Tours & Travels",
        "description": "",
        "officeAddress": "",
        "contactEmail": "",
        "contactPhone": "",
        "copyrightText": "Kaalyatri Tours & Travels",
        "bottomNote": "",
        "socialLinks": {},
    },
    "about": {
        "heroEyebrow": "About Us",
        "heroTitle": "About Kaalyatri",
        "heroSubtitle": "",
        "storyTitle": "Our story",
        "storyContent": "",
        "teamEyebrow": "Our team",
        "teamTitle": "The people behind Kaalyatri",
        "teamMembers": [],
    },
    "contact": {
        "heroEyebrow": "Contact",
        "heroTitle": "Get in touch",
        "heroSubtitle": "",
        "officeTitle": "Our office",
        "officeAddress": "",
        "emailTitle": "Email",
        "supportEmail": "",
        "phoneTitle": "Phone",
        "phonePrimary": "",
        "phoneHours": "",
        "helplineTitle": "Helpline",
        "helplineNumber": "",
        "helplineNote": "",
        "whatsappNumber": "",
    },
    "homepage": {},
    "seo": {
        "siteName": "Kaalyatri Tours & Travels",
        "defaultTitle": "Kaalyatri Tours & Travels",
        "defaultDescription": "Tour packages across India with full itineraries.",
        "ogImage": "",
    },
    "policies": {"pages": []},
}

# old field name -> field name used everywhere now
LEGACY_FIELDS = {
    "header": {
        "ctaButtonText": "ctaText",
        "ctaButtonLink": "ctaLink",
        "announcementText": "announcement",
        "contactPhone": "supportPhone",
    },
    "contact": {
        "directPhone": "phonePrimary",
        "operatingHours": "phoneHours",
        "emergencyTitle": "helplineTitle",
        "emergencyPhone": "helplineNumber",
        "emergencyNote": "helplineNote",
    },
    "about": {
        "storyHeading": "storyTitle",
        "teamHeading": "teamTitle",
    },
}
LEGACY_SOCIAL = {
    "instagramUrl": "instagram",
    "facebookUrl": "facebook",
    "twitterUrl": "twitter",
    "youtubeUrl": "youtube",
    "linkedinUrl": "linkedin",
}


def normalise_setting(key, data):
    """Admin forms and public pages disagreed on field names. Both now read this one shape."""
    merged = dict(DEFAULT_SETTINGS.get(key, {}))
    merged.update(data or {})

    for old, new in LEGACY_FIELDS.get(key, {}).items():
        if merged.get(old) and not (data or {}).get(new):
            merged[new] = merged[old]

    if key == "footer":
        social = dict(merged.get("socialLinks") or {})
        for old, new in LEGACY_SOCIAL.items():
            if merged.get(old) and not social.get(new):
                social[new] = merged[old]
        merged["socialLinks"] = {k: v for k, v in social.items() if v}

    if key == "contact":
        merged["whatsappLink"] = (
            f"https://wa.me/{whatsapp_digits(merged.get('whatsappNumber'))}" if merged.get("whatsappNumber") else ""
        )

    if key in ("header", "footer"):
        merged["logoUrl"] = clean_media(merged.get("logoUrl"))
    if key == "about":
        for member in merged.get("teamMembers") or []:
            if isinstance(member, dict) and member.get("avatarUrl"):
                member["avatarUrl"] = clean_media(member["avatarUrl"])
    if key == "seo":
        merged["ogImage"] = clean_media(merged.get("ogImage"))

    return merged


def get_setting(key):
    row = SiteSetting.query.get(key)
    return normalise_setting(key, row.data if row else None)


def get_all_settings():
    rows = {row.key: row.data for row in SiteSetting.query.all()}
    return {key: normalise_setting(key, rows.get(key)) for key in SETTING_KEYS}
