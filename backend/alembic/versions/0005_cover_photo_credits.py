"""Credits for tour and destination cover photos, and a proper Madhya Pradesh cover.

The Madhya Pradesh tour and destination used a file named varanasi.jpg that actually shows a van on a beach.
Only rows still pointing at that file are changed.

Revision ID: 0005_cover_photo_credits
Revises: 0004_remove_generic_day_text
"""
import sqlalchemy as sa
from alembic import op

revision = "0005_cover_photo_credits"
down_revision = "0004_remove_generic_day_text"
branch_labels = None
depends_on = None

OLD = "assets/images/destinations/varanasi.jpg"
NEW = "assets/images/destinations/madhya-pradesh-omkareshwar.jpg"
CREDIT = "Photo: Bernard Gagnon, CC BY-SA 3.0"
SOURCE = "https://commons.wikimedia.org/wiki/File:Omkareshwar_Temple_02.jpg"


def upgrade():
    for table in ("destinations", "travel_regions"):
        op.add_column(table, sa.Column("image_credit", sa.String(300)))
        op.add_column(table, sa.Column("image_source_url", sa.String(500)))
    conn = op.get_bind()
    for table, place in (("destinations", "location"), ("travel_regions", "name")):
        conn.execute(sa.text(
            f"UPDATE {table} SET image_url = :new, image_credit = :credit, image_source_url = :source "
            f"WHERE image_url LIKE :old AND {place} = 'Madhya Pradesh'"
        ), {"new": NEW, "credit": CREDIT, "source": SOURCE, "old": f"%{OLD}"})


def downgrade():
    conn = op.get_bind()
    for table in ("destinations", "travel_regions"):
        conn.execute(sa.text(f"UPDATE {table} SET image_url = :old WHERE image_url = :new"), {"old": OLD, "new": NEW})
        op.drop_column(table, "image_source_url")
        op.drop_column(table, "image_credit")
