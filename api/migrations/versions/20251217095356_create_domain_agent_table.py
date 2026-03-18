"""create domain_agent table

Revision ID: 20251217095356
Revises: d275b605e07b
Create Date: 2025-12-17 09:53:56.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251217095356'
down_revision = 'd275b605e07b'
branch_labels = None
depends_on = None


def upgrade():
    # Create domain_agent table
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
    
    # Create indexes for better query performance
    op.create_index('domain_agent_app_id_idx', 'domain_agent', ['app_id'], unique=False)
    op.create_index('domain_agent_domain_idx', 'domain_agent', ['domain'], unique=False)


def downgrade():
    # Drop indexes
    op.drop_index('domain_agent_domain_idx', table_name='domain_agent')
    op.drop_index('domain_agent_app_id_idx', table_name='domain_agent')
    
    # Drop table
    op.drop_table('domain_agent')
