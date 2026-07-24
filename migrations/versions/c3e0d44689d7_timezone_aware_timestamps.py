"""timezone-aware timestamps

Revision ID: c3e0d44689d7
Revises: f61ae05a19db
Create Date: 2026-07-23 19:45:39.015252

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c3e0d44689d7"
down_revision: Union[str, Sequence[str], None] = "f61ae05a19db"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Store timestamps as timestamptz; existing naive values were UTC."""
    op.alter_column(
        "hosts",
        "created_at",
        type_=sa.DateTime(timezone=True),
        server_default=sa.text("now()"),
        postgresql_using="created_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "latency_records",
        "timestamp",
        type_=sa.DateTime(timezone=True),
        server_default=sa.text("now()"),
        postgresql_using="timestamp AT TIME ZONE 'UTC'",
    )


def downgrade() -> None:
    """Back to naive timestamps in UTC."""
    op.alter_column(
        "latency_records",
        "timestamp",
        type_=sa.DateTime(),
        server_default=sa.text("now()"),
        postgresql_using="timestamp AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "hosts",
        "created_at",
        type_=sa.DateTime(),
        server_default=sa.text("now()"),
        postgresql_using="created_at AT TIME ZONE 'UTC'",
    )
