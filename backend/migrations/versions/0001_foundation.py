"""Initial legacy and investigation schema."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("verifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("source_type", sa.String(10), nullable=False),
        sa.Column("source_preview", sa.String(160), nullable=False),
        sa.Column("is_fake", sa.Boolean(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("investigations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("verification_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("investigation_id", sa.String(36), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("investigation_id", "idempotency_key"))
    op.create_index("ix_verification_jobs_investigation_id", "verification_jobs", ["investigation_id"])
    op.create_index("ix_verification_jobs_status", "verification_jobs", ["status"])


def downgrade():
    op.drop_table("verification_jobs")
    op.drop_table("investigations")
    op.drop_table("verifications")
