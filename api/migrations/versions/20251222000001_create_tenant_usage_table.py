"""create tenant_usage table

Revision ID: 20251222000001
Revises: 20251224000100
Create Date: 2025-12-22 00:00:01.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251222000001'
down_revision = '20251224000100'
branch_labels = None
depends_on = None


def upgrade():
    # Create tenant_usage table
    op.create_table(
        'tenant_usage',
        sa.Column('id', postgresql.UUID(), server_default=sa.text('uuid_generate_v4()'), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(), nullable=False),
        sa.Column('used_message', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('used_token', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.PrimaryKeyConstraint('id', name='tenant_usage_pkey'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name='tenant_usage_tenant_id_fkey'),
        sa.UniqueConstraint('tenant_id', name='tenant_usage_tenant_id_key')
    )
    
    # Create indexes for better query performance
    op.create_index('tenant_usage_tenant_id_idx', 'tenant_usage', ['tenant_id'], unique=False)


def downgrade():
    # Drop indexes
    op.drop_index('tenant_usage_tenant_id_idx', table_name='tenant_usage')
    
    # Drop table
    op.drop_table('tenant_usage')
