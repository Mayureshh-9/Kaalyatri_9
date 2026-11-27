"""Online payment tests.

Razorpay itself is replaced by a small fake at one point (payment_service._client), so these run offline.
Everything else runs for real: signature checks, amount checks, the database, webhook de-duplication and
the booking state changes. The live Razorpay Test Mode run is a separate manual step (see docs/PAYMENTS.md).

Run from backend/ with TEST_DATABASE_URL set, the same as test_api.py.
"""
import hashlib
import hmac
import json
import unittest
import uuid
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from test_api import ApiTestCase, future  # noqa: E402  (same database rules as the API tests)

from config import Config  # noqa: E402
from models import Booking, Destination, PackageDeparture, Payment, PaymentEvent, db  # noqa: E402

KEY_SECRET = "test_key_secret_for_unit_tests"
WEBHOOK_SECRET = "test_webhook_secret_for_unit_tests"


class _Orders:
    def __init__(self, parent):
        self.parent = parent

    def create(self, data):
        self.parent.orders.append(data)
        return {"id": "order_" + uuid.uuid4().hex[:14], "amount": data["amount"], "currency": data["currency"]}


class _Payments:
    def __init__(self, parent):
        self.parent = parent

    def fetch(self, payment_id):
        return self.parent.payments[payment_id]

    def refund(self, payment_id, data):
        self.parent.refunds.append((payment_id, data))
        return {"id": "rfnd_" + uuid.uuid4().hex[:14], "amount": data["amount"]}


class FakeRazorpay:
    """Records what the app asked Razorpay for. Payment entities are set by each test to what Razorpay would report."""

    def __init__(self):
        self.orders = []
        self.refunds = []
        self.payments = {}
        self.order = _Orders(self)
        self.payment = _Payments(self)


def captured_entity(payment_id, order_id, paise, status="captured"):
    return {"id": payment_id, "order_id": order_id, "amount": paise, "currency": "INR", "status": status, "method": "upi"}


class PaymentTestCase(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.fake = FakeRazorpay()
        # Razorpay event and refund ids are stored, so each test uses its own, to stay re-runnable.
        self.tag = uuid.uuid4().hex[:10]
        patches = [
            mock.patch.object(Config, "PAYMENTS_ENABLED", True),
            mock.patch.object(Config, "RAZORPAY_KEY_ID", "rzp_test_unit"),
            mock.patch.object(Config, "RAZORPAY_KEY_SECRET", KEY_SECRET),
            mock.patch.object(Config, "RAZORPAY_WEBHOOK_SECRET", WEBHOOK_SECRET),
            mock.patch("payment_service._client", return_value=self.fake),
        ]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    # ----- helpers -----
    def checkout_payload(self, **overrides):
        payload = self.booking_payload(clientRequestId=uuid.uuid4().hex, amount=1)  # a browser amount must be ignored
        payload.update(overrides)
        return payload

    def start_checkout(self, **overrides):
        return self.client.post("/api/checkout/bookings", json=self.checkout_payload(**overrides))

    def package_price(self):
        with self.app.app_context():
            return Destination.query.get(self.package_id).price_inr

    def sign(self, order_id, payment_id):
        return hmac.new(KEY_SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()

    def verify(self, order_id, payment_id, signature=None):
        return self.client.post("/api/payments/verify", json={
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature if signature is not None else self.sign(order_id, payment_id),
        })

    def webhook(self, event, event_id=None, signature=None, body=None):
        raw = body if body is not None else json.dumps(event).encode()
        sig = signature if signature is not None else hmac.new(WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()
        headers = {"X-Razorpay-Signature": sig}
        if event_id:
            headers["X-Razorpay-Event-Id"] = f"{self.tag}-{event_id}"
        return self.client.post("/api/payments/webhook", data=raw, headers=headers, content_type="application/json")

    def db_booking(self, reference):
        with self.app.app_context():
            booking = Booking.query.filter_by(reference=reference).first()
            return {
                "payment_status": booking.payment_status,
                "status": booking.status,
                "admin_notes": booking.admin_notes or "",
                "total": float(booking.total_amount) if booking.total_amount is not None else None,
                "payments": [(p.status, p.razorpay_payment_id, p.verified) for p in booking.payments],
            }

    def booking_count(self):
        with self.app.app_context():
            return Booking.query.count()


class CheckoutTests(PaymentTestCase):
    def test_amount_is_calculated_on_the_server(self):
        res = self.start_checkout(adults=2, children=1)
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))
        data = res.get_json()["data"]
        expected = Decimal(self.package_price()) * 3
        self.assertEqual(data["amount"], int(expected * 100))  # paise; the posted "amount": 1 was ignored
        self.assertEqual(data["currency"], "INR")
        self.assertEqual(data["keyId"], "rzp_test_unit")
        self.assertNotIn("KEY_SECRET", json.dumps(data))
        self.assertEqual(self.fake.orders[-1]["amount"], int(expected * 100))
        booking = self.db_booking(data["reference"])
        self.assertEqual(booking["payment_status"], "pending")
        self.assertEqual(booking["status"], "pending")
        self.assertEqual(booking["total"], float(expected))

    def test_departure_price_overrides_package_price(self):
        with self.app.app_context():
            departure = PackageDeparture(
                destination_id=self.package_id, start_date=date.today() + timedelta(days=90),
                price_inr=Decimal("12345.00"), seats_total=50,
            )
            db.session.add(departure)
            db.session.commit()
            departure_id = departure.id
        res = self.start_checkout(adults=1, children=0, departureId=departure_id, travelDate=None)
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))
        self.assertEqual(res.get_json()["data"]["amount"], 1234500)

    def test_same_click_twice_returns_the_same_booking(self):
        payload = self.checkout_payload()
        first = self.client.post("/api/checkout/bookings", json=payload).get_json()["data"]
        before = self.booking_count()
        second = self.client.post("/api/checkout/bookings", json=payload).get_json()["data"]
        self.assertEqual(first["reference"], second["reference"])
        self.assertEqual(first["orderId"], second["orderId"], "an open order is reused, not recreated")
        self.assertEqual(self.booking_count(), before)
        self.assertEqual(len(self.fake.orders), 1)

    def test_reused_request_id_with_other_email_is_refused(self):
        payload = self.checkout_payload()
        self.client.post("/api/checkout/bookings", json=payload)
        payload["email"] = "someone.else@example.com"
        res = self.client.post("/api/checkout/bookings", json=payload)
        self.assertEqual(res.status_code, 409)

    def test_changed_details_on_a_repeat_are_refused_so_an_old_amount_is_never_charged(self):
        payload = self.checkout_payload(adults=2, children=0)
        first = self.client.post("/api/checkout/bookings", json=payload).get_json()["data"]
        payload["adults"] = 4  # the visitor changed the group size and sent the same request id
        res = self.client.post("/api/checkout/bookings", json=payload)
        self.assertEqual(res.status_code, 409)
        self.assertEqual(self.db_booking(first["reference"])["total"], float(Decimal(self.package_price()) * 2))

    def test_missing_or_malformed_request_id_is_refused(self):
        for value in (None, "", "short", "has spaces in it at all!"):
            payload = self.checkout_payload()
            payload["clientRequestId"] = value
            self.assertEqual(self.client.post("/api/checkout/bookings", json=payload).status_code, 400, value)

    def test_honeypot_creates_nothing(self):
        before = self.booking_count()
        res = self.start_checkout(website="http://spam.example")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(self.booking_count(), before)
        self.assertEqual(self.fake.orders, [])

    def test_payments_off_returns_clear_message_and_no_booking(self):
        before = self.booking_count()
        with mock.patch.object(Config, "PAYMENTS_ENABLED", False):
            res = self.start_checkout()
        self.assertEqual(res.status_code, 503)
        self.assertIn("booking request", res.get_json()["error"])
        self.assertEqual(self.booking_count(), before)

    def test_razorpay_failure_keeps_booking_and_allows_retry(self):
        class Broken:
            def create(self, data):
                raise RuntimeError("network down")
        payload = self.checkout_payload()
        with mock.patch.object(self.fake, "order", Broken()):
            res = self.client.post("/api/checkout/bookings", json=payload)
        self.assertEqual(res.status_code, 502)
        # The booking exists as unpaid, so the same click later reuses it.
        res = self.client.post("/api/checkout/bookings", json=payload)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(self.fake.orders), 1)


class VerificationTests(PaymentTestCase):
    def setUp(self):
        super().setUp()
        self.checkout = self.start_checkout().get_json()["data"]
        self.order_id = self.checkout["orderId"]
        self.amount_paise = self.checkout["amount"]

    def test_valid_signature_and_matching_capture_marks_paid_and_confirms(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, self.order_id, self.amount_paise)
        res = self.verify(self.order_id, pay_id)
        self.assertEqual(res.status_code, 200, res.get_data(as_text=True))
        booking = self.db_booking(self.checkout["reference"])
        self.assertEqual(booking["payment_status"], "paid")
        self.assertEqual(booking["status"], "confirmed")
        self.assertEqual(booking["payments"], [("paid", pay_id, True)])

    def test_repeated_verification_changes_nothing(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, self.order_id, self.amount_paise)
        self.verify(self.order_id, pay_id)
        res = self.verify(self.order_id, pay_id)
        self.assertEqual(res.status_code, 200)
        booking = self.db_booking(self.checkout["reference"])
        self.assertEqual(len(booking["payments"]), 1)
        self.assertEqual(booking["admin_notes"], "")

    def test_bad_signature_is_rejected_and_never_paid(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, self.order_id, self.amount_paise)
        res = self.verify(self.order_id, pay_id, signature="0" * 64)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "pending")

    def test_browser_success_without_a_real_signature_does_not_pay(self):
        res = self.verify(self.order_id, "pay_made_up_by_browser", signature="")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.fake.payments, {})
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "pending")

    def test_capture_for_a_different_amount_is_not_marked_paid(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, self.order_id, self.amount_paise - 100)
        res = self.verify(self.order_id, pay_id)
        self.assertEqual(res.status_code, 409)
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "pending")

    def test_payment_from_another_order_is_rejected(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, "order_someone_else", self.amount_paise)
        self.assertEqual(self.verify(self.order_id, pay_id).status_code, 400)

    def test_authorised_but_not_captured_is_pending(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, self.order_id, self.amount_paise, status="authorized")
        res = self.verify(self.order_id, pay_id)
        self.assertEqual(res.status_code, 202)
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "pending")

    def test_failed_payment_is_not_paid(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, self.order_id, self.amount_paise, status="failed")
        self.assertEqual(self.verify(self.order_id, pay_id).status_code, 402)
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "pending")

    def test_second_successful_payment_on_same_order_is_flagged_for_staff(self):
        first = "pay_" + uuid.uuid4().hex[:14]
        second = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[first] = captured_entity(first, self.order_id, self.amount_paise)
        self.fake.payments[second] = captured_entity(second, self.order_id, self.amount_paise)
        self.verify(self.order_id, first)
        self.verify(self.order_id, second)
        booking = self.db_booking(self.checkout["reference"])
        self.assertEqual(booking["payment_status"], "paid")
        self.assertIn(second, booking["admin_notes"])
        self.assertEqual(len(booking["payments"]), 1)


class WebhookTests(PaymentTestCase):
    def setUp(self):
        super().setUp()
        self.checkout = self.start_checkout().get_json()["data"]
        self.order_id = self.checkout["orderId"]
        self.amount_paise = self.checkout["amount"]

    def captured_event(self, pay_id, event="payment.captured"):
        return {"event": event, "payload": {"payment": {"entity": captured_entity(pay_id, self.order_id, self.amount_paise)}}}

    def failed_event(self, pay_id, reason="Card declined by bank"):
        entity = {"id": pay_id, "order_id": self.order_id, "amount": self.amount_paise, "status": "failed", "error_description": reason}
        return {"event": "payment.failed", "payload": {"payment": {"entity": entity}}}

    def test_bad_webhook_signature_is_rejected(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        res = self.webhook(self.captured_event(pay_id), event_id="evt_1", signature="bad")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "pending")

    def test_capture_without_the_browser_still_marks_paid(self):
        # The customer's browser was interrupted after paying. The webhook alone is enough.
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        res = self.webhook(self.captured_event(pay_id), event_id="evt_capture_1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "paid")

    def test_same_webhook_delivered_many_times_is_processed_once(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        results = [self.webhook(self.captured_event(pay_id), event_id="evt_dup").get_json()["result"] for _ in range(4)]
        self.assertEqual(results, ["processed", "duplicate", "duplicate", "duplicate"])
        booking = self.db_booking(self.checkout["reference"])
        self.assertEqual(booking["payments"], [("paid", pay_id, True)])
        with self.app.app_context():
            self.assertEqual(PaymentEvent.query.filter_by(event_key=f"{self.tag}-evt_dup").count(), 1)

    def test_same_event_without_an_event_id_is_still_recognised(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        body = json.dumps(self.captured_event(pay_id)).encode()
        first = self.webhook(self.captured_event(pay_id), body=body).get_json()["result"]
        second = self.webhook(self.captured_event(pay_id), body=body).get_json()["result"]
        self.assertEqual((first, second), ("processed", "duplicate"))

    def test_failure_then_later_success_ends_as_paid(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.webhook(self.failed_event("pay_failed_1"), event_id="evt_fail")
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "failed")
        self.webhook(self.captured_event(pay_id), event_id="evt_ok")
        booking = self.db_booking(self.checkout["reference"])
        self.assertEqual(booking["payment_status"], "paid")
        self.assertEqual(booking["status"], "confirmed")

    def test_failure_after_success_is_ignored(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.webhook(self.captured_event(pay_id), event_id="evt_ok_first")
        self.webhook(self.failed_event("pay_failed_late"), event_id="evt_fail_late")
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "paid")

    def test_webhook_for_unknown_order_is_accepted_and_ignored(self):
        event = self.captured_event("pay_unknown")
        event["payload"]["payment"]["entity"]["order_id"] = "order_unknown"
        self.assertEqual(self.webhook(event, event_id="evt_unknown").status_code, 200)

    def test_mismatched_amount_is_recorded_for_staff_not_retried(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        event = self.captured_event(pay_id)
        event["payload"]["payment"]["entity"]["amount"] = self.amount_paise - 500
        res = self.webhook(event, event_id="evt_mismatch")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "pending")
        with self.app.app_context():
            self.assertEqual(PaymentEvent.query.filter_by(event_key=f"{self.tag}-evt_mismatch").count(), 1)


class RetryAndStatusTests(PaymentTestCase):
    def setUp(self):
        super().setUp()
        self.payload = self.checkout_payload()
        self.checkout = self.client.post("/api/checkout/bookings", json=self.payload).get_json()["data"]
        self.reference = self.checkout["reference"]

    def fail_once(self):
        event = {"event": "payment.failed", "payload": {"payment": {"entity": {
            "id": "pay_failed_retry", "order_id": self.checkout["orderId"], "amount": self.checkout["amount"],
            "status": "failed", "error_description": "Payment cancelled by user",
        }}}}
        self.webhook(event, event_id="evt_retry_fail_" + uuid.uuid4().hex)

    def test_retry_after_failure_makes_a_new_order_for_the_same_booking(self):
        self.fail_once()
        before = self.booking_count()
        res = self.client.post(f"/api/bookings/{self.reference}/payment-order", json={"email": self.payload["email"]})
        self.assertEqual(res.status_code, 200, res.get_data(as_text=True))
        retry = res.get_json()["data"]
        self.assertEqual(retry["reference"], self.reference)
        self.assertNotEqual(retry["orderId"], self.checkout["orderId"])
        self.assertEqual(self.booking_count(), before, "a retry never creates a second booking")
        self.assertEqual(retry["amount"], self.checkout["amount"])

    def test_retry_with_wrong_email_is_not_found(self):
        res = self.client.post(f"/api/bookings/{self.reference}/payment-order", json={"email": "other@example.com"})
        self.assertEqual(res.status_code, 404)

    def test_retry_on_a_paid_booking_is_refused(self):
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, self.checkout["orderId"], self.checkout["amount"])
        self.verify(self.checkout["orderId"], pay_id)
        res = self.client.post(f"/api/bookings/{self.reference}/payment-order", json={"email": self.payload["email"]})
        self.assertEqual(res.status_code, 409)

    def test_status_needs_the_booking_email_and_hides_internal_notes(self):
        self.assertEqual(self.client.post(f"/api/bookings/{self.reference}/status", json={}).status_code, 404)
        res = self.client.post(f"/api/bookings/{self.reference}/status", json={"email": self.payload["email"]})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()["data"]
        self.assertEqual(data["paymentStatus"], "pending")
        self.assertNotIn("adminNotes", data)
        self.assertNotIn("email", data)
        self.assertNotIn("phone", data)

    def test_a_status_lookup_never_shows_a_paid_booking_before_verification(self):
        data = self.client.post(f"/api/bookings/{self.reference}/status", json={"email": self.payload["email"]}).get_json()["data"]
        self.assertNotEqual(data["paymentStatus"], "paid")


class RefundTests(PaymentTestCase):
    def setUp(self):
        super().setUp()
        self.checkout = self.start_checkout().get_json()["data"]
        self.pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[self.pay_id] = captured_entity(self.pay_id, self.checkout["orderId"], self.checkout["amount"])
        self.verify(self.checkout["orderId"], self.pay_id)
        with self.app.app_context():
            self.payment_id = Payment.query.filter_by(razorpay_payment_id=self.pay_id).first().id

    def refund(self, role="admin", **body):
        return self.client.post(f"/api/admin/payments/{self.payment_id}/refund", json=body, headers=self.auth(role))

    def test_only_the_main_admin_can_refund(self):
        self.assertEqual(self.refund(role="sales").status_code, 403)
        self.assertEqual(self.refund(role="editor").status_code, 403)
        self.assertEqual(self.fake.refunds, [])

    def test_partial_refund_is_sent_in_paise_and_recorded(self):
        res = self.refund(amount=100)
        self.assertEqual(res.status_code, 200, res.get_data(as_text=True))
        self.assertEqual(self.fake.refunds[-1], (self.pay_id, {"amount": 10000, "notes": mock.ANY}))
        with self.app.app_context():
            payment = Payment.query.get(self.payment_id)
            self.assertEqual(payment.refunded_amount, Decimal("100"))
            self.assertEqual(payment.status, "paid")
        self.assertEqual(self.db_booking(self.checkout["reference"])["payment_status"], "paid")

    def test_refund_more_than_was_paid_is_refused(self):
        too_much = float(self.checkout["amount"]) / 100 + 1
        self.assertEqual(self.refund(amount=too_much).status_code, 400)
        self.assertEqual(self.fake.refunds, [])

    def test_refund_amount_must_be_a_number(self):
        self.assertEqual(self.refund(amount="lots").status_code, 400)

    def test_full_refund_marks_booking_refunded_and_webhook_does_not_double_count(self):
        res = self.refund()
        self.assertEqual(res.status_code, 200)
        refund_id = res.get_json()["data"]["payments"][-1]["refundId"]
        self.assertTrue(refund_id)
        amount = self.checkout["amount"]
        event = {"event": "refund.processed", "payload": {"refund": {"entity": {
            "id": refund_id, "payment_id": self.pay_id, "amount": amount,
        }}}}
        self.assertEqual(self.webhook(event, event_id="evt_refund_1").get_json()["result"], "processed")
        booking = self.db_booking(self.checkout["reference"])
        self.assertEqual(booking["payment_status"], "refunded")
        with self.app.app_context():
            payment = Payment.query.get(self.payment_id)
            self.assertEqual(payment.refunded_amount, Decimal(amount) / 100)
            self.assertEqual(payment.status, "refunded")

    def test_refund_arriving_by_webhook_is_recorded_once(self):
        event = {"event": "refund.processed", "payload": {"refund": {"entity": {
            "id": f"rfnd_dash_{self.tag}", "payment_id": self.pay_id, "amount": 5000,
        }}}}
        self.webhook(event, event_id="evt_refund_a")
        self.webhook(event, event_id="evt_refund_b")  # a different delivery of the same refund
        with self.app.app_context():
            self.assertEqual(Payment.query.get(self.payment_id).refunded_amount, Decimal("50"))


class AdminListTests(PaymentTestCase):
    def test_admin_can_filter_bookings_by_payment_status(self):
        self.start_checkout()
        res = self.client.get("/api/admin/bookings?paymentStatus=pending", headers=self.auth())
        self.assertEqual(res.status_code, 200)
        rows = res.get_json()["data"]
        self.assertTrue(rows)
        self.assertTrue(all(row["paymentStatus"] == "pending" for row in rows))
        self.assertIn("payments", rows[0])
        self.assertIn("totalAmount", rows[0])

    def test_payment_list_is_for_staff_and_shows_tracking_details(self):
        checkout = self.start_checkout().get_json()["data"]
        pay_id = "pay_" + uuid.uuid4().hex[:14]
        self.fake.payments[pay_id] = captured_entity(pay_id, checkout["orderId"], checkout["amount"], status="failed")
        self.webhook({"event": "payment.failed", "payload": {"payment": {"entity": {
            "id": pay_id, "order_id": checkout["orderId"], "amount": checkout["amount"],
            "status": "failed", "error_description": "Card declined",
        }}}}, event_id="evt_list_fail")
        self.assertEqual(self.client.get("/api/admin/payments").status_code, 401)
        res = self.client.get("/api/admin/payments?status=failed", headers=self.auth("sales"))
        self.assertEqual(res.status_code, 200)
        rows = res.get_json()["data"]
        self.assertTrue(rows)
        self.assertTrue(all(row["status"] == "failed" for row in rows))
        self.assertIn("Card declined", [row["failureReason"] for row in rows])
        self.assertIn("bookingReference", rows[0])
        self.assertIn("razorpayOrderId", rows[0])


if __name__ == "__main__":
    unittest.main()
