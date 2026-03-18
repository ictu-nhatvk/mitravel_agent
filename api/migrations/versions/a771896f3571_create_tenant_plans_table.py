"""create tenant_plans table

Revision ID: a771896f3571
Revises: 3e9acf2a33e6
Create Date: 2025-11-26 06:59:32.759524

"""
from alembic import op
import models as models
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'a771896f3571'
down_revision = '3e9acf2a33e6'
branch_labels = None
depends_on = None



def upgrade():
    # Tạo bảng tenant_plans
    op.create_table(
        'tenant_plans',
        sa.Column('id', postgresql.UUID(), server_default=sa.text('uuid_generate_v4()'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('price', sa.Float(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('details', sa.JSON(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP(0)')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP(0)')),
        sa.PrimaryKeyConstraint('id', name='tenant_plan_pkey')
    )

    # Partial unique index cho chỉ một default plan
    op.execute("""
        CREATE UNIQUE INDEX uq_only_one_default_plan
        ON tenant_plans (is_default)
        WHERE is_default = true;
    """)


def downgrade():
    op.execute("DROP INDEX IF EXISTS uq_only_one_default_plan;")
    op.drop_table('tenant_plans')
