"""priority_2_db_improvements

Revision ID: 60e894941b44
Revises: 0001_initial_schema
Create Date: 2026-08-06 22:38:50.732144

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '60e894941b44'
down_revision: Union[str, None] = '0001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Use batch_alter_table for SQLite compatibility
    with op.batch_alter_table('mutations', schema=None) as batch_op:
        batch_op.create_unique_constraint('uq_mutation_country_lineage', ['country_id', 'lineage'])
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.create_index(op.f('ix_users_role'), ['role'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_index(op.f('ix_users_role'))
    with op.batch_alter_table('mutations', schema=None) as batch_op:
        batch_op.drop_constraint('uq_mutation_country_lineage', type_='unique')
