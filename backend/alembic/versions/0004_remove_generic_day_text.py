"""Clear the same auto-filled meal and stay text from itinerary days.

These two exact phrases were bulk-filled by a script on 45 days. Days with their own specific text are not touched.

Revision ID: 0004_remove_generic_day_text
Revises: 0003_spot_photo_credits
"""
import sqlalchemy as sa
from alembic import op

revision = "0004_remove_generic_day_text"
down_revision = "0003_spot_photo_credits"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    conn.execute(sa.text("UPDATE tour_itineraries SET meals = NULL WHERE meals = 'Breakfast & Dinner Included'"))
    conn.execute(sa.text("UPDATE tour_itineraries SET stay = NULL WHERE stay = 'Verified Heritage / 4-Star Stay'"))


def downgrade():
    # The text was generic filler, and which rows had it is not recorded, so there is nothing to restore.
    pass
