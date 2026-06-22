"""initial schema

Revision ID: 001
"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "001"
down_revision = None
branch_labels = None
depends_on = None

EMBED_DIM = 1024


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    # Tables created via Base.metadata.create_all in init; this migration ensures vector dim
    pass


def downgrade() -> None:
    pass
