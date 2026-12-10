from alembic import op
import sqlalchemy as sa
revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("source_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("investigation_id", sa.String(36), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("chunks_json", sa.Text(), nullable=False),
        sa.Column("claims_json", sa.Text(), nullable=False))
    op.create_index("ix_source_documents_investigation_id", "source_documents", ["investigation_id"])

def downgrade():
    op.drop_table("source_documents")
