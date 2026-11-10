# Kaalyatri Tours & Travels: Audit Report and Implementation Plan

Audit date: 7 November 2026. Findings come from reading the code, a production build, and read-only queries against the local `kaalyatri` database.

## 1. What exists today

| Area | Finding |
|---|---|
| Frontend | Angular 17 (NgModule architecture), SCSS, reactive forms. No UI library. |
| Backend in use | Flask 3 + Flask-SQLAlchemy in one 2,100-line `backend/app.py`. About 95 routes. |
| Backend not in use | `backend/main.py`, `backend/db.py` and `backend/apps/` are an abandoned FastAPI version. Nothing imports them. |
| Database | PostgreSQL 18, 19 tables in `public`. Holds 19 packages, 97 itinerary days, 337 itinerary spots, 11 documents and 3 bookings. |
| Migrations | Effectively none. The one Alembic revision targets an `admin` schema that does not exist, and schema changes rely on `db.create_all()`, which cannot add columns. |
| Admin | One component with 134 KB of HTML and 53 KB of TypeScript. Bookings, CRM (calls and quotations), itinerary spots, banners, documents, users and the PDF itinerary converter all work. |

### Working features worth keeping

- Admin CRUD for packages, itineraries and spots, documents, banners, categories, gallery and users.
- The call-entry and quotation CRM, and the PDF itinerary converter.
- Rich itinerary content, already stored per day with images.
- Contact and newsletter submissions, which save correctly.

## 2. Security issues

| Severity | Issue | Location |
|---|---|---|
| Critical | Both admin accounts still use the password printed in `seed.py`, which is committed to git. | `backend/seed.py:526`, live `users` table |
| Critical | `GET /api/bookings` and `GET /api/contact` return customer names, emails and phones with no login. | `backend/app.py:601`, `backend/app.py:674` |
| Critical | `POST /api/payments` needs no login, records a fake payment and sets the booking to `confirmed`. | `backend/app.py:680` |
| High | `debug=True` on `0.0.0.0` exposes the Werkzeug debugger, which allows remote code execution. | `backend/app.py:2102` |
| High | Hardcoded fallback `SECRET_KEY` and database password. Anyone can forge an admin token if the variable is unset. | `backend/config.py:9-13` |
| High | SVG uploads are allowed and served from the API origin (stored XSS). File contents are not verified. | `backend/app.py:787` |
| Medium | CORS allows every origin, including for admin routes. | `backend/app.py:142` |
| Medium | No rate limiting on login or public forms. | `backend/app.py` |
| Medium | Public reviews publish immediately with no moderation. Bad input causes HTTP 500. | `backend/app.py:527` |
| Medium | Non-string or non-numeric admin input crashes with HTTP 500, for example `data["name"].strip()` and `float(...)`. | Throughout `backend/app.py` |
| Medium | Internal exception text is returned to clients. | `backend/app.py:1996`, `backend/app.py:2086` |
| Medium | No role separation: every panel user can do everything, and the last admin can demote themselves. | `backend/app.py:1281` |

## 3. Broken or misleading behaviour

### The website makes promises the business cannot back up

- **Booking is presented as confirmed.** The button says "Confirm Booking", the response says "booking is reserved", and the site promises "Instant Confirmation & Booking Voucher". No confirmation process exists.
- **Invented numbers:** "8,500+ happy travellers", "Trusted since 2016", "50+ destinations", "150+ Happy Travellers". `/api/stats` computes `8500 + bookings × 2`.
- **Invented ratings:** new packages default to 4.8 or 4.9 whether or not any reviews exist.
- **Unverified claims:** "all taxes inc.", "100% Insured Travel", "Best Rate Guarantee", "VIP Darshan" on every package including Goa.
- **Leftover fiction:** the page meta description advertises "the Mars colony of 2174". Fallback copy includes "Temporal Regulatory Board Compliant (TRB-2026-IN)", "Chronos Tower" and "time machines".

### Admin edits do not reach the public site

- **Contact page:** admin saves `phonePrimary` and `helplineNumber`, but the page reads `directPhone` and `emergencyPhone`. The real number is ignored and a hardcoded `+91 80000 12345` is shown instead.
- **Header:** admin saves `ctaText`, `ctaLink` and `announcement`, but the navbar reads `ctaButtonText` and `announcementText`. The announcement never appears.
- **Footer:** admin saves `socialLinks.instagram`, but the footer reads `instagramUrl`.
- **Hero:** the banner's title and subtitle never display. The headline is hardcoded.
- **WhatsApp:** the stored number has no country code, so the `wa.me` link is broken.

### Functional bugs

- Itinerary spots render as `[object Object]` (`itineraries.component.html:125`).
- `stats[1]` ("Verified Satisfaction %") is overwritten with the package count, which can show "19%" (`home.component.ts:314`).
- Feature and step icons are blank because Angular strips the `innerHTML` set on `<svg>`.
- Packages in category `hill` cannot be reached by any filter chip, and the `nature` chip is always empty.
- The PDF download map is hardcoded by package ID in the component, despite a `travel_documents` table.
- Deleting a package that has bookings fails with HTTP 500.
- Converting a quotation with no destination attaches the booking to whichever package is first.
- `overwriteExisting` defaults to true when saving a parsed itinerary, so existing days can be deleted silently.
- `seed.py` truncates bookings and content tables, and can drop them.
- App startup inserts fake leads such as "Rajesh Patel" into the CRM when its tables are empty.
- Unknown URLs silently redirect to the home page, with no 404.

### Missing from the product

- **Destinations separate from tour packages.** `destinations` rows are really packages, so there are no state or country pages.
- **Domestic and international tour types.**
- **Per-package inclusions, exclusions and galleries.** The same six inclusions are hardcoded on every package.
- **Departure dates and availability.**
- **Enquiry management:** no status tracking or notes, and contact messages are read-only.
- **Admin screens** for testimonials, features, FAQs, review moderation and subscribers.
- **Policy pages,** homepage content editing, and SEO settings.

## 4. Performance, SEO and accessibility

| Area | Finding |
|---|---|
| Images | Files up to 5.6 MB are served at full size. The logo loads 436 KB to display at about 40 px. Asset responses use `no-cache`. |
| API | `Destination.to_dict()` calls `len(self.itineraries)`, loading itineraries and spots per package (N+1). The home page makes 8 separate API calls. |
| Bundle | 1.03 MB initial JavaScript, over budget. Admin code ships to every visitor. Unused components are still bundled. |
| Rendering | Continuous canvas particles, 12 animated sparkles and layered fixed backgrounds on every page. |
| SEO | The same title and meta description on every page, no Open Graph, sitemap, robots.txt or structured data. URLs use numeric IDs. |
| Accessibility | Clickable `div`s without keyboard support, labels not tied to inputs, low-contrast faint text, no reduced-motion handling. |
| Responsive | Several wide fixed layouts. To be confirmed by browser screenshots after the redesign. |

## 5. Implementation plan

### Database (additive only)

No table, column or row is dropped or overwritten. The local database is backed up first.

| Change | Purpose |
|---|---|
| New `travel_regions` | Real destinations (Uttarakhand, Rajasthan, and so on), with domestic or international type. |
| New `package_departures` | Dates, price overrides, seats and status for each package. |
| New `package_images` | Per-package gallery. |
| `destinations` gains `slug`, `region_id`, `tour_type`, `inclusions`, `exclusions`, `availability`, `is_active`, `price_note`, `meta_title`, `meta_description` | Packages become fully manageable. Rows are backfilled from existing data. |
| `bookings` gains `reference`, `departure_id`, `adults`, `children`, `admin_notes`, `updated_at` | Booking-request workflow. |
| `contact_messages` gains `status`, `destination_id`, `enquiry_type`, `admin_notes`, `updated_at` | Enquiry workflow. |
| `reviews` gains `is_approved` | Moderation. Existing reviews stay visible. |
| `users` gains `role` | `admin`, `editor` and `sales`. |
| `site_settings` gains `homepage`, `seo` and `policies` keys; `tour_categories` gains `hill` | Editable content. Inserted only when missing. |

Alembic becomes the real migration path, with a baseline revision for the existing schema and a second, additive revision for the changes above.

### Delivery phases

1. **Security and backend foundation.** Close the open endpoints, safe configuration, validation, roles, rate limiting, safe uploads, error handling.
2. **Dynamic catalogue APIs.** Regions, packages by slug, departures, galleries, a single home-page endpoint, query optimisation, image resizing.
3. **Booking and enquiry workflow.** Requests with references, honest wording, WhatsApp handoff, admin status tracking.
4. **Public redesign.** New design system and rebuilt home, destination, tour, booking, about, contact and policy pages, navbar, footer and 404.
5. **Admin dashboard.** New management screens, added to the existing dashboard so all current features are preserved. Admin code becomes lazy-loaded.
6. **SEO and performance.** Per-page metadata, slug URLs with old links redirected, sitemap, robots.txt, structured data, server-rendered tags for social crawlers, security headers.
7. **Verification.** Automated API tests against a scratch copy of the database, browser tests at phone, tablet and desktop sizes, console error checks, then the migration on the local database.

## 6. Outcome

Sections 2 to 4 describe the project as it was before this work. The code issues in them are fixed, with the exceptions below.

### Open items for the owner

These cannot be settled in code.

| Priority | Item | Action |
|---|---|---|
| Before going public | Both admin accounts use the password published in the old `seed.py` | Change each under **My Account**, or run `create_admin.py` |
| Before going public | `SECRET_KEY` in `backend/.env` is the value that was published in the source code, so admin logins can be forged | Replace it with a random value. The app refuses to start with this key when `APP_ENV=production`. |
| Before going public | Testimonials, reviews and call or quotation samples may not be real customers | Confirm or remove them in the admin panel |
| Before going public | Feature claims such as "100% Insured Travel" and "Best Rate Guarantee", and FAQ promises such as free cancellation up to 15 days, are unverified | Edit under **Why Choose Us** and **FAQs** |
| Before going public | Policy pages and per-package inclusions and exclusions are starter text | Review them, with legal input on the policies |
| Soon | Destination highlights, ideal trip length and travel information are empty; no fixed departure dates exist | Fill in through the admin panel |
| Soon | Itinerary photos are Wikimedia Commons images, chosen by staff review for accuracy. A few show the wider area rather than the exact spot. | Replace with your own trip photos over time. The credit clears automatically. |
| Soon | 41 leftover placeholder spots ("Guided Exploration" and similar) remain in the database, hidden from customers. 20 non-place items, such as airport transfers, appear as text only. | Remove the placeholders in the admin panel if you wish |
| Soon | Office address is blank; social links and the About page's staff phone numbers are public | Confirm these are as intended |
| Later | No payment gateway and no email notifications | New requests appear only on the admin dashboard, so it must be checked regularly |

### Known limits

- Pages render in the browser. Crawlers that do not run JavaScript get the correct title, description, link-preview tags and tour schema from the server, but not the full page text.
- Rate limits are held per server process and reset on restart.
- Staff tokens are stored in browser `localStorage` and last 2 hours by default.
