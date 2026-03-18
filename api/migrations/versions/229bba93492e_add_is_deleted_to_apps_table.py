"""add is_deleted to apps table

Revision ID: 229bba93492e
Revises: 52467d633228
Create Date: 2025-12-03 09:14:01.951314

"""
from alembic import op
import models as models
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '229bba93492e'
down_revision = '52467d633228'
branch_labels = None
depends_on = None


def upgrade():
    # Add a non-nullable boolean column `is_deleted` with default false
    op.add_column('apps', sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')))


def downgrade():
    # Remove the `is_deleted` column
    op.drop_column('apps', 'is_deleted')
