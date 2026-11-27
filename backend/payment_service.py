"""Razorpay payments: orders, signature checks, webhooks and refunds.

Rules this module enforces:
- The amount is worked out here from the database. The browser's amount is never used.
- A booking becomes paid only after a valid signature from Razorpay, or a payment that Razorpay's API
  reports as captured with the expected amount. A browser message alone never marks a booking paid.
- Every webhook and every refund is recorded once (payment_events), so repeats change nothing.
"""
import hashlib
import hmac
import json
import logging
from decimal import ROUND_HALF_UP, Decimal

import razorpay
from sqlalchemy.exc import IntegrityError

from config import Config
from models import RECEIVED_STATUSES, Booking, Payment, PaymentEvent, db

log = logging.getLogger(__name__)
CURRENCY = "INR"
PENDING_MESSAGE = "Your payment is being confirmed. We will update this booking as soon as the bank confirms it."


class PaymentError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def to_paise(amount) -> int:
    return int((Decimal(amount) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def expected_total(package, departure, travellers: int) -> Decimal:
    """Per-person price (departure price if the departure has one) times everyone travelling."""
    per_person = departure.price_inr if departure is not None and departure.price_inr is not None else package.price_inr
    if per_person is None:
        raise PaymentError("Online payment is not available for this tour yet. Please send a booking request instead.", 409)
    return (Decimal(per_person) * travellers).quantize(Decimal("0.01"))


def _client():
    if not Config.PAYMENTS_ENABLED:
        raise PaymentError("Online payment is not available right now. Please send a booking request instead.", 503)
    return razorpay.Client(auth=(Config.RAZORPAY_KEY_ID, Config.RAZORPAY_KEY_SECRET))


def _hmac_sha256(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def checkout_signature_valid(order_id: str, payment_id: str, signature: str) -> bool:
    """Razorpay signs "order_id|payment_id" with the key secret."""
    if not (order_id and payment_id and signature):
        return False
    expected = _hmac_sha256(Config.RAZORPAY_KEY_SECRET, f"{order_id}|{payment_id}".encode())
    return hmac.compare_digest(expected, signature)


def webhook_signature_valid(body: bytes, signature: str) -> bool:
    """Razorpay signs the raw request body with the webhook secret, which is separate from the key secret."""
    if not Config.RAZORPAY_WEBHOOK_SECRET:
        raise PaymentError("Webhooks are not configured on this server.", 503)
    if not signature:
        return False
    return hmac.compare_digest(_hmac_sha256(Config.RAZORPAY_WEBHOOK_SECRET, body), signature)


def _record_once(key: str, kind: str) -> bool:
    """Returns False if this key was already processed. A savepoint keeps a race from breaking the session."""
    try:
        with db.session.begin_nested():
            db.session.add(PaymentEvent(event_key=key, event_type=kind))
    except IntegrityError:
        return False
    return True


def ensure_order(booking: Booking) -> Payment:
    """Returns an open order for the booking, reusing one that is still waiting for payment."""
    if booking.status == "cancelled":
        raise PaymentError("This booking has been cancelled.", 409)
    if booking.payment_status == "paid":
        raise PaymentError("This booking is already paid. Thank you!", 409)

    total = booking.total_amount
    if total is None:
        raise PaymentError("This booking has no price yet. Please contact our team.", 409)

    open_payment = (
        Payment.query.filter_by(booking_id=booking.id, status="created")
        .order_by(Payment.id.desc())
        .first()
    )
    if open_payment and open_payment.amount == total:
        return open_payment

    try:
        order = _client().order.create({
            "amount": to_paise(total),
            "currency": CURRENCY,
            "receipt": booking.reference,
            "notes": {"booking_reference": booking.reference},
        })
    except PaymentError:
        raise
    except Exception:
        log.exception("Razorpay could not create an order for %s", booking.reference)
        raise PaymentError("We could not start the payment just now. Please try again in a minute.", 502)

    payment = Payment(
        booking_id=booking.id,
        amount=total,
        status="created",
        transaction_id=order["id"],
        payment_method="Razorpay",
        currency=CURRENCY,
        razorpay_order_id=order["id"],
    )
    db.session.add(payment)
    booking.payment_status = "pending"
    db.session.commit()
    return payment


def checkout_payload(booking: Booking, payment: Payment) -> dict:
    return {
        "reference": booking.reference,
        "orderId": payment.razorpay_order_id,
        "amount": to_paise(payment.amount),
        "currency": payment.currency,
        "keyId": Config.RAZORPAY_KEY_ID,
        "name": Config.COMPANY_NAME,
        "description": f"{booking.destination.name if booking.destination else 'Tour'} ({booking.reference})",
        "prefill": {"name": booking.full_name, "email": booking.email, "contact": booking.phone},
        "paymentStatus": booking.payment_status,
    }


def _confirm_booking(booking: Booking) -> None:
    """Paid means the seat is wanted. Confirm it if the departure still has room, otherwise leave it for staff."""
    if booking.status in ("confirmed", "completed"):
        return
    departure = booking.departure
    if departure is not None and departure.seats_left is not None and booking.travelers > departure.seats_left:
        note = "Paid online, but the departure no longer has enough seats. Please contact the customer."
        booking.admin_notes = f"{booking.admin_notes}\n{note}" if booking.admin_notes else note
        return
    booking.status = "confirmed"


def mark_paid(payment: Payment, razorpay_payment_id: str, paid_paise: int, method: str | None) -> bool:
    """Marks the payment as received. Returns False if it was already recorded."""
    if payment.verified and payment.razorpay_payment_id == razorpay_payment_id:
        return False
    if paid_paise != to_paise(payment.amount):
        raise PaymentError("The amount paid does not match the booking.", 409)
    if payment.status == "paid":
        # A second successful payment on an order we already marked paid. Money needs checking by staff.
        note = f"Second payment {razorpay_payment_id} received for {payment.razorpay_order_id}. Refund it or check with the customer."
        booking = payment.booking
        booking.admin_notes = f"{booking.admin_notes}\n{note}" if booking.admin_notes else note
        log.warning(note)
        return False

    payment.status = "paid"
    payment.verified = True
    payment.razorpay_payment_id = razorpay_payment_id
    payment.transaction_id = razorpay_payment_id
    payment.payment_method = method or payment.payment_method
    payment.failure_reason = None
    booking = payment.booking
    booking.payment_status = "paid"
    _confirm_booking(booking)
    return True


def mark_failed(payment: Payment, reason: str) -> None:
    if payment.status == "paid":
        return
    payment.status = "failed"
    payment.failure_reason = (reason or "The payment was not completed.")[:500]
    payment.booking.payment_status = "failed"


def verify_checkout(order_id: str, payment_id: str, signature: str) -> Payment:
    """Called by the browser after Razorpay Checkout succeeds. Checks the signature, then asks Razorpay."""
    if not checkout_signature_valid(order_id, payment_id, signature):
        log.warning("Rejected checkout signature for order %s", order_id)
        raise PaymentError("We could not verify this payment. If money was taken, our team will check it.", 400)

    payment = Payment.query.filter_by(razorpay_order_id=order_id).first()
    if payment is None:
        raise PaymentError("We could not find that payment.", 404)
    if payment.verified and payment.razorpay_payment_id == payment_id:
        return payment

    try:
        remote = _client().payment.fetch(payment_id)
    except PaymentError:
        raise
    except Exception:
        log.exception("Razorpay could not fetch payment %s", payment_id)
        raise PaymentError("We could not confirm the payment with the bank yet. Please check again shortly.", 502)

    if remote.get("order_id") != order_id:
        raise PaymentError("This payment does not belong to that order.", 400)
    if remote.get("status") == "captured":
        mark_paid(payment, payment_id, int(remote["amount"]), remote.get("method"))
        db.session.commit()
        return payment
    if remote.get("status") == "authorized":
        # The bank has approved but not captured yet. The webhook will finish this.
        payment.booking.payment_status = "pending"
        db.session.commit()
        raise PaymentError(PENDING_MESSAGE, 202)
    raise PaymentError("That payment was not completed.", 402)


def webhook_event_key(headers, body: bytes) -> str:
    """Razorpay's event id when it sends one, otherwise a hash of the body, so a repeat is still recognised."""
    return headers.get("X-Razorpay-Event-Id") or hashlib.sha256(body).hexdigest()


def handle_webhook(body: bytes, signature: str, event_key: str) -> str:
    """Processes one webhook. Returns "duplicate" for a repeat delivery, otherwise "processed"."""
    if not webhook_signature_valid(body, signature):
        raise PaymentError("Invalid webhook signature.", 400)
    try:
        event = json.loads(body)
    except ValueError:
        raise PaymentError("Webhook body is not JSON.", 400)

    kind = event.get("event", "")
    if not _record_once(event_key, kind):
        return "duplicate"

    payload = event.get("payload", {})
    try:
        if kind in ("payment.captured", "order.paid"):
            entity = payload.get("payment", {}).get("entity", {})
            _webhook_captured(entity)
        elif kind == "payment.failed":
            entity = payload.get("payment", {}).get("entity", {})
            _webhook_failed(entity)
        elif kind == "refund.processed":
            entity = payload.get("refund", {}).get("entity", {})
            apply_refund(entity.get("payment_id"), entity.get("id"), int(entity.get("amount", 0)))
        db.session.commit()
    except PaymentError as exc:
        # Not something a retry will fix (for example an amount mismatch). Keep the record and tell staff.
        db.session.rollback()
        log.error("Webhook %s needs staff attention: %s", event_key, exc.message)
        _record_once(event_key, kind)
        db.session.commit()
    return "processed"


def _webhook_captured(entity: dict) -> None:
    payment = Payment.query.filter_by(razorpay_order_id=entity.get("order_id")).first()
    if payment is None:
        log.warning("Captured payment %s has no matching order", entity.get("id"))
        return
    mark_paid(payment, entity["id"], int(entity["amount"]), entity.get("method"))


def _webhook_failed(entity: dict) -> None:
    payment = Payment.query.filter_by(razorpay_order_id=entity.get("order_id")).first()
    if payment is None:
        return
    reason = entity.get("error_description") or entity.get("error_reason")
    mark_failed(payment, reason)


def apply_refund(razorpay_payment_id: str, refund_id: str, refunded_paise: int) -> None:
    """Records a refund once, whether it came from the admin panel or from a webhook."""
    if not razorpay_payment_id or not refund_id:
        return
    if not _record_once(f"refund:{refund_id}", "refund"):
        return
    payment = Payment.query.filter_by(razorpay_payment_id=razorpay_payment_id).first()
    if payment is None:
        log.warning("Refund %s has no matching payment", refund_id)
        return
    payment.refunded_amount = (payment.refunded_amount or Decimal("0")) + Decimal(refunded_paise) / 100
    payment.refund_id = refund_id
    if payment.refunded_amount >= payment.amount:
        payment.status = "refunded"
    booking = payment.booking
    received = [p for p in booking.payments if p.status in RECEIVED_STATUSES]
    if received and all(p.status == "refunded" for p in received):
        booking.payment_status = "refunded"


def refund_payment(payment: Payment, amount: Decimal | None, actor: str) -> dict:
    """Starts a full or partial refund through Razorpay and records it."""
    if payment.status not in ("paid", "refunded") or not payment.razorpay_payment_id:
        raise PaymentError("Only a successful online payment can be refunded.", 409)
    refundable = payment.amount - (payment.refunded_amount or Decimal("0"))
    amount = refundable if amount is None else Decimal(amount).quantize(Decimal("0.01"))
    if amount <= 0 or amount > refundable:
        raise PaymentError(f"The refund must be more than 0 and at most {refundable:.2f}.", 400)

    try:
        refund = _client().payment.refund(payment.razorpay_payment_id, {
            "amount": to_paise(amount),
            "notes": {"booking_reference": payment.booking.reference, "requested_by": actor},
        })
    except PaymentError:
        raise
    except Exception:
        log.exception("Razorpay refund failed for payment %s", payment.razorpay_payment_id)
        raise PaymentError("The refund could not be started with Razorpay. Nothing was changed.", 502)

    apply_refund(payment.razorpay_payment_id, refund["id"], to_paise(amount))
    db.session.commit()
    return refund


def booking_status_payload(booking: Booking) -> dict:
    """What the customer may see about their booking. Never includes secrets or internal notes."""
    return {
        "reference": booking.reference,
        "status": booking.status,
        "paymentStatus": booking.payment_status,
        "destinationName": booking.destination.name if booking.destination else None,
        "travelDate": booking.travel_date.isoformat() if booking.travel_date else None,
        "travelers": booking.travelers,
        "totalAmount": float(booking.total_amount) if booking.total_amount is not None else None,
        "amountPaid": float(booking.amount_paid()),
        "payments": [
            {
                "amount": float(p.amount),
                "currency": p.currency,
                "status": p.status,
                "paymentId": p.razorpay_payment_id,
                "failureReason": p.failure_reason,
                "createdAt": p.created_at.isoformat() if p.created_at else None,
            }
            for p in sorted(booking.payments, key=lambda p: p.id)
        ],
    }
