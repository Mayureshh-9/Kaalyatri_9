"""API tests. They write data, so they only run against a database named for testing.

Run from backend/:
  TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/kaalyatri_test python -m unittest discover -s tests -v
The database must already be migrated with `alembic upgrade head`.
"""
import io
import os
import sys
import unittest
import uuid
from datetime import date, timedelta

TEST_URL = os.environ.get("TEST_DATABASE_URL", "")
DATABASE_NAME = TEST_URL.rsplit("/", 1)[-1].split("?")[0]
if not any(marker in DATABASE_NAME for marker in ("test", "scratch")):
    raise SystemExit("Set TEST_DATABASE_URL to a database whose name contains 'test' or 'scratch'.")

os.environ["DATABASE_URL"] = TEST_URL
# Independent of the key in .env, so the forged-token test checks the rule rather than local configuration.
os.environ["SECRET_KEY"] = uuid.uuid4().hex * 2
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

from app import create_app  # noqa: E402
from auth import get_password_hash  # noqa: E402
from models import Booking, ContactMessage, Destination, Review, User, db  # noqa: E402
from utils import limiter  # noqa: E402

PASSWORD = "Test-password-123"


def future(days=30):
    return (date.today() + timedelta(days=days)).isoformat()


class ApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = False  # Error handlers must behave as in production.
        cls.app.config["RATE_LIMITS_ENABLED"] = False
        cls.client = cls.app.test_client()
        cls.run_id = uuid.uuid4().hex[:8]
        with cls.app.app_context():
            for role in ("admin", "editor", "sales"):
                db.session.add(User(
                    email=f"{role}.{cls.run_id}@test.local", full_name=role, role=role, is_admin=True,
                    password_hash=get_password_hash(PASSWORD),
                ))
            db.session.add(User(
                email=f"customer.{cls.run_id}@test.local", full_name="Customer", role="admin", is_admin=False,
                password_hash=get_password_hash(PASSWORD),
            ))
            db.session.commit()
            cls.package_id = Destination.query.filter_by(is_active=True).order_by(Destination.id).first().id
        cls.tokens = {role: cls.login(role) for role in ("admin", "editor", "sales")}

    @classmethod
    def login(cls, role):
        res = cls.client.post("/api/admin/login", json={"email": f"{role}.{cls.run_id}@test.local", "password": PASSWORD})
        assert res.status_code == 200, res.get_data(as_text=True)
        return res.get_json()["access_token"]

    def setUp(self):
        limiter.reset()

    def auth(self, role="admin"):
        return {"Authorization": f"Bearer {self.tokens[role]}"}

    def booking_payload(self, **overrides):
        payload = {
            "destinationId": self.package_id, "fullName": "Asha Rao", "email": "asha@example.com",
            "phone": "+91 98200 12345", "adults": 2, "children": 1, "travelDate": future(), "notes": "Vegetarian meals",
        }
        payload.update(overrides)
        return payload


class SecurityTests(ApiTestCase):
    def test_customer_data_needs_login(self):
        for path in ("/api/bookings", "/api/contact", "/api/admin/bookings", "/api/admin/enquiries", "/api/admin/users",
                     "/api/admin/calls", "/api/admin/quotations", "/api/admin/subscribers"):
            self.assertEqual(self.client.get(path).status_code, 401, path)

    def test_every_admin_route_rejects_anonymous_requests(self):
        checked = 0
        for rule in self.app.url_map.iter_rules():
            if not rule.rule.startswith("/api/admin/") or rule.rule == "/api/admin/login":
                continue
            path = rule.rule.replace("<int:", "<").replace("<dest_id>", "1")
            for token in ("item_id", "b_id", "cat_id", "img_id", "doc_id", "user_id", "itinerary_id", "spot_id", "call_id", "quote_id"):
                path = path.replace(f"<{token}>", "1")
            path = path.replace("<key>", "header")
            for method in rule.methods - {"OPTIONS", "HEAD"}:
                res = self.client.open(path, method=method, json={})
                self.assertEqual(res.status_code, 401, f"{method} {path}")
                checked += 1
        self.assertGreater(checked, 80)

    def test_public_payment_endpoint_is_closed(self):
        res = self.client.post("/api/payments", json={"booking_id": 1, "amount": 10, "transaction_id": "x"})
        self.assertEqual(res.status_code, 401)

    def test_forged_and_garbage_tokens_rejected(self):
        from jose import jwt
        forged = jwt.encode({"user_id": 1}, "kaalyatri-time-travel-secret-2026", algorithm="HS256")
        for token in (forged, "garbage"):
            res = self.client.get("/api/admin/stats", headers={"Authorization": f"Bearer {token}"})
            self.assertEqual(res.status_code, 401)

    def test_non_staff_cannot_use_admin_login(self):
        res = self.client.post("/api/admin/login", json={"email": f"customer.{self.run_id}@test.local", "password": PASSWORD})
        self.assertEqual(res.status_code, 403)

    def test_wrong_password_rejected(self):
        res = self.client.post("/api/admin/login", json={"email": f"admin.{self.run_id}@test.local", "password": "nope"})
        self.assertEqual(res.status_code, 401)

    def test_roles(self):
        self.assertEqual(self.client.get("/api/admin/users", headers=self.auth("editor")).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/users", headers=self.auth("sales")).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/bookings", headers=self.auth("editor")).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/bookings", headers=self.auth("sales")).status_code, 200)
        self.assertEqual(self.client.get("/api/admin/regions", headers=self.auth("sales")).status_code, 200)
        self.assertEqual(self.client.post("/api/admin/regions", json={"name": "x"}, headers=self.auth("sales")).status_code, 403)
        stats = self.client.get("/api/admin/stats", headers=self.auth("editor")).get_json()
        self.assertEqual(stats["recentBookings"], [])

    def test_last_admin_is_protected(self):
        with self.app.app_context():
            admins = User.query.filter(User.is_admin.is_(True), User.role == "admin").all()
            original = {u.id: u.role for u in admins}
            me = User.query.filter_by(email=f"admin.{self.run_id}@test.local").first()
            others = [u for u in admins if u.id != me.id]
            for user in others:
                user.role = "sales"
            db.session.commit()
            my_id = me.id
        try:
            res = self.client.put(f"/api/admin/users/{my_id}", json={"role": "sales"}, headers=self.auth())
            self.assertEqual(res.status_code, 400)
        finally:
            with self.app.app_context():
                for user_id, role in original.items():
                    db.session.get(User, user_id).role = role
                db.session.commit()

    def test_security_headers(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(res.headers["X-Frame-Options"], "DENY")

    def test_cors_only_allows_configured_origin(self):
        res = self.client.get("/api/health", headers={"Origin": "https://evil.example"})
        self.assertNotIn("Access-Control-Allow-Origin", res.headers)
        res = self.client.get("/api/health", headers={"Origin": "http://localhost:4200"})
        self.assertEqual(res.headers.get("Access-Control-Allow-Origin"), "http://localhost:4200")

    def test_rate_limit_on_login(self):
        self.app.config["RATE_LIMITS_ENABLED"] = True
        try:
            codes = [self.client.post("/api/admin/login", json={"email": "a@b.co", "password": "x"}).status_code for _ in range(12)]
        finally:
            self.app.config["RATE_LIMITS_ENABLED"] = False
        self.assertIn(429, codes)

    def test_path_traversal_blocked(self):
        for path in ("/assets/../../backend/.env", "/assets/..%2f..%2fbackend%2f.env", "/media/assets/../../backend/.env?w=800"):
            self.assertIn(self.client.get(path).status_code, (400, 404), path)

    def test_password_change(self):
        email = f"pw.{self.run_id}@test.local"
        with self.app.app_context():
            db.session.add(User(email=email, full_name="Pw", role="sales", is_admin=True, password_hash=get_password_hash(PASSWORD)))
            db.session.commit()
        token = self.client.post("/api/admin/login", json={"email": email, "password": PASSWORD}).get_json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        wrong = self.client.post("/api/admin/me/password", json={"currentPassword": "bad", "newPassword": "long-enough-1"}, headers=headers)
        self.assertEqual(wrong.status_code, 400)
        short = self.client.post("/api/admin/me/password", json={"currentPassword": PASSWORD, "newPassword": "short"}, headers=headers)
        self.assertEqual(short.status_code, 400)
        ok = self.client.post("/api/admin/me/password", json={"currentPassword": PASSWORD, "newPassword": "long-enough-1"}, headers=headers)
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(self.client.post("/api/admin/login", json={"email": email, "password": PASSWORD}).status_code, 401)
        self.assertEqual(self.client.post("/api/admin/login", json={"email": email, "password": "long-enough-1"}).status_code, 200)


class UploadTests(ApiTestCase):
    def upload(self, data, name, folder="gallery"):
        return self.client.post(
            "/api/admin/upload",
            data={"file": (io.BytesIO(data), name), "folder": folder},
            headers=self.auth(), content_type="multipart/form-data",
        )

    def test_svg_rejected(self):
        res = self.upload(b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>", "x.svg")
        self.assertEqual(res.status_code, 400)

    def test_fake_image_rejected(self):
        self.assertEqual(self.upload(b"<script>alert(1)</script>", "x.jpg").status_code, 400)

    def test_real_image_is_stored_with_relative_url_and_resizes(self):
        buffer = io.BytesIO()
        Image.new("RGB", (2000, 1000), "red").save(buffer, "JPEG")
        res = self.upload(buffer.getvalue(), f"pytest-{self.run_id}.jpg")
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))
        url = res.get_json()["url"]
        self.assertTrue(url.startswith("assets/images/gallery/"))
        self.assertEqual(self.client.get(f"/{url}").status_code, 200)
        resized = self.client.get(f"/media/{url}?w=800")
        self.assertEqual(resized.status_code, 200)
        self.assertEqual(resized.mimetype, "image/webp")
        self.assertEqual(Image.open(io.BytesIO(resized.data)).width, 800)
        # An unlisted width rounds up to a listed one rather than failing.
        self.assertEqual(Image.open(io.BytesIO(self.client.get(f"/media/{url}?w=801").data)).width, 1200)
        # Remove the test file from the upload folder.
        from config import Config
        os.remove(os.path.join(Config.UPLOAD_ROOT, *url.split("/")[1:]))

    def test_small_image_is_never_enlarged_and_shares_one_copy(self):
        buffer = io.BytesIO()
        Image.new("RGB", (300, 150), "green").save(buffer, "JPEG")
        url = self.upload(buffer.getvalue(), f"pytest-small-{self.run_id}.jpg").get_json()["url"]
        try:
            responses = [self.client.get(f"/media/{url}?w={w}") for w in (480, 1600, 1920)]
            self.assertTrue(all(Image.open(io.BytesIO(r.data)).width == 300 for r in responses))
            self.assertTrue(all(r.data == responses[0].data for r in responses))
        finally:
            from config import Config
            os.remove(os.path.join(Config.UPLOAD_ROOT, *url.split("/")[1:]))


class _FakeR2:
    """In-memory stand-in for the R2 bucket, with the boto3 calls storage.py uses."""

    def __init__(self):
        self.objects = {}
        self.fail_uploads = False

    def upload_file(self, path, bucket, key, ExtraArgs=None):
        if self.fail_uploads:
            raise RuntimeError("R2 unavailable")
        with open(path, "rb") as handle:
            self.objects[key] = handle.read()

    def head_object(self, Bucket, Key):
        if Key not in self.objects:
            self._missing()
        return {}

    def download_file(self, bucket, key, path):
        if key not in self.objects:
            self._missing()
        with open(path, "wb") as handle:
            handle.write(self.objects[key])

    @staticmethod
    def _missing():
        from botocore.exceptions import ClientError
        raise ClientError({"Error": {"Code": "404"}}, "HeadObject")


class R2UploadTests(UploadTests):
    """Uploads survive a wiped disk when R2 is configured, as on Render's free plan."""

    def setUp(self):
        super().setUp()
        import storage
        from config import Config
        self.storage, self.config = storage, Config
        self.fake = _FakeR2()
        self._saved = (Config.R2_ENABLED, storage._client)
        Config.R2_ENABLED = True
        storage._client = self.fake
        storage._misses.clear()
        self.local_files = []

    def tearDown(self):
        self.config.R2_ENABLED, self.storage._client = self._saved
        for path in self.local_files:
            if os.path.exists(path):
                os.remove(path)

    def jpeg(self):
        buffer = io.BytesIO()
        Image.new("RGB", (400, 200), "blue").save(buffer, "JPEG")
        return buffer.getvalue()

    def local_path(self, url):
        path = os.path.join(self.config.UPLOAD_ROOT, *url.split("/")[1:])
        self.local_files.append(path)
        return path

    def test_upload_is_copied_to_r2_and_served_after_disk_wipe(self):
        res = self.upload(self.jpeg(), f"r2-{self.run_id}.jpg")
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))
        url = res.get_json()["url"]
        key = url.removeprefix("assets/")
        self.assertIn(key, self.fake.objects)

        os.remove(self.local_path(url))  # The host restarted and the disk is empty again.
        served = self.client.get(f"/{url}")
        self.assertEqual(served.status_code, 200)
        self.assertEqual(served.data, self.fake.objects[key])
        self.assertEqual(self.client.get(f"/media/{url}?w=320").status_code, 200)

    def test_name_already_in_r2_is_not_overwritten(self):
        name = f"r2-dup-{self.run_id}.jpg"
        first = self.upload(self.jpeg(), name).get_json()["url"]
        os.remove(self.local_path(first))
        second = self.upload(self.jpeg(), name).get_json()["url"]
        self.local_path(second)
        self.assertNotEqual(first, second)
        self.assertTrue(second.endswith(f"r2-dup-{self.run_id}_1.jpg"))

    def test_r2_failure_reports_error_and_keeps_no_local_copy(self):
        self.fake.fail_uploads = True
        res = self.upload(self.jpeg(), f"r2-fail-{self.run_id}.jpg")
        self.assertEqual(res.status_code, 503)
        path = os.path.join(self.config.UPLOAD_ROOT, "images", "gallery", f"r2-fail-{self.run_id}.jpg")
        self.assertFalse(os.path.exists(path))

    def test_missing_file_is_404_and_not_looked_up_again(self):
        calls = []
        original = self.fake.download_file
        self.fake.download_file = lambda *args: (calls.append(args), original(*args))
        for _ in range(3):
            self.assertEqual(self.client.get(f"/assets/images/gallery/none-{self.run_id}.jpg").status_code, 404)
        self.assertEqual(len(calls), 1)

    def test_paths_outside_upload_folders_never_reach_r2(self):
        self.fake.download_file = lambda *args: self.fail("R2 was queried")
        self.assertEqual(self.client.get("/assets/secret/../../app.py").status_code, 404)
        self.assertEqual(self.client.get(f"/assets/other/none-{self.run_id}.jpg").status_code, 404)


class BookingTests(ApiTestCase):
    def test_request_is_saved_as_pending_and_never_confirmed(self):
        res = self.client.post("/api/bookings", json=self.booking_payload())
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))
        body = res.get_json()
        self.assertEqual(body["data"]["status"], "pending")
        self.assertTrue(body["data"]["reference"].startswith("KY-"))
        self.assertEqual(body["data"]["travelers"], 3)
        self.assertIn("not a confirmed booking", body["message"])
        self.assertNotIn("email", body["data"])
        with self.app.app_context():
            saved = Booking.query.filter_by(reference=body["data"]["reference"]).one()
            self.assertEqual((saved.adults, saved.children, saved.status), (2, 1, "pending"))

    def test_client_cannot_set_status(self):
        res = self.client.post("/api/bookings", json=self.booking_payload(status="confirmed"))
        self.assertEqual(res.get_json()["data"]["status"], "pending")

    def test_invalid_submissions(self):
        cases = [
            ({"fullName": ""}, "fullName"), ({"email": "not-an-email"}, "email"), ({"phone": "abc"}, "phone"),
            ({"adults": 0}, "adults"), ({"adults": 21}, "adults"), ({"adults": "two"}, "adults"),
            ({"children": -1}, "children"), ({"adults": 15, "children": 10}, "adults"),
            ({"travelDate": "2000-01-01"}, "travelDate"), ({"travelDate": "soon"}, "travelDate"),
            ({"travelDate": future(2000)}, "travelDate"), ({"destinationId": 999999}, "destinationId"),
            ({"destinationId": "abc"}, "destinationId"), ({"notes": "x" * 2001}, "notes"),
        ]
        for overrides, field in cases:
            res = self.client.post("/api/bookings", json=self.booking_payload(**overrides))
            self.assertEqual(res.status_code, 400, overrides)
            self.assertIn(field, res.get_json()["fields"], overrides)

    def test_non_json_bodies_do_not_crash(self):
        for body in ("[1,2,3]", "not json", "null"):
            res = self.client.post("/api/bookings", data=body, content_type="application/json")
            self.assertEqual(res.status_code, 400, body)

    def test_old_client_payload_still_works(self):
        payload = self.booking_payload(travelers=2)
        del payload["adults"], payload["children"]
        res = self.client.post("/api/bookings", json=payload)
        self.assertEqual(res.status_code, 201)

    def test_honeypot_saves_nothing(self):
        with self.app.app_context():
            before = Booking.query.count()
        res = self.client.post("/api/bookings", json=self.booking_payload(website="http://spam"))
        self.assertEqual(res.status_code, 201)
        with self.app.app_context():
            self.assertEqual(Booking.query.count(), before)

    def test_sold_out_package_rejected(self):
        self.client.put(f"/api/admin/destinations/{self.package_id}", json={"availability": "sold_out"}, headers=self.auth())
        try:
            res = self.client.post("/api/bookings", json=self.booking_payload())
            self.assertEqual(res.status_code, 400)
            self.assertIn("destinationId", res.get_json()["fields"])
        finally:
            self.client.put(f"/api/admin/destinations/{self.package_id}", json={"availability": "available"}, headers=self.auth())

    def test_departure_seats_workflow(self):
        created = self.client.post("/api/admin/departures", json={
            "destinationId": self.package_id, "startDate": future(60), "seatsTotal": 4, "priceInr": 15000,
        }, headers=self.auth())
        self.assertEqual(created.status_code, 201, created.get_data(as_text=True))
        departure_id = created.get_json()["data"]["id"]

        too_many = self.client.post("/api/bookings", json=self.booking_payload(departureId=departure_id, adults=5, children=0, travelDate=None))
        self.assertEqual(too_many.status_code, 400)

        first = self.client.post("/api/bookings", json=self.booking_payload(departureId=departure_id, adults=3, children=0, travelDate=None))
        self.assertEqual(first.status_code, 201, first.get_data(as_text=True))
        self.assertEqual(first.get_json()["data"]["travelDate"], future(60))

        second = self.client.post("/api/bookings", json=self.booking_payload(departureId=departure_id, adults=2, children=0, travelDate=None))
        self.assertEqual(second.status_code, 201)

        with self.app.app_context():
            first_id = Booking.query.filter_by(reference=first.get_json()["data"]["reference"]).one().id
            second_id = Booking.query.filter_by(reference=second.get_json()["data"]["reference"]).one().id

        # A request does not hold a seat. Only confirmation does.
        confirm = self.client.put(f"/api/admin/bookings/{first_id}", json={"status": "confirmed"}, headers=self.auth("sales"))
        self.assertEqual(confirm.status_code, 200, confirm.get_data(as_text=True))
        oversell = self.client.put(f"/api/admin/bookings/{second_id}", json={"status": "confirmed"}, headers=self.auth("sales"))
        self.assertEqual(oversell.status_code, 409)

        rows = self.client.get(f"/api/admin/departures?destinationId={self.package_id}", headers=self.auth()).get_json()["data"]
        row = next(r for r in rows if r["id"] == departure_id)
        self.assertEqual((row["seatsConfirmed"], row["seatsLeft"]), (3, 1))

        detail = self.client.get(f"/api/tours/{self.package_id}").get_json()
        self.assertTrue(any(d["id"] == departure_id for d in detail["departures"]))

        self.assertEqual(self.client.delete(f"/api/admin/departures/{departure_id}", headers=self.auth()).status_code, 200)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Booking, first_id).departure_id)  # The customer's request survives.

    def test_admin_status_and_notes(self):
        reference = self.client.post("/api/bookings", json=self.booking_payload()).get_json()["data"]["reference"]
        with self.app.app_context():
            booking_id = Booking.query.filter_by(reference=reference).one().id
        res = self.client.put(f"/api/admin/bookings/{booking_id}", json={"status": "contacted", "adminNotes": "Called, sending quote"}, headers=self.auth())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["data"]["adminNotes"], "Called, sending quote")
        self.assertEqual(self.client.put(f"/api/admin/bookings/{booking_id}", json={"status": "nonsense"}, headers=self.auth()).status_code, 400)
        self.assertEqual(self.client.put(f"/api/admin/bookings/{booking_id}/status", json={"status": "cancelled"}, headers=self.auth()).status_code, 200)


class EnquiryAndReviewTests(ApiTestCase):
    def test_enquiry_flow(self):
        unique = f"enquiry-{self.run_id}"
        res = self.client.post("/api/contact", json={
            "name": "Ravi", "email": "ravi@example.com", "phone": "9820012345", "subject": unique,
            "message": "Please share options for a family trip.", "enquiryType": "tour", "destinationId": self.package_id,
        })
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))
        self.assertNotIn("data", res.get_json())
        rows = self.client.get(f"/api/admin/enquiries?search={unique}", headers=self.auth("sales")).get_json()["data"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "new")
        item_id = rows[0]["id"]
        updated = self.client.put(f"/api/admin/enquiries/{item_id}", json={"status": "resolved", "adminNotes": "Sent options"}, headers=self.auth("sales"))
        self.assertEqual(updated.get_json()["data"]["status"], "resolved")
        self.assertEqual(self.client.delete(f"/api/admin/enquiries/{item_id}", headers=self.auth()).status_code, 200)
        with self.app.app_context():
            self.assertIsNone(db.session.get(ContactMessage, item_id))

    def test_enquiry_validation(self):
        for payload, field in (
            ({"name": "A", "email": "a@b.co", "message": "long enough message"}, "name"),
            ({"name": "Asha", "email": "bad", "message": "long enough message"}, "email"),
            ({"name": "Asha", "email": "a@b.co", "message": "short"}, "message"),
            ({"name": "Asha", "email": "a@b.co", "message": "long enough message", "phone": "xx"}, "phone"),
            ({"name": {"a": 1}, "email": "a@b.co", "message": "long enough message"}, "name"),
        ):
            res = self.client.post("/api/contact", json=payload)
            self.assertEqual(res.status_code, 400, payload)
            self.assertIn(field, res.get_json()["fields"], payload)

    def test_reviews_wait_for_moderation(self):
        comment = f"Lovely tour, thank you {self.run_id}"
        res = self.client.post("/api/reviews", json={"destination_id": self.package_id, "rating": 5, "comment": comment, "user_name": "Asha"})
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))

        def public_comments():
            return [r["comment"] for r in self.client.get(f"/api/reviews?destination_id={self.package_id}").get_json()]

        self.assertNotIn(comment, public_comments())
        rows = self.client.get(f"/api/admin/reviews?search={self.run_id}", headers=self.auth()).get_json()["data"]
        review_id = rows[0]["id"]
        self.assertEqual(self.client.put(f"/api/admin/reviews/{review_id}", json={"isApproved": True}, headers=self.auth()).status_code, 200)
        self.assertIn(comment, public_comments())
        self.assertEqual(self.client.delete(f"/api/admin/reviews/{review_id}", headers=self.auth()).status_code, 200)

    def test_review_validation(self):
        for rating in (0, 6, "x"):
            res = self.client.post("/api/reviews", json={"destination_id": self.package_id, "rating": rating, "comment": "Long enough comment", "user_name": "Asha"})
            self.assertEqual(res.status_code, 400, rating)
        self.assertEqual(self.client.post("/api/reviews", json={"destination_id": 999999, "rating": 5, "comment": "Long enough comment", "user_name": "Asha"}).status_code, 400)

    def test_newsletter(self):
        email = f"news.{self.run_id}@example.com"
        self.assertEqual(self.client.post("/api/newsletter", json={"email": email}).status_code, 201)
        self.assertEqual(self.client.post("/api/newsletter", json={"email": email.upper()}).status_code, 200)
        self.assertEqual(self.client.post("/api/newsletter", json={"email": "bad"}).status_code, 400)
        rows = self.client.get("/api/admin/subscribers", headers=self.auth()).get_json()["data"]
        row = next(r for r in rows if r["email"] == email)
        self.assertEqual(self.client.delete(f"/api/admin/subscribers/{row['id']}", headers=self.auth()).status_code, 200)


class CatalogueTests(ApiTestCase):
    def test_home_is_complete_and_honest(self):
        body = self.client.get("/api/home").get_json()
        for key in ("banners", "featuredRegions", "featuredPackages", "domesticPackages", "internationalPackages",
                    "categories", "features", "testimonials", "gallery", "faqs", "stats", "content"):
            self.assertIn(key, body)
        self.assertGreater(body["stats"]["packagesCount"], 0)
        self.assertNotIn("happyTravellers", body["stats"])
        self.assertGreater(len(body["content"].get("howSteps", [])), 0)

    def test_site_bootstrap(self):
        body = self.client.get("/api/site").get_json()
        contact = body["settings"]["contact"]
        self.assertTrue(contact["whatsappLink"].startswith("https://wa.me/91"))
        self.assertGreater(len(body["regions"]), 0)
        for key in ("header", "footer", "about", "contact", "homepage", "seo", "policies"):
            self.assertIn(key, body["settings"])

    def test_legacy_fields_are_normalised(self):
        from site_content import normalise_setting
        contact = normalise_setting("contact", {"directPhone": "111", "emergencyPhone": "222", "whatsappNumber": "9820012345"})
        self.assertEqual((contact["phonePrimary"], contact["helplineNumber"]), ("111", "222"))
        self.assertEqual(contact["whatsappLink"], "https://wa.me/919820012345")
        # A current value is not replaced by an old one.
        contact = normalise_setting("contact", {"directPhone": "111", "phonePrimary": "333"})
        self.assertEqual(contact["phonePrimary"], "333")
        footer = normalise_setting("footer", {"instagramUrl": "https://i.example"})
        self.assertEqual(footer["socialLinks"]["instagram"], "https://i.example")

    def test_tour_detail_by_slug_and_id(self):
        slug = self.client.get("/api/tours").get_json()[0]["slug"]
        by_slug = self.client.get(f"/api/tours/{slug}")
        self.assertEqual(by_slug.status_code, 200)
        body = by_slug.get_json()
        self.assertEqual(self.client.get(f"/api/tours/{body['id']}").get_json()["slug"], slug)
        for key in ("itineraries", "gallery", "departures", "documents", "reviews", "related", "inclusions", "exclusions"):
            self.assertIn(key, body)
        self.assertGreater(len(body["itineraries"]), 0)
        self.assertGreater(len(body["inclusions"]), 0)
        self.assertIsInstance(body["itineraries"][0]["spots"], list)
        self.assertEqual(self.client.get("/api/tours/does-not-exist").status_code, 404)

    def test_filters(self):
        def names(query):
            return self.client.get(f"/api/tours?{query}").get_json()

        everything = names("")
        self.assertTrue(all(p["priceInr"] <= 10000 for p in names("maxPrice=10000")))
        self.assertTrue(all(p["durationDays"] >= 6 for p in names("minDays=6")))
        self.assertTrue(all(p["category"] == "dham" for p in names("category=dham")))
        ordered = [p["priceInr"] for p in names("sort=price_asc")]
        self.assertEqual(ordered, sorted(ordered))
        self.assertEqual(names("type=international"), [p for p in everything if p["tourType"] == "international"])
        self.assertTrue(all(p["regionSlug"] == "rajasthan" for p in names("region=rajasthan")))
        self.assertGreater(len(names("search=rajasthan")), 0)
        # A % must be treated as a literal character, not a wildcard.
        self.assertEqual(names("search=%25%25%25"), [])

    def test_regions(self):
        rows = self.client.get("/api/regions").get_json()
        self.assertGreater(len(rows), 0)
        detail = self.client.get(f"/api/regions/{rows[0]['slug']}").get_json()
        self.assertEqual(len(detail["packages"]), detail["packageCount"])
        self.assertEqual(self.client.get("/api/regions/nowhere").status_code, 404)

    def test_search_suggestions(self):
        body = self.client.get("/api/search?q=raj").get_json()
        self.assertTrue(any(r["slug"] == "rajasthan" for r in body["regions"]))
        self.assertEqual(self.client.get("/api/search?q=r").get_json(), {"regions": [], "packages": []})

    def test_etag_revalidation(self):
        first = self.client.get("/api/regions")
        self.assertEqual(first.headers["Cache-Control"], "no-cache")
        second = self.client.get("/api/regions", headers={"If-None-Match": first.headers["ETag"]})
        self.assertEqual(second.status_code, 304)

    def test_sitemap_and_robots(self):
        sitemap = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/tours/", sitemap)
        self.assertIn("/destinations/rajasthan", sitemap)
        self.assertIn("/policies/privacy-policy", sitemap)
        robots = self.client.get("/robots.txt").get_data(as_text=True)
        self.assertIn("Disallow: /admin", robots)
        self.assertIn("Sitemap:", robots)

    def test_unknown_pages_return_404_but_known_pages_return_200(self):
        import tempfile
        from config import Config
        with tempfile.TemporaryDirectory() as dist:
            with open(os.path.join(dist, "index.html"), "w", encoding="utf-8") as handle:
                handle.write("<html><head><title>Kaalyatri</title></head><body></body></html>")
            original = Config.FRONTEND_DIST
            Config.FRONTEND_DIST = dist
            try:
                for path in ("/", "/tours", "/tours/some-tour", "/destinations/uttarakhand", "/admin/login", "/policies/privacy-policy"):
                    self.assertEqual(self.client.get(path).status_code, 200, path)
                for path in ("/nope", "/wp-login.php", "/random/deep/path"):
                    response = self.client.get(path)
                    self.assertEqual(response.status_code, 404, path)
                    self.assertIn(b"<title>", response.data, path)
            finally:
                Config.FRONTEND_DIST = original

    def test_missing_image_files_are_not_offered(self):
        from catalog import media_available
        self.assertFalse(media_available("assets/images/itineraries/no-such-file.jpg"))
        self.assertFalse(media_available("assets/../../backend/.env"))
        self.assertTrue(media_available("assets/images/placeholder.jpg"))
        self.assertTrue(media_available("https://example.com/photo.jpg"))
        for tour in self.client.get("/api/tours").get_json():
            detail = self.client.get(f"/api/tours/{tour['slug']}").get_json()
            for photo in detail["gallery"]:
                self.assertTrue(media_available(photo["url"]), photo["url"])

    def test_booking_list_filters(self):
        reference = self.client.post("/api/bookings", json=self.booking_payload()).get_json()["data"]["reference"]
        rows = self.client.get(f"/api/admin/bookings?search={reference}", headers=self.auth("sales")).get_json()["data"]
        self.assertEqual([row["reference"] for row in rows], [reference])
        rows = self.client.get("/api/admin/bookings?status=pending", headers=self.auth("sales")).get_json()["data"]
        self.assertTrue(all(row["status"] == "pending" for row in rows))

    def test_public_itinerary_hides_placeholders(self):
        from catalog import FILLER_PREFIX, PLACEHOLDER_SPOTS
        for tour in self.client.get("/api/tours").get_json():
            for day in self.client.get(f"/api/tours/{tour['slug']}").get_json()["itineraries"]:
                for spot in day["spots"]:
                    self.assertNotIn(spot["name"], PLACEHOLDER_SPOTS)
                    self.assertFalse(spot["description"].startswith(FILLER_PREFIX), spot["name"])

    def test_generic_day_text_is_gone(self):
        for tour in self.client.get("/api/tours").get_json():
            for day in self.client.get(f"/api/tours/{tour['slug']}").get_json()["itineraries"]:
                self.assertNotEqual(day["meals"], "Breakfast & Dinner Included")
                self.assertNotEqual(day["stay"], "Verified Heritage / 4-Star Stay")

    def test_cards_carry_itinerary_photos_for_the_slideshow(self):
        cards = self.client.get("/api/tours").get_json()
        with_photos = [c for c in cards if c["previewImages"]]
        self.assertGreater(len(with_photos), len(cards) // 2)
        for card in with_photos:
            self.assertLessEqual(len(card["previewImages"]), 6)
            self.assertEqual(len(card["previewImages"]), len(set(card["previewImages"])))
            self.assertTrue(all(url.startswith("assets/images/spots/") for url in card["previewImages"]))
        home = self.client.get("/api/home").get_json()
        self.assertIn("previewImages", home["featuredPackages"][0])

    def test_no_tour_uses_the_van_photo(self):
        mp = [c for c in self.client.get("/api/tours").get_json() if c["location"] == "Madhya Pradesh"][0]
        self.assertNotIn("varanasi.jpg", mp["imageUrl"])
        detail = self.client.get(f"/api/tours/{mp['slug']}").get_json()
        self.assertTrue(detail["imageCredit"].startswith("Photo:"))

    def test_changing_a_cover_photo_clears_its_credit(self):
        region = self.client.post("/api/admin/regions", json={"name": f"Credit Region {self.run_id}", "imageUrl": "assets/images/placeholder.jpg"}, headers=self.auth()).get_json()["data"]
        from models import TravelRegion
        with self.app.app_context():
            row = db.session.get(TravelRegion, region["id"])
            row.image_credit = "Photo: A, CC0"
            db.session.commit()
        kept = self.client.put(f"/api/admin/regions/{region['id']}", json={"tagline": "x"}, headers=self.auth()).get_json()["data"]
        self.assertEqual(kept["imageCredit"], "Photo: A, CC0")
        changed = self.client.put(f"/api/admin/regions/{region['id']}", json={"imageUrl": "assets/images/faq-travel.jpg"}, headers=self.auth()).get_json()["data"]
        self.assertIsNone(changed["imageCredit"])
        self.client.delete(f"/api/admin/regions/{region['id']}", headers=self.auth())

    def test_old_routes_still_work(self):
        for path in ("/api/destinations", f"/api/destinations/{self.package_id}", "/api/categories", "/api/banners",
                     "/api/features", "/api/testimonials", "/api/faqs", "/api/gallery", "/api/stats", "/api/documents",
                     "/api/settings", "/api/settings/contact", f"/api/itineraries?destination_id={self.package_id}"):
            self.assertEqual(self.client.get(path).status_code, 200, path)


class AdminCrudTests(ApiTestCase):
    def crud_cycle(self, path, create, update, check_key):
        created = self.client.post(path, json=create, headers=self.auth())
        self.assertEqual(created.status_code, 201, created.get_data(as_text=True))
        item = created.get_json()["data"]
        self.assertTrue(any(row["id"] == item["id"] for row in self.client.get(path, headers=self.auth()).get_json()["data"]))
        updated = self.client.put(f"{path}/{item['id']}", json=update, headers=self.auth())
        self.assertEqual(updated.status_code, 200, updated.get_data(as_text=True))
        self.assertEqual(updated.get_json()["data"][check_key], update[check_key])
        deleted = self.client.delete(f"{path}/{item['id']}", headers=self.auth())
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.delete(f"{path}/{item['id']}", headers=self.auth()).status_code, 404)
        return item

    def test_region(self):
        item = self.crud_cycle("/api/admin/regions", {
            "name": f"Bali {self.run_id}", "tourType": "international", "country": "Indonesia",
            "highlights": ["Ubud", "Uluwatu"], "description": "Temples and rice terraces.",
        }, {"tagline": "Island of gods"}, "tagline")
        self.assertTrue(item["slug"].startswith("bali-"))
        self.assertEqual(item["highlights"], ["Ubud", "Uluwatu"])

    def test_region_partial_update_keeps_other_fields(self):
        item = self.client.post("/api/admin/regions", json={"name": f"Sikkim {self.run_id}", "description": "Keep me"}, headers=self.auth()).get_json()["data"]
        updated = self.client.put(f"/api/admin/regions/{item['id']}", json={"isFeatured": True}, headers=self.auth()).get_json()["data"]
        self.assertEqual(updated["description"], "Keep me")
        self.assertTrue(updated["isFeatured"])
        self.client.delete(f"/api/admin/regions/{item['id']}", headers=self.auth())

    def test_testimonial(self):
        self.crud_cycle("/api/admin/testimonials", {"name": "A B", "city": "Pune", "quote": "Great."}, {"quote": "Great trip."}, "quote")

    def test_feature(self):
        self.crud_cycle("/api/admin/features", {"title": "T", "text": "Some text"}, {"title": "T2"}, "title")

    def test_faq(self):
        self.crud_cycle("/api/admin/faqs", {"q": "Q?", "a": "A."}, {"a": "A2."}, "a")

    def test_package_image(self):
        self.crud_cycle("/api/admin/package-images", {"destinationId": self.package_id, "url": "assets/images/gallery/hampi.jpg"}, {"caption": "Hampi"}, "caption")

    def test_validation_rejects_bad_values(self):
        for path, payload in (
            ("/api/admin/regions", {"name": ""}),
            ("/api/admin/regions", {"name": "X", "tourType": "space"}),
            ("/api/admin/regions", {"name": "X", "imageUrl": "javascript:alert(1)"}),
            ("/api/admin/testimonials", {"name": "A", "city": "B", "quote": "C", "rating": 9}),
            ("/api/admin/departures", {"destinationId": self.package_id, "startDate": "bad"}),
            ("/api/admin/departures", {"destinationId": 999999, "startDate": future()}),
            ("/api/admin/departures", {"destinationId": self.package_id, "startDate": future(10), "endDate": future(5)}),
        ):
            res = self.client.post(path, json=payload, headers=self.auth())
            self.assertEqual(res.status_code, 400, payload)

    def test_package_lifecycle(self):
        region = self.client.post("/api/admin/regions", json={"name": f"Test Region {self.run_id}"}, headers=self.auth()).get_json()["data"]
        created = self.client.post("/api/admin/destinations", json={
            "name": f"Test Tour {self.run_id}", "priceInr": 12000, "durationDays": 5, "regionId": region["id"],
            "tourType": "domestic", "inclusions": ["Hotel", "Breakfast"], "exclusions": ["Flights"], "highlights": ["One", "Two"],
            "shortDescription": "Short", "description": "Long", "isFeatured": True,
        }, headers=self.auth())
        self.assertEqual(created.status_code, 201, created.get_data(as_text=True))
        tour = created.get_json()["data"]
        self.assertEqual(tour["slug"], f"test-tour-{self.run_id}")
        self.assertEqual(tour["highlights"], ["One", "Two"])

        public = self.client.get(f"/api/tours/{tour['slug']}").get_json()
        self.assertEqual(public["regionName"], region["name"])

        # Admin edits reach the public API immediately.
        self.client.put(f"/api/admin/destinations/{tour['id']}", json={"priceInr": 13500}, headers=self.auth())
        self.assertEqual(self.client.get(f"/api/tours/{tour['slug']}").get_json()["priceInr"], 13500)

        self.client.put(f"/api/admin/destinations/{tour['id']}", json={"isActive": False}, headers=self.auth())
        self.assertEqual(self.client.get(f"/api/tours/{tour['slug']}").status_code, 404)
        self.assertFalse(any(p["id"] == tour["id"] for p in self.client.get("/api/tours").get_json()))
        self.client.put(f"/api/admin/destinations/{tour['id']}", json={"isActive": True}, headers=self.auth())

        # Duplicate names get their own slug rather than failing.
        duplicate = self.client.post("/api/admin/destinations", json={
            "name": f"Test Tour {self.run_id}", "priceInr": 1, "durationDays": 1,
        }, headers=self.auth()).get_json()["data"]
        self.assertEqual(duplicate["slug"], f"test-tour-{self.run_id}-2")
        self.client.delete(f"/api/admin/destinations/{duplicate['id']}", headers=self.auth())

        # A package with a booking cannot be deleted.
        self.client.post("/api/bookings", json=self.booking_payload(destinationId=tour["id"]))
        self.assertEqual(self.client.delete(f"/api/admin/destinations/{tour['id']}", headers=self.auth()).status_code, 409)
        with self.app.app_context():
            Booking.query.filter_by(destination_id=tour["id"]).delete()
            db.session.commit()
        self.assertEqual(self.client.delete(f"/api/admin/destinations/{tour['id']}", headers=self.auth()).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/admin/regions/{region['id']}", headers=self.auth()).status_code, 200)

    def test_package_validation(self):
        for payload in ({"name": "No price", "durationDays": 3}, {"name": "X", "priceInr": -1, "durationDays": 3},
                        {"name": "X", "priceInr": 1, "durationDays": 0}, {"name": "X", "priceInr": "abc", "durationDays": 3},
                        {"name": "X", "priceInr": 1, "durationDays": 3, "regionId": 999999},
                        {"name": "X", "priceInr": 1, "durationDays": 3, "availability": "maybe"}):
            self.assertEqual(self.client.post("/api/admin/destinations", json=payload, headers=self.auth()).status_code, 400, payload)

    def test_older_routes_reject_malformed_input_without_500(self):
        res = self.client.post("/api/admin/banners", json={"title": 123, "imageUrl": 456}, headers=self.auth())
        self.assertEqual(res.status_code, 400)
        res = self.client.post("/api/admin/itineraries", json={"destinationId": "abc"}, headers=self.auth())
        self.assertEqual(res.status_code, 400)

    def test_itinerary_and_spot_crud(self):
        day = self.client.post("/api/admin/itineraries", json={
            "destinationId": self.package_id, "dayNumber": 99, "title": "Extra day", "description": "Test",
            "spots": [{"name": "Viewpoint"}],
        }, headers=self.auth())
        self.assertEqual(day.status_code, 201, day.get_data(as_text=True))
        day_id = day.get_json()["data"]["id"]
        spot = self.client.post(f"/api/admin/itineraries/{day_id}/spots", json={"name": "Temple"}, headers=self.auth())
        self.assertEqual(spot.status_code, 201)
        self.assertEqual(self.client.put(f"/api/admin/spots/{spot.get_json()['data']['id']}", json={"name": "Old temple"}, headers=self.auth()).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/admin/itineraries/{day_id}", headers=self.auth()).status_code, 200)

    def test_photo_credits_stay_correct(self):
        from models import ItinerarySpot
        day = self.client.post("/api/admin/itineraries", json={
            "destinationId": self.package_id, "dayNumber": 98, "title": "Credit day", "description": "Test",
            "spots": [{"name": "Viewpoint"}],
        }, headers=self.auth()).get_json()["data"]
        spot_id = day["spots"][0]["id"]
        with self.app.app_context():
            spot = db.session.get(ItinerarySpot, spot_id)
            spot.image_url, spot.image_credit, spot.image_source_url = "assets/images/placeholder.jpg", "Photo: A, CC0", "https://x.example"
            db.session.commit()

        # Saving the day keeps the credit.
        current = self.client.get(f"/api/admin/itineraries/{day['id']}", headers=self.auth()).get_json()["data"]
        saved = self.client.put(f"/api/admin/itineraries/{day['id']}", json={"spots": current["spots"]}, headers=self.auth()).get_json()["data"]
        self.assertEqual(saved["spots"][0]["imageCredit"], "Photo: A, CC0")

        # Changing the photo clears the credit. Editing other fields does not.
        new_id = saved["spots"][0]["id"]
        renamed = self.client.put(f"/api/admin/spots/{new_id}", json={"name": "Renamed"}, headers=self.auth()).get_json()["data"]
        self.assertEqual(renamed["imageCredit"], "Photo: A, CC0")
        changed = self.client.put(f"/api/admin/spots/{new_id}", json={"imageUrl": "assets/images/faq-travel.jpg"}, headers=self.auth()).get_json()["data"]
        self.assertEqual(changed["imageCredit"], "")
        self.client.delete(f"/api/admin/itineraries/{day['id']}", headers=self.auth())

    def test_settings_update_reaches_public_api(self):
        original = self.client.get("/api/settings/homepage").get_json()["data"]
        marker = f"Heading {self.run_id}"
        res = self.client.put("/api/admin/settings/homepage", json={"data": {**original, "heroTitle": marker}}, headers=self.auth("editor"))
        self.assertEqual(res.status_code, 200, res.get_data(as_text=True))
        self.assertEqual(self.client.get("/api/home").get_json()["content"]["heroTitle"], marker)
        self.client.put("/api/admin/settings/homepage", json={"data": original}, headers=self.auth())
        self.assertEqual(self.client.put("/api/admin/settings/nonsense", json={"a": 1}, headers=self.auth()).status_code, 400)

    def test_quotation_conversion_requires_real_details(self):
        created = self.client.post("/api/admin/quotations", json={
            "customerName": "Q", "customerPhone": "9820012345", "packageName": "P", "basePricePerPerson": 100, "paxCount": 1,
        }, headers=self.auth())
        self.assertEqual(created.status_code, 201, created.get_data(as_text=True))
        quote_id = created.get_json()["data"]["id"]
        res = self.client.post(f"/api/admin/quotations/{quote_id}/convert-to-booking", headers=self.auth())
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.client.delete(f"/api/admin/quotations/{quote_id}", headers=self.auth()).status_code, 200)


class DataIntegrityTests(ApiTestCase):
    def test_migration_preserved_existing_content(self):
        with self.app.app_context():
            self.assertGreaterEqual(Destination.query.count(), 19)
            self.assertGreaterEqual(Review.query.filter_by(is_approved=True).count(), 11)
            self.assertEqual(Destination.query.filter(Destination.slug.is_(None)).count(), 0)
            self.assertEqual(Booking.query.filter(Booking.reference.is_(None)).count(), 0)


if __name__ == "__main__":
    unittest.main()
