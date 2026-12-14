"""fix appointment table issues

Revision ID: ab5e064a91b3
Revises: 739c63a5d783
Create Date: 2026-10-24 19:17:46.733773

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'ab5e064a91b3'
down_revision: str | Sequence[str] | None = '739c63a5d783'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Naye columns add karein
    op.add_column('appointments', sa.Column('appointment_date', sa.DATE(), nullable=False))
    op.add_column('appointments', sa.Column('appointment_time', sa.TIME(), nullable=False))
    op.add_column('appointments', sa.Column('note', sa.Text(), nullable=True))
    
    # 2. Purane columns drop karein
    op.drop_column('appointments', 'time')
    op.drop_column('appointments', 'date')
    
    # 3. Check constraints add karein (jo aapke model se match karein)
    op.create_check_constraint(
        'check_appointment_date',
        'appointments',
        'appointment_date >= CURRENT_DATE'
    )
    op.create_check_constraint(
        'check_appointment_status',
        'appointments',
        "status IN ('PENDING', 'CANCEL', 'CONFIRM')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Constraints drop karein pehle
    op.drop_constraint('check_appointment_status', 'appointments', type_='check')
    op.drop_constraint('check_appointment_date', 'appointments', type_='check')
    
    # Purane columns wapas laayein
    op.add_column('appointments', sa.Column('date', sa.DATE(), autoincrement=False, nullable=False))
    op.add_column('appointments', sa.Column('time', postgresql.TIME(), autoincrement=False, nullable=False))
    
    # Naye columns drop karein
    op.drop_column('appointments', 'note')
    op.drop_column('appointments', 'appointment_time')
    op.drop_column('appointments', 'appointment_date')