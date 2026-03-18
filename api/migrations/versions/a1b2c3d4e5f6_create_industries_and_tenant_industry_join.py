"""Create industries and tenant_industry_join tables

Revision ID: a1b2c3d4e5f6
Revises: 20251217095356
Create Date: 2025-01-20 10:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'a1b2c3d4e5f6'
down_revision = '20251217095356'
branch_labels = None
depends_on = None


def upgrade():
    # Create industries table with name_i18n JSON column
    op.create_table('industries',
        sa.Column('id', postgresql.UUID(), server_default=sa.text('uuid_generate_v4()'), nullable=False),
        sa.Column('name_i18n', sa.JSON(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.PrimaryKeyConstraint('id', name='industry_pkey')
    )

    # Create tenant_industry_join junction table with composite primary key
    op.create_table('tenant_industry_join',
        sa.Column('tenant_id', postgresql.UUID(), nullable=False),
        sa.Column('industry_id', postgresql.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.PrimaryKeyConstraint('tenant_id', 'industry_id', name='tenant_industry_join_pkey')
    )
    op.create_index('tenant_industry_join_tenant_id_idx', 'tenant_industry_join', ['tenant_id'], unique=False)
    op.create_index('tenant_industry_join_industry_id_idx', 'tenant_industry_join', ['industry_id'], unique=False)


def downgrade():
    op.drop_index('tenant_industry_join_industry_id_idx', table_name='tenant_industry_join')
    op.drop_index('tenant_industry_join_tenant_id_idx', table_name='tenant_industry_join')
    op.drop_table('tenant_industry_join')
    
    op.drop_table('industries')