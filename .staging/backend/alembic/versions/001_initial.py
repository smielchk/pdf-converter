"""
Initial migration — create conversion_tasks table.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "conversion_tasks",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("original_filename", sa.String(512), nullable=False),
        sa.Column("original_file_path", sa.String(1024), nullable=False),
        sa.Column("output_filename", sa.String(512), nullable=True),
        sa.Column("output_file_path", sa.String(1024), nullable=True),
        sa.Column("target_format", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "target_format IN ('docx', 'pptx')", name="ck_target_format"
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_status",
        ),
        sa.CheckConstraint(
            "progress >= 0 AND progress <= 100", name="ck_progress_range"
        ),
    )
    op.create_index("idx_tasks_status", "conversion_tasks", ["status"])
    op.create_index("idx_tasks_created_at", "conversion_tasks", ["created_at"])
    op.create_index("idx_tasks_expires_at", "conversion_tasks", ["expires_at"])


def downgrade() -> None:
    op.drop_index("idx_tasks_expires_at")
    op.drop_index("idx_tasks_created_at")
    op.drop_index("idx_tasks_status")
    op.drop_table("conversion_tasks")
