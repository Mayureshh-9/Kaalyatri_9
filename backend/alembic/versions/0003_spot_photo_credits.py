"""Photo credits for itinerary spots, and a logo that stays legible at header size.

Additive. Only rows still using the original logo path are repointed, so a logo uploaded by staff is kept.

Revision ID: 0003_spot_photo_credits
Revises: 0002_travel_platform
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0003_spot_photo_credits"
down_revision = "0002_travel_platform"
branch_labels = None
depends_on = None

OLD_LOGO = "assets/Kaalyatri.jpeg"
NEW_LOGO = "assets/logo-mark.jpg"


def _swap_logo(old, new):
    conn = op.get_bind()
    for key in ("header", "footer"):
        row = conn.execute(sa.text("SELECT data FROM site_settings WHERE key = :key"), {"key": key}).scalar()
        if isinstance(row, dict) and row.get("logoUrl") == old:
            row["logoUrl"] = new
            conn.execute(
                sa.text("UPDATE site_settings SET data = CAST(:data AS JSON) WHERE key = :key"),
                {"data": json.dumps(row), "key": key},
            )


def upgrade():
    op.add_column("itinerary_spots", sa.Column("image_credit", sa.String(300)))
    op.add_column("itinerary_spots", sa.Column("image_source_url", sa.String(500)))
    _swap_logo(OLD_LOGO, NEW_LOGO)


def downgrade():
    _swap_logo(NEW_LOGO, OLD_LOGO)
    op.drop_column("itinerary_spots", "image_source_url")
    op.drop_column("itinerary_spots", "image_credit")
