"""create tenant_quotas table

Revision ID: 3a30efe207b9
Revises: a771896f3571
Create Date: 2025-11-26 08:22:11.461044

"""
from alembic import op
import models as models
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '3a30efe207b9'
down_revision = 'a771896f3571'
branch_labels = None
depends_on = None


def upgrade():
    # Tạo bảng tenant_quotas
    op.create_table(
        'tenant_quotas',
        sa.Column('id', postgresql.UUID(), nullable=False, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('tenant_id', postgresql.UUID(), nullable=False,  unique=True),
        sa.Column('remaining_messages', sa.Integer(), nullable=False, server_default=sa.text('200')),
        sa.Column('remaining_tokens', sa.Integer(), nullable=False, server_default=sa.text('200')),
        sa.Column('max_quota', sa.JSON(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP(0)')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP(0)')),
        sa.PrimaryKeyConstraint('id', name='tenant_quota_pkey'),
        sa.Index('tenant_quota_tenant_id_idx', 'tenant_id')
    )


def downgrade():
    op.drop_table('tenant_quotas')
