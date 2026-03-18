"""drop domain_agent table

Revision ID: 20251224000100
Revises: a1b2c3d4e5f6
Create Date: 2025-12-24 00:01:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251224000100'
down_revision = 'a1b2c3d4e5f6'
branch_labels = None
depends_on = None


def upgrade():
    # Drop table (indexes will be automatically dropped with the table)
    op.drop_table('domain_agent')


def downgrade():
    # Re-create domain_agent table (rollback)
    from sqlalchemy.dialects import postgresql

    op.create_table(
        'domain_agent',
        sa.Column('id', postgresql.UUID(), server_default=sa.text('uuid_generate_v4()'), nullable=False),
        sa.Column('app_id', postgresql.UUID(), nullable=False),
        sa.Column('domain', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)'), nullable=False),
        sa.PrimaryKeyConstraint('id', name='domain_agent_pkey'),
        sa.UniqueConstraint('app_id', name='domain_agent_app_id_key'),
        sa.UniqueConstraint('domain', name='domain_agent_domain_key')
    )

    op.create_index('domain_agent_app_id_idx', 'domain_agent', ['app_id'], unique=False)
    op.create_index('domain_agent_domain_idx', 'domain_agent', ['domain'], unique=False)
