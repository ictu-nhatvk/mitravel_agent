"""Add max_apps, max_tokens, max_file_datasets, subscription_plan to account

Revision ID: 8495ef72ee1e
Revises: 13a042e91a09
Create Date: 2025-10-02 14:12:52.652000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '8495ef72ee1e'
down_revision = '13a042e91a09'
branch_labels = None
depends_on = None

# Định nghĩa enum
subscription_plan_enum = postgresql.ENUM(
    'free', 'basic', 'pro', 'enterprise',
    name='subscription_plan_enum'
)


def upgrade():
    # 1. Tạo enum type
    subscription_plan_enum.create(op.get_bind(), checkfirst=True)

    # 2. Thêm các column
    with op.batch_alter_table("accounts") as batch_op:
        batch_op.add_column(sa.Column("max_apps", sa.Integer(), nullable=False, server_default="3"))
        batch_op.add_column(sa.Column("max_tokens", sa.Integer(), nullable=False, server_default="1000000"))
        batch_op.add_column(sa.Column("max_file_datasets", sa.Integer(), nullable=False, server_default="10"))
        batch_op.add_column(
            sa.Column(
                "subscription_plan",
                subscription_plan_enum,
                nullable=False,
                server_default="free"
            )
        )


def downgrade():
    with op.batch_alter_table("accounts") as batch_op:
        batch_op.drop_column("subscription_plan")
        batch_op.drop_column("max_file_datasets")
        batch_op.drop_column("max_tokens")
        batch_op.drop_column("max_apps")

    # Xóa enum type sau khi drop column
    subscription_plan_enum.drop(op.get_bind(), checkfirst=True)
