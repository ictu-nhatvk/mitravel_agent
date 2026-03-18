"""add plan_id into tenant table

Revision ID: 1b262b859506
Revises: 3a30efe207b9
Create Date: 2025-11-26 08:53:53.963409

"""
from alembic import op
import models as models
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '1b262b859506'
down_revision = '3a30efe207b9'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.add_column(sa.Column('plan_id', postgresql.UUID(), nullable=True))
        batch_op.create_index('tenant_plan_idx', ['plan_id'], unique=False)

def downgrade():
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.drop_index('tenant_plan_idx')
        batch_op.drop_column('plan_id')

