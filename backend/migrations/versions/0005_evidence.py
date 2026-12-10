from alembic import op
import sqlalchemy as sa
revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("evidence_runs",
        sa.Column("id",sa.String(36),primary_key=True),
        sa.Column("document_id",sa.String(36),sa.ForeignKey("source_documents.id"),nullable=False),
        sa.Column("claim_id",sa.String(64),nullable=False),
        sa.Column("status",sa.String(20),nullable=False),
        sa.Column("result_json",sa.Text(),nullable=True),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_evidence_runs_document_id","evidence_runs",["document_id"])
    if op.get_bind().dialect.name=="postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        op.execute("CREATE TABLE evidence_vectors (run_id varchar(36) REFERENCES evidence_runs(id) ON DELETE CASCADE, url text NOT NULL, embedding vector(384) NOT NULL, PRIMARY KEY(run_id,url))")
        op.execute("CREATE INDEX evidence_vectors_cosine ON evidence_vectors USING hnsw (embedding vector_cosine_ops)")

def downgrade():
    if op.get_bind().dialect.name=="postgresql":
        op.execute("DROP TABLE evidence_vectors")
    op.drop_index("ix_evidence_runs_document_id",table_name="evidence_runs")
    op.drop_table("evidence_runs")
