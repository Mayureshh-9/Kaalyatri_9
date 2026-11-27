"""Online payments with Razorpay.

Additive only: no existing column is changed or removed.
- bookings: total_amount (server-calculated), payment_status, client_request_id (stops double bookings).
- payments: Razorpay order and payment IDs, verification flag, failure reason, refund details.
- payment_events: one row per accepted webhook, so a repeated delivery is ignored.

Backfill: bookings that already have a payment marked Completed or Received (recorded by staff
offline) get payment_status = 'paid'. Nothing else is changed.

Revision ID: 0006_online_payments
Revises: 0005_cover_photo_credits
"""
import sqlalchemy as sa
from alembic import op

revision = "0006_online_payments"
down_revision = "0005_cover_photo_credits"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("bookings", sa.Column("total_amount", sa.Numeric(12, 2), nullable=True))
    op.add_column("bookings", sa.Column("payment_status", sa.String(20), nullable=False, server_default="unpaid"))
    op.add_column("bookings", sa.Column("client_request_id", sa.String(64), nullable=True))
    op.create_index("ix_bookings_payment_status", "bookings", ["payment_status"])
    op.create_unique_constraint("uq_bookings_client_request_id", "bookings", ["client_request_id"])

    op.add_column("payments", sa.Column("currency", sa.String(3), nullable=False, server_default="INR"))
    op.add_column("payments", sa.Column("razorpay_order_id", sa.String(64), nullable=True))
    op.add_column("payments", sa.Column("razorpay_payment_id", sa.String(64), nullable=True))
    op.add_column("payments", sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("payments", sa.Column("failure_reason", sa.String(500), nullable=True))
    op.add_column("payments", sa.Column("refund_id", sa.String(64), nullable=True))
    op.add_column("payments", sa.Column("refunded_amount", sa.Numeric(12, 2), nullable=False, server_default="0"))
    op.add_column("payments", sa.Column("updated_at", sa.DateTime(), nullable=True))
    op.create_unique_constraint("uq_payments_razorpay_order_id", "payments", ["razorpay_order_id"])
    op.create_unique_constraint("uq_payments_razorpay_payment_id", "payments", ["razorpay_payment_id"])

    op.create_table(
        "payment_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_key", sa.String(128), nullable=False),
        sa.Column("event_type", sa.String(60), nullable=False),
        sa.Column("received_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("event_key", name="uq_payment_events_event_key"),
    )

    op.execute(
        "UPDATE bookings SET payment_status = 'paid' WHERE id IN ("
        "SELECT booking_id FROM payments WHERE status IN ('Completed', 'Received'))"
    )


def downgrade():
    op.drop_table("payment_events")
    op.drop_constraint("uq_payments_razorpay_payment_id", "payments", type_="unique")
    op.drop_constraint("uq_payments_razorpay_order_id", "payments", type_="unique")
    for column in ("updated_at", "refunded_amount", "refund_id", "failure_reason", "verified",
                   "razorpay_payment_id", "razorpay_order_id", "currency"):
        op.drop_column("payments", column)
    op.drop_constraint("uq_bookings_client_request_id", "bookings", type_="unique")
    op.drop_index("ix_bookings_payment_status", table_name="bookings")
    for column in ("client_request_id", "payment_status", "total_amount"):
        op.drop_column("bookings", column)
