"""add idempotency_key and request hash in pymeny model

Revision ID: 43f82cb7cd7e
Revises: 436baff4cab9
Create Date: 2026-11-02 17:50:17.226033

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '43f82cb7cd7e'
down_revision: str | Sequence[str] | None = '436baff4cab9'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column('payments', sa.Column('idempotency_key', sa.String(length=64), nullable=True))
    op.add_column('payments', sa.Column('request_hash', sa.String(length=64), nullable=True))
    op.create_unique_constraint('uq_payment_bill_idem_key', 'payments', ['bill_id', 'idempotency_key'])
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
   
    op.drop_constraint('uq_payment_bill_idem_key', 'payments', type_='unique')
    op.drop_column('payments', 'request_hash')
    op.drop_column('payments', 'idempotency_key')
    # WARNING: constraint name is None; this directive will fail as
    # rendered.  Add a name, or use a naming convention; see
    # https://alembic.sqlalchemy.org/en/latest/naming.html
  
    # ### end Alembic commands ###
