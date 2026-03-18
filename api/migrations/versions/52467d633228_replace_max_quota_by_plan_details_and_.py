"""replace max_quota by plan_details and add activation_date and expiry_date

Revision ID: 52467d633228
Revises: 22480cbf0d1a
Create Date: 2025-12-03 07:23:01.605167

"""
from alembic import op
import models as models
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '52467d633228'
down_revision = '1b262b859506'
branch_labels = None
depends_on = None


def upgrade():
    # Tạo bảng tenant_quotas
    with op.batch_alter_table('tenant_quotas', schema=None) as batch_op:
        batch_op.drop_column('max_quota')
        batch_op.add_column(sa.Column('plan_details', sa.JSON(), nullable=False, server_default=sa.text("'{}'::jsonb")))
        batch_op.add_column(sa.Column('activation_date', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP(0)')))
        batch_op.add_column(sa.Column('expiry_date', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP(0)')))
    
def downgrade():
    with op.batch_alter_table('tenant_quotas', schema=None) as batch_op:
        batch_op.add_column(sa.Column('max_quota', sa.JSON(), nullable=False, server_default=sa.text("'{}'::jsonb")))
        batch_op.drop_column('plan_details')
        batch_op.drop_column('activation_date')
        batch_op.drop_column('expiry_date')
